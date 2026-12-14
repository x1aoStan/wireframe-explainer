import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scene import faces, edges, mesh
from math import sin, cos
from typeface import font
import shot

ctx = gl.create_standalone_context(require=430)
W, H = 2496, 1440
S = 2


def fb(w, h, depth=False, byte=False):
    tex = ctx.texture((w, h), 4, dtype="f1" if byte else "f2")
    tex.repeat_x = tex.repeat_y = False
    return ctx.framebuffer([tex], ctx.depth_renderbuffer((w, h)) if depth else None)


def sh(src):
    return "#version 430\n" + src


camera = """
uniform vec4 cam; uniform vec4 eye;
vec4 project(vec3 p){
 float x=dot(p.xz,eye.xy), z=dot(p.xz,vec2(-eye.y,eye.x));
 float y=z*eye.z-p.y*eye.w;
 float q=1.-(z*eye.w+p.y*eye.z)/cam.w;
 vec2 clip=cam.xy+cam.z*vec2(x,y)/q;
 return vec4((clip/vec2(624,360)-1.)*vec2(1,-1)*q,q-1.,q);
}
"""
light = """
uniform float time;
float power(float x){
 float delay=0.43+clamp(-x/420.,0.,1.)*3.23;
 float t=time-delay;
 return smoothstep(0.,1.35,t)*(1.-.40*smoothstep(1.35,3.8,t))*(1.-.26*smoothstep(6.,7.,time));
}
"""


def geom(v, f, buf, fmt, attrs):
    prog = ctx.program(vertex_shader=sh(camera + v), fragment_shader=sh(light + f))
    ar = ctx.vertex_array(prog, [(ctx.buffer(np.float32(buf)), fmt, *attrs.split())])
    return prog, ar


land = geom(
    """
in vec3 p; in vec2 uv;out vec2 q;out vec3 xyz;
void main(){gl_Position=project(p);q=uv;xyz=p;}
""",
    """
in vec2 q;in vec3 xyz;out vec4 col;
void main(){
 vec2 f=max(fwidth(q),vec2(.00001));
 vec2 d=abs(fract(q-.5)-.5)/f;
 float a=1.-smoothstep(.28,2.55,min(d.x,d.y));
 a*=1.-smoothstep(.047,.32,max(f.x,f.y))*.83;
 vec3 n=normalize(cross(dFdx(xyz),dFdy(xyz)));
 float lit=.5+.5*dot(n,normalize(vec3(-.45,.75,.25)));
 vec3 c=vec3(2.,6.,13.)+lit*vec3(3,11,18)+smoothstep(50.,550.,xyz.z)*vec3(1,2,4);
 vec3 wires=mix(vec3(112,127,150),vec3(198,212,227),lit);
 col=vec4(mix(c,wires,a*.88)/255.,0);
}
""",
    mesh,
    "3f 2f",
    "p uv",
)
walls = geom(
    """
in vec3 p;in vec3 c;out vec3 co;out float x;
void main(){gl_Position=project(p);co=c;x=p.x;}
""",
    """
in vec3 co;in float x;out vec4 col;
void main(){float a=power(x);col=vec4((co*(.68+.88*a)+vec3(9,6,0)*a)/255.,a*.034);}
""",
    faces,
    "3f 3f",
    "p c",
)
lines = geom(
    """
in vec3 a;in vec3 b;in vec2 vl;
out float intensity;out float px;
void main(){
 vec4 A=project(a),B=project(b);
 vec2 scale=vec2(624,360);
 vec2 dir=normalize((B.xy/B.w-A.xy/A.w)*scale+vec2(.0000001));
 int k=gl_VertexID;
 float side=k%2==0?1.:-1.;
 vec4 pos=k<2?A:B;
 float width=vl.x*pow(cam.z/pos.w,.41);
 pos.xy+=(vec2(-dir.y,dir.x)*side*max(.16,width*.5)+dir*(k<2?-.19:.19))/scale*pos.w;
 pos.z-=.00053;
 gl_Position=pos;intensity=vl.y;px=a.x;
}
""",
    """
in float intensity;in float px;out vec4 col;
void main(){
 float a=power(px);
 vec3 c=mix(vec3(1.,.91,.71),vec3(1.,.963,.748),a);
 float b=intensity;
 col=vec4(c*min(1.25,b*(.82+.45*a)),a*b*.85);
}
""",
    edges,
    "3f 3f 2f /i",
    "a b vl",
)


def shader(src):
    prog = ctx.program(
        vertex_shader=sh("""out vec2 uv;
 void main(){uv=vec2(gl_VertexID==1?2:0,gl_VertexID==2?2:0);gl_Position=vec4(uv*2.-1.,0,1);}"""),
        fragment_shader=sh("in vec2 uv;out vec4 col;\n" + src),
    )
    return prog, ctx.vertex_array(prog, [])


def run(target, pr, tx=(), **kw):
    target.use()
    prog, ar = pr
    for j, x in enumerate(tx):
        (x.color_attachments[0] if hasattr(x, "color_attachments") else x).use(j)
        prog["t" + str(j)] = j
    for key, v in kw.items():
        prog[key] = v
    ar.render(vertices=3)


rng = np.random.default_rng(178)
noise = ctx.texture3d(
    (128, 128, 128), 1, rng.integers(0, 256, (128, 128, 128), dtype=np.uint8).tobytes()
)
noise.build_mipmaps()
noise.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
clouds = shader(open("cloud.glsl", encoding="utf-8-sig").read())
sky = fb(1872, 1080)
world = fb(W * S, H * S, True)
a1, a2 = fb(W, H), fb(W, H)
reduce = shader("""uniform sampler2D t0;
void main(){col=texture(t0,uv);}""")
blur = shader("""uniform sampler2D t0;uniform vec2 stepUV;
void main(){
 float a=texture(t0,uv).a*.227027;
 a+=.316216*(texture(t0,uv-stepUV*1.384615).a+texture(t0,uv+stepUV*1.384615).a);
 a+=.070270*(texture(t0,uv-stepUV*3.230769).a+texture(t0,uv+stepUV*3.230769).a);
 col=vec4(0,0,0,a);
}""")
levels = [(fb(W >> i, H >> i), fb(W >> i, H >> i)) for i in range(1, 7)]
mixfx = shader("""uniform sampler2D t0,t1,t2,t3,t4,t5,t6;
void main(){
 vec4 c=texture(t0,uv);
 float glow=.23*texture(t1,uv).a+.28*texture(t2,uv).a+.42*texture(t3,uv).a+.55*texture(t4,uv).a+.55*texture(t5,uv).a+.49*texture(t6,uv).a;
 vec3 rgb=c.rgb+vec3(1.,.845,.48)*glow;
 vec3 hi=max(rgb-.83,0.);
 col=vec4(min(rgb,.83)+.17*(1.-exp(-hi/.17)),1.);
}""")


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def render(t, k, target):
    u = smooth((t - 1.6) / 5.5) if k == 0 else smooth((t - 6.28) / 2.95)
    if k == 0:
        X, Y, sc, ang, tilt, D = (
            956 - 8 * u,
            322 - 35 * u,
            1.0 - 0.101 * u,
            0.722 - 0.006 * u,
            0.094 - 0.022 * u,
            2150 + 200 * u,
        )
        horizon = 80 - 81 * u
    else:
        X, Y, sc, ang, tilt, D = (
            854 + 12 * u,
            440 + 18 * u,
            1.46 + 0.132 * u,
            0.222 - 0.028 * u,
            0.058 + 0.004 * u,
            2280 - 150 * u,
        )
        horizon = 304
    run(sky, clouds, [noise], time=t, horizon=horizon, shot=float(k), zoom=u)
    world.use()
    world.clear()
    run(world, reduce, [sky])
    ctx.enable(gl.DEPTH_TEST)
    ctx.depth_func = "<="
    for p, ar in [land, walls, lines]:
        p["cam"] = (X, Y, sc, D)
        p["eye"] = (cos(ang), sin(ang), sin(tilt), cos(tilt))
        if "time" in p:
            p["time"] = t
        if ar == lines[1]:
            ar.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(edges))
        else:
            ar.render()
    ctx.disable(gl.DEPTH_TEST)
    run(a1, reduce, [world])
    prev = a1
    for dst, tmp in levels:
        run(dst, reduce, [prev])
        run(tmp, blur, [dst], stepUV=(1 / dst.width, 0))
        run(dst, blur, [tmp], stepUV=(0, 1 / dst.height))
        prev = dst
    run(target, mixfx, [a1] + [a for a, b in levels])


def words():
    im = Image.new("L", (W, H))
    d = ImageDraw.Draw(im)
    for i, line in enumerate(shot.TITLE):
        d.text((170, 240 + 143 * i), line, 255, font=font(52, 630), anchor="lt")
    d.text((W // 2, 1210), shot.CAPTION, 255, font=font(44, 630), anchor="mt")
    shade = Image.new("L", (W, H))
    shade.paste(im, (4, 5))
    shade = shade.filter(ImageFilter.GaussianBlur(5))
    return ctx.texture((W, H), 2, Image.merge("LA", (im, shade)).tobytes())


title = words()
a, b = fb(W, H), fb(W, H)
out = fb(W, H, byte=True)
finish = shader("""
uniform sampler2D t0,t1,t2,t3;
uniform float transition,time,showTitle;
float rnd(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
float flurry(vec2 p,float k){
 vec2 s=(p+vec2(-.039,-.086)*time*k)*vec2(10.,6.)/k;
 s.x+=.22*sin(time*1.3+k*7.+s.y*.73);
 vec2 cell=floor(s);
 float r=rnd(cell+k*11.);
 vec2 d=(fract(s)-.14-.72*vec2(rnd(cell*3.+k),rnd(cell+27.)))*110.;
 d.x-=d.y*.47;
 return smoothstep(.48,.9,r)*exp(-dot(d*d,vec2(.58,.31)))*.32;
}
void main(){
 vec2 coord=vec2(uv.x,1.-uv.y);
 vec3 c=mix(texture(t0,uv).rgb,texture(t1,uv).rgb,transition);
 vec2 mask=texture(t2,coord).rg;
 float amount=uv.y>.45?1.-transition:transition*(1.-smoothstep(8.23,8.61,time))*smoothstep(6.54+coord.x*.54,6.73+coord.x*.54,time);
 c*=1.-.19*dot(uv-.5,uv-.5);
 c=mix(c,texture(t3,uv).rgb,smoothstep(8.54,8.96,time));
 c+=vec3(.83,.91,1.)*(1.-smoothstep(8.56,8.88,time))*transition*(flurry(coord,.77)+flurry(coord,1.52))*(1.-smoothstep(.25,.76,coord.y));
 amount*=showTitle;
 c=mix(c*(1.-amount*mask.g*.78),vec3(.995,.988,.938),mask.r*amount);
 col=vec4(c,1.);
}""")


def transition(t):
    return smooth((t - 6.245) / 0.59)


def frame(t):
    global now
    now = t
    m = transition(t)
    if m < 1:
        render(t, 0, a)
    if m > 0:
        render(t, 1, b)
    if t > 8.54:
        run(
            sky,
            clouds,
            [noise],
            time=t,
            horizon=145.0 + (t - 8.9) * 56.0,
            shot=2.0,
            zoom=1.0,
        )
    return result(1)


def result(caption):
    t = now
    m = transition(t)
    run(out, finish, [a, b, title, sky], time=t, transition=m, showTitle=caption)
    return out.read(components=3)
