import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw
from scene import faces, edges, sites
from math import sin, cos, sqrt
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
 return vec4((clip/vec2(624,360)-1.)*vec2(1,-1)*q,q-.21,q);
}
"""
light = """
uniform float time;
float power(float delay){
 if(delay<.1)return .69+.30*exp(-pow(abs(time-1.65)*1.65,2.));
 return .028+smoothstep(delay-.21,delay+.18,time)*(.56+.35*exp(-pow(abs(time-delay-.26)*2.,2.)));
}
"""


def geom(v, f, buf, fmt, attrs):
    prog = ctx.program(vertex_shader=sh(camera + v), fragment_shader=sh(light + f))
    ar = ctx.vertex_array(prog, [(ctx.buffer(np.float32(buf)), fmt, *attrs.split())])
    return prog, ar


ht = np.load("height.npy")
N = len(ht)
ground = ctx.texture((N, N), 2, ht.tobytes(), dtype="f4")
ground.repeat_x = ground.repeat_y = False
ground.filter = (gl.LINEAR, gl.LINEAR)
v = sh(
    camera
    + """
uniform sampler2D ht;uniform float time;
out vec3 xyz;out float basin;out float height;
void main(){
 int i=gl_VertexID;
 ivec2 ij=ivec2(i%1051,i/1051);
 vec2 h=texelFetch(ht,ij,0).rg;
 vec2 a=vec2(ij)*(30000./1050.)-vec2(16500,15000);
 xyz=vec3(a.x,h.x*(1.+.25*smoothstep(8.76,11.56,time)),a.y);
 height=h.x;basin=h.y;
 gl_Position=project(xyz);
}
"""
)
f = sh(
    light
    + """
in vec3 xyz; in float basin;in float height;out vec4 col;
float wire(vec2 q){
 vec2 f=max(fwidth(q),vec2(.00001));
 vec2 d=abs(fract(q-.5)-.5)/f;
 vec2 lines=(1.-smoothstep(vec2(.13),vec2(2.45),d))*(1.-smoothstep(vec2(.065),vec2(.37),f));
 return max(lines.x,lines.y);
}
void main(){
 vec2 p=xyz.xz;
 vec3 n=normalize(cross(dFdx(xyz),dFdy(xyz)));
 float sun=.51+.49*dot(n,normalize(vec3(-.52,.6,-.45)));
 float slope=smoothstep(10.,375.,height);
 float plain=1.-smoothstep(-80.,360.,basin);
 float haze=smoothstep(4700.,13600.,length(p+vec2(1100,-600)));
 float lod=smoothstep(2.65,7.5,time);
 vec2 grid=mat2(.985,.172,-.172,.985)*p;
 float net=mix(wire(grid/39.),wire(grid/117.),lod);
 float detail=wire(grid/19.5)*(1.-lod);
 float g=smoothstep(8.85,11.65,time);
 float wash=smoothstep(10.1,12.,time);
 float band=abs(basin)/max(3.,fwidth(basin));
 float az=atan(p.y-800.,p.x+1450.);
 float reveal=smoothstep(0.,.12,g*1.14-abs(az)/3.142);
 float rim=(1.-smoothstep(.21,2.65,band))*reveal;
 float contour=exp(-abs(basin)*.0032);
 float base=.091+(.90+.1*sun)*smoothstep(4.,465.,height);
 float wires=net*base+.036*detail;
 vec3 ink=vec3(15,9,9)+vec3(6,5,1)*plain+sun*slope*vec3(17,15,10);
 vec3 silver=mix(vec3(110,83,54),vec3(243,234,213),slope);
 vec3 rgb=ink+wires*silver*(.49+.31*sun);
 rgb+=vec3(48,32,9)*wash*plain+vec3(18,12,5)*g*contour;
 rgb+=vec3(141,123,78)*rim;
 rgb+=vec3(10,7,2)*exp(-length(p)*.0014);
 float fade=1.-smoothstep(10300.,14000.,length(p));
 rgb=mix(vec3(9,5,7),rgb,(1.-.66*haze)*fade);
 col=vec4(rgb/255.,rim*.27+.008*contour*g);
}
"""
)
prog = ctx.program(vertex_shader=v, fragment_shader=f)
ii = np.arange(N * N, dtype=np.int32).reshape(N, N)[:-1, :-1].reshape(-1, 1)
ix = (ii + np.array([0, N, 1, 1, N, N + 1], dtype=np.int32)).astype("i")
land = prog, ctx.vertex_array(prog, [], ctx.buffer(ix))
prog["ht"] = 7
walls = geom(
    """
in vec3 p;in vec3 c;in float delay;out vec3 co;out float x;
void main(){gl_Position=project(p);co=c;x=delay;}
""",
    """
in vec3 co;in float x;out vec4 col;
void main(){float a=power(x);col=vec4((co*(.68+.88*a)+vec3(9,6,0)*a)/255.,a*.034);}
""",
    faces,
    "3f 3f 1f",
    "p c delay",
)
lines = geom(
    """
in vec3 a;in vec3 b;in vec2 vl;in float delay;
out float intensity;out float px;out float road;
void main(){
 vec4 A=project(a),B=project(b);
 vec2 scale=vec2(624,360);
 vec2 dir=normalize((B.xy/B.w-A.xy/A.w)*scale+vec2(.0000001));
 int k=gl_VertexID;
 float side=k%2==0?1.:-1.;
 vec4 pos=k<2?A:B;
 float width=vl.x*pow(clamp(cam.z/max(.1,pos.w),.03,2.),.21);
 if(delay<0.)width=vl.x*mix(.29,1.,smoothstep(.1,.95,cam.z));
 if(A.w<.12 || B.w<.12){gl_Position=vec4(2.,2.,2.,1.);return;}
 pos.xy+=(vec2(-dir.y,dir.x)*side*max(.16,width*.5)+dir*(k<2?-.19:.19))/scale*pos.w;
 pos.z-=.21*min(.0012,1.1/cam.w);
 gl_Position=pos;intensity=vl.y;px=delay;road=a.z;
}
""",
    """
in float intensity;in float px;in float road;out vec4 col;
void main(){
 float a=power(px);
 vec3 c=mix(vec3(.73,.56,.33),vec3(1.,.9,.62),a);
 float b=intensity;
 if(px<0.){
  float beam=exp(-pow(abs((road-868.+time*547.)/112.),2.));
  float trail=smoothstep(.35,1.18,time)*(1.-smoothstep(1.18,1.73,time))*exp(-abs(road-250.)*.004);
  col=vec4(vec3(.95,.73,.42)*(.47+1.87*beam+trail)*b,(.24+5.*beam+3.*trail)*b);return;
 }
 col=vec4(c*min(1.25,b*(.56+.58*a)),a*b*.82);
}
""",
    edges,
    "3f 3f 2f 1f /i",
    "a b vl delay",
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
 vec3 rgb=c.rgb+vec3(1.,.72,.326)*glow;
 vec3 hi=max(rgb-.83,0.);
 col=vec4(min(rgb,.83)+.17*(1.-exp(-hi/.17)),1.);
}""")


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


from scipy.interpolate import PchipInterpolator

# timing, screen center, magnification, azimuth, sine of elevation, focal length
keys = np.array(
    [
        [0, 581, 501, 1.0, -0.472, 0.338, 895],
        [1.65, 582, 529, 0.918, -0.452, 0.394, 860],
        [2.9, 593, 542, 0.834, -0.425, 0.422, 814],
        [3.42, 606, 535, 0.795, -0.407, 0.425, 825],
        [4, 657, 491, 0.587, -0.323, 0.418, 855],
        [5, 713, 449, 0.347, -0.221, 0.402, 875],
        [6, 737, 416, 0.170, -0.164, 0.454, 928],
        [7.05, 747, 403, 0.101, -0.142, 0.504, 954],
        [7.85, 750, 403, 0.086, -0.135, 0.542, 960],
        [8.44, 747, 403, 0.084, -0.123, 0.551, 960],
        [9.75, 726, 412, 0.071, -0.072, 0.686, 937],
        [11.55, 708, 430, 0.057, -0.025, 0.846, 918],
        [12, 708, 430, 0.056, -0.018, 0.85, 916],
    ]
)
camPath = PchipInterpolator(keys[:, 0], keys[:, 1:])


def render(t):
    X, Y, sc, ang, st, f = camPath(t)
    ct = sqrt(1 - st * st)
    D = f / sc
    world.use()
    world.clear(0.034, 0.019, 0.026, 0.0)
    ground.use(7)
    ctx.enable(gl.DEPTH_TEST)
    ctx.depth_func = "<="
    for p, ar in [land, walls, lines]:
        p["cam"] = (X, Y, sc, D)
        p["eye"] = (cos(ang), sin(ang), st, ct)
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
    run(a2, mixfx, [a1] + [a for a, b in levels])


def overlay(t):
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)

    def text(x, y, s, size, opacity=1, c=(255, 249, 235), weight=645, anchor="mm"):
        if opacity < 0.005:
            return
        d.text(
            (round(2 * x), round(2 * y)),
            s,
            fill=(*c, int(255 * opacity)),
            font=font(size, weight),
            anchor=anchor,
        )

    def pin(x, y, tx, ty, label, alpha, sz=18):
        if alpha <= 0 or x < 8 or x > 1240 or not 6 < y < 714:
            return
        pad = font(sz).getlength(label) / 4 + 9
        tx = max(pad, min(1248 - pad, tx))
        ty = max(17, min(695, ty))
        col = (251, 218, 159, int(alpha * 235))
        end = ty + sz * 0.87
        if ty >= y and tx < x:
            d.line(
                [(2 * x, 2 * y), (2 * (x - 16), 2 * ty), (2 * (tx + pad), 2 * ty)],
                fill=col,
                width=2,
            )
        else:
            d.line(
                [
                    (2 * x, 2 * y),
                    (2 * x, 2 * (y - 9)),
                    (2 * tx, 2 * (end + 6)),
                    (2 * tx, 2 * end),
                ],
                fill=col,
                width=2,
            )
        d.ellipse(
            (2 * x - 4.6, 2 * y - 4.6, 2 * x + 4.6, 2 * y + 4.6),
            fill=(255, 237, 184, int(255 * alpha)),
        )
        text(tx, ty, label, sz, alpha, (255, 233, 193))

    title = shot.TITLE
    for i, c in enumerate(title):
        text(
            624 + (i - (len(title) - 1) / 2) * 54,
            86,
            c,
            50,
            1 - smooth((t - 3.43) / 0.47),
            (248, 186, 84)
            if shot.ACCENT in title
            and title.find(shot.ACCENT)
            <= i
            < title.find(shot.ACCENT) + len(shot.ACCENT)
            else (255, 250, 245),
            735,
        )
    text(
        32,
        674,
        shot.NOTE,
        15,
        1 - smooth((t - 2.98) / 0.58),
        (175, 156, 137),
        520,
        "lm",
    )
    X, Y, sc, ang, st, f = camPath(t)
    for j, (name, x, z, r, s, start, dx, dy) in enumerate(sites):
        u = x * cos(ang) + z * sin(ang)
        v = -x * sin(ang) + z * cos(ang)
        h = 29 * s
        ct = sqrt(1 - st * st)
        depth = 1 - (v * ct + h * st) * sc / f
        if depth <= 0.09:
            continue
        k = sc / depth
        x0 = X + k * u
        y0 = Y + k * (v * st - ct * h)
        alpha = smooth((t - (2.24 if not j else start)) / 0.23) * (
            1 - smooth((t - (4.16 if not j else 8.23)) / 0.49)
        )
        if j == 0:
            if t < 5:
                dy = -92
            else:
                dy = -54
                dx = 21
                alpha = smooth((t - 5.5) / 0.43) * (1 - smooth((t - 8.23) / 0.49))
        pin(x0, y0, x0 + dx, y0 + dy, name, alpha, 23 if not j and t < 5 else 18)
    pin(631, 487, 631, 433, shot.REGION, smooth((t - 10.4) / 0.42), 22)
    text(
        1216,
        546,
        shot.HEIGHT_NOTE,
        16,
        smooth((t - 8.66) / 0.45),
        (213, 195, 171),
        530,
        "rm",
    )
    for words, start, end in shot.CAPTIONS:
        amt = 1 - smooth((t - end) / 0.5)
        for j, c in enumerate(words):
            text(
                624 + (j - (len(words) - 1) / 2) * 42.5,
                606,
                c,
                39,
                amt * smooth((t - start - j * 0.035) / 0.22),
                (255, 246, 232),
                665,
            )
    return im.tobytes()


labels = ctx.texture((W, H), 4)
out = fb(W, H, byte=True)
finish = shader("""
uniform sampler2D t0,t1;
uniform float show;
void main(){
 vec2 q=uv-.5;vec2 v=vec2(uv.x,1.-uv.y);
 vec3 c=texture(t0,uv).rgb;
 float bottom=smoothstep(.73,1.,v.y);
 c*=1.-.34*dot(q,q)-.38*bottom;
 c*=1.-.66*(1.-smoothstep(.125,.206,v.y));
 vec4 txt=texture(t1,v);
 float shade=0.;
 if(show>.5){
 for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)
  shade+=texture(t1,v+(vec2(i,j)*3.-vec2(1,4))/vec2(2496,1440)).a;
 }
 c=mix(c*exp(-shade*.084),txt.rgb,txt.a*show);
 col=vec4(c,1.);
}""")


def result(c):
    run(out, finish, [a2, labels], show=float(c))
    return out.read(components=3)


def frame(t):
    render(t)
    labels.write(overlay(t))
    return result(1)
