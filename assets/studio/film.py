"""Depth-tested surfaces, instanced paths, multiscale emission and optional overlays."""

import moderngl as gl
import numpy as np
import scene
import shot
from PIL import Image, ImageDraw

W, H, S = shot.WIDTH, shot.HEIGHT, shot.SAMPLES_PER_AXIS
if W % 2 or H % 2 or min(W, H) < 64 or S not in (1, 2):
    raise ValueError("Use even width and height >=64 and 1 or 2 samples per axis.")
ctx = gl.create_standalone_context(require=430)


def buffer(w, h, depth=False, byte=False):
    tex = ctx.texture((w, h), 4, dtype="f1" if byte else "f2")
    tex.repeat_x = tex.repeat_y = False
    return ctx.framebuffer([tex], ctx.depth_renderbuffer((w, h)) if depth else None)


def program(vertex, fragment):
    prefix = "#version 430\n"
    return ctx.program(vertex_shader=prefix + vertex, fragment_shader=prefix + fragment)


solid = program(
    """
uniform mat4 mvp;
in vec3 p,fill,wire; in vec2 coord; in float width;
out vec3 base,ink; out vec2 q; out float px;
void main(){
    gl_Position=mvp*vec4(p,1); base=fill; ink=wire; q=coord; px=width;
}""",
    """
uniform float gain,sampling;
in vec3 base,ink; in vec2 q; in float px;
out vec4 color;
void main(){
    vec2 span=max(fwidth(q),vec2(.000001));
    vec2 d=abs(fract(q+.5)-.5)/span;
    vec2 k=1.-smoothstep(vec2(px*.5*sampling-.64),vec2(px*.5*sampling+.64),d);
    k*=1.-smoothstep(vec2(.16),vec2(.52),span*sampling);
    float alpha=px<=0.?0.:max(k.x,k.y);
    color=vec4(gain*mix(base,ink,alpha),0.);
}""",
)

stroke = program(
    """
uniform mat4 mvp;
uniform vec2 canvas;
in vec4 a,b; in vec3 rgb; in vec2 style;
out vec3 ink; out float arrival,emission;
void main(){
    vec4 A=mvp*vec4(a.xyz,1), B=mvp*vec4(b.xyz,1);
    float ta=a.w,tb=b.w;
    // Clip the segment before dividing by depth or expanding its stroke.
    float da=A.z+A.w, db=B.z+B.w;
    if(da<=0. && db<=0.){gl_Position=vec4(2,2,2,1);return;}
    if(da<0.){float u=da/(da-db); A=mix(A,B,u); ta=mix(ta,tb,u);}
    else if(db<0.){float u=db/(db-da); B=mix(B,A,u); tb=mix(tb,ta,u);}
    vec2 delta=(B.xy/B.w-A.xy/A.w)*canvas;
    vec2 dir=delta/max(length(delta),.00001);
    vec2 normal=vec2(-dir.y,dir.x);
    bool first=gl_VertexID<2;
    vec4 pos=first?A:B;
    float side=gl_VertexID%2==0?1.:-1.;
    pos.xy+=(normal*style.x*side+dir*(first?-.42:.42))*pos.w/canvas;
    pos.z=max(-pos.w,pos.z-0.000003*pos.w);
    gl_Position=pos;
    arrival=first?ta:tb; ink=rgb; emission=style.y;
}""",
    """
uniform float gain,time;
in vec3 ink; in float arrival,emission;
out vec4 color;
void main(){
    float age=time-arrival;
    if(age<0.) discard;
    float head=1.-smoothstep(0.,.18,age);
    color=vec4(ink*gain*(1.+.56*head),emission*(1.+1.3*head));
}""",
)


def pass2d(fragment):
    p = program(
        """
out vec2 uv;
void main(){
    uv=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);
    gl_Position=vec4(uv*2.-1.,0,1);
}""",
        "in vec2 uv; out vec4 color;\n" + fragment,
    )
    return p, ctx.vertex_array(p, [])


def run(fb, shader, sources, **args):
    p, vao = shader
    fb.use()
    for i, src in enumerate(sources):
        src.color_attachments[0].use(i)
        p["tex" + str(i)] = i
    for name, value in args.items():
        p[name] = value
    vao.render(vertices=3)


down = pass2d("""
uniform sampler2D tex0;
void main(){color=texture(tex0,uv);}""")
emit = pass2d("""
uniform sampler2D tex0;
void main(){vec4 a=texture(tex0,uv);color=vec4(a.rgb*a.a,1.);}""")
blur = pass2d("""
uniform sampler2D tex0; uniform vec2 stepUV;
void main(){
    color=.227027*texture(tex0,uv);
    color+=.316216*(texture(tex0,uv-1.384615*stepUV)+texture(tex0,uv+1.384615*stepUV));
    color+=.070270*(texture(tex0,uv-3.230769*stepUV)+texture(tex0,uv+3.230769*stepUV));
}""")
finish = pass2d("""
uniform sampler2D tex0,tex1,tex2,tex3,tex4,tex5;
uniform float bloom;
void main(){
    vec3 c=texture(tex0,uv).rgb;
    c+=bloom*(.51*texture(tex1,uv).rgb+.63*texture(tex2,uv).rgb+
              .77*texture(tex3,uv).rgb+.87*texture(tex4,uv).rgb+.95*texture(tex5,uv).rgb);
    c=min(c,.78)+.22*(1.-exp(-max(c-.78,0.)/.22));
    color=vec4(c,1.);
}""")

layers = scene.build()
if not layers:
    raise ValueError("build() needs a dictionary of layers.")
batches = []
for kind in ("solids", "strokes"):
    for layer in layers.values():
        parts = getattr(layer, kind)
        if not parts:
            continue
        data = np.concatenate(parts)
        if not np.isfinite(data).all():
            raise ValueError("Invalid coordinates or style data.")
        buf = ctx.buffer(data)
        if kind == "solids":
            vao = ctx.vertex_array(
                solid, [(buf, "3f 2f 3f 3f 1f", "p", "coord", "fill", "wire", "width")]
            )
            batches.append((layer, solid, vao, len(data)))
        else:
            vao = ctx.vertex_array(
                stroke, [(buf, "4f 4f 3f 2f /i", "a", "b", "rgb", "style")]
            )
            batches.append((layer, stroke, vao, len(data)))
if not batches:
    raise ValueError("Add surfaces or paths to your scene.")
world = buffer(W * S, H * S, depth=True)
base = buffer(W, H)
radiance = buffer(W, H)
levels = [(buffer(W >> i, H >> i), buffer(W >> i, H >> i)) for i in range(1, 6)]
out = buffer(W, H, byte=True)
last = None


def frame(t):
    global last
    camera = scene.direct(t, layers)
    vp = camera.matrix(W, H)
    world.use()
    world.clear(*shot.BACKGROUND, 0.0, depth=1.0)
    ctx.enable(gl.DEPTH_TEST)
    ctx.depth_func = "<="
    for layer, p, vao, n in batches:
        if not layer.visible:
            continue
        p["mvp"].write(np.ascontiguousarray((vp @ layer.matrix).T, dtype="f4"))
        p["gain"] = float(layer.gain)
        if p is stroke:
            p["time"] = float(t)
            p["canvas"] = (float(W), float(H))
            vao.render(gl.TRIANGLE_STRIP, vertices=4, instances=n)
        else:
            p["sampling"] = float(S)
            vao.render(gl.TRIANGLES, vertices=n)
    ctx.disable(gl.DEPTH_TEST)
    run(base, down, [world])
    run(radiance, emit, [world])
    prev = radiance
    for dst, tmp in levels:
        run(dst, down, [prev])
        run(tmp, blur, [dst], stepUV=(1 / dst.width, 0))
        run(dst, blur, [tmp], stepUV=(0, 1 / dst.height))
        prev = dst
    run(out, finish, [base] + [level for level, _ in levels], bloom=float(shot.BLOOM))
    last = t, camera, out.read(components=3, alignment=1)
    return result(1)


def result(caption):
    t, cam, pixels = last
    if not caption or not callable(getattr(scene, "overlay", None)):
        return pixels
    flip = Image.Transpose.FLIP_TOP_BOTTOM
    image = Image.frombytes("RGB", (W, H), pixels).transpose(flip)
    scene.overlay(
        t, ImageDraw.Draw(image, "RGBA"), lambda point: cam.project(point, W, H), (W, H)
    )
    return image.transpose(flip).tobytes()
