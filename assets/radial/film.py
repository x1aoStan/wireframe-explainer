import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator

from scene import faces, edges
from math import sin, cos, sqrt
from typeface import font
import shot

ctx = gl.create_standalone_context(require=430)
W, H = 2400, 1440
S = 2


def fb(w, h, depth=False, byte=False):
    tex = ctx.texture((w, h), 4, dtype="f1" if byte else "f2")
    tex.repeat_x = tex.repeat_y = False
    return ctx.framebuffer([tex], ctx.depth_renderbuffer((w, h)) if depth else None)


def sh(src):
    return "#version 430\n" + src


camera = """
uniform vec4 cam;uniform vec4 eye;
vec4 project(vec3 p){
 float x=dot(p.xz,eye.xy), z=dot(p.xz,vec2(-eye.y,eye.x));
 float y=z*eye.z-p.y*eye.w;
 float q=1.-(z*eye.w+p.y*eye.z)/cam.w;
 vec2 clip=cam.xy+cam.z*vec2(x,y)/q;
 return vec4((clip/vec2(600,360)-1.)*vec2(1,-1)*q,q-.16,q);
}
"""
lights = """
uniform float time;
float gauss(float a){return exp(-a*a);}
float strike(){return gauss((time-2.27)/.193)+.8*gauss((time-4.44)/.16);}
float flash(){return gauss((time-1.16)/.18)+gauss((time-3.36)/.16)+gauss((time-5.53)/.16);}
float build(){return smoothstep(10.74,11.5,time)*(1.-smoothstep(13.3,14.25,time));}
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
"""


def geom(v, f, buf, fmt, attrs):
    prog = ctx.program(vertex_shader=sh(camera + v), fragment_shader=sh(lights + f))
    ar = ctx.vertex_array(prog, [(ctx.buffer(buf), fmt, *attrs.split())])
    return prog, ar


walls = geom(
    """
in vec3 p;in vec2 props;out vec3 pos;out vec2 mat;
void main(){gl_Position=project(p);pos=p;mat=props;}
""",
    """
in vec3 pos;in vec2 mat;out vec4 col;
uniform vec3 cameraPos;
const float PI=3.14159265359;
vec3 wave(float r){
 float t=(time-1.165)/1.092;
 float k=abs(mod(t,2.)-1.);
 float x=(1.-k)*11.9;
 float direction=1.-2.*step(1.,mod(t,2.)); // Never zero at a turning point.
 float d=(r-x)*direction;
 float power=smoothstep(-.01,.05,t)*(1.-smoothstep(4.09,5.05,t))*(1.-.09*t);
 float halo=gauss(d/.48)+.65*gauss(d/.182);
 float core=gauss(d/.043)+.27*gauss((d+.22)/.03)+.17*gauss((d+.37)/.026)+.072*gauss((d+.72)/.025);
 return power*(vec3(.74,1.03,1.25)*core+vec3(.046,.141,.235)*halo+vec3(.013,.041,.076)*gauss(d/1.1));
}
vec3 paving(float r,float tier){
 float first=tier<.5?.425:(tier<1.5?12.:20.);
 float coord=(r-first)*9./(tier<.5?11.575:8.);
 float row=floor(coord)+1.+9.*tier;
 float angle=atan(pos.z,pos.x);
 float tiles=max(1.,row*9.);
 float az=angle/(2.*PI)*tiles;
 float arc=abs(fract(az+.5)-.5)*2.*PI*max(r,.001)/tiles;
 float wide=max(fwidth(r),.00001);
 float rad=abs(fract(coord+.5)-.5)/max(fwidth(coord),.00001);
 float grout=1.-smoothstep(.02,2.25,rad);
 float sep=1.-smoothstep(.05,2.05,arc/wide);
 float start=7.08+(row-1.)*.173;
 float appear=smoothstep(start,start+.19,time)*(1.-smoothstep(10.37,11.67,time));
 float crest=gauss((time-start-.2)/.26);
 float stripe=gauss((time-11.09-tier*.245)/.22);
 vec3 chalk=mix(vec3(.66,.757,.91),vec3(1.,.818,.556),stripe+.32*build());
 float b=grout*(.245+.35*appear+.33*build()+.33*stripe)+sep*(.04+.54*appear+.05*build())*(1.-.72*grout);
 vec3 c=vec3(.032,.042,.069)+hash(vec2(row,floor(az)))*.008;
 c+=vec3(.04,.016,.003)*build();
 c+=chalk*b+vec3(.95,.754,.39)*crest*(.25*sep+.37*grout+.054);
 c+=vec3(.086,.116,.174)*exp(-abs(r-(12.+tier*8.))*1.4);
 if(tier<.5){
  c+=wave(r);
  c+=vec3(1.,.69,.25)*exp(-r*1.55)*(.18+.76*flash()+.72*gauss((time-12.47)/.38));
  c+=vec3(.061,.146,.31)*strike()*exp(-abs(r-12.)*1.38);
  c*=1.-.56*gauss(length((pos.xz-vec2(.21,-.21))*vec2(4,5)));
 }
 return c;
}
void main(){
 vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
 vec3 v=normalize(cameraPos-pos);
 float rim=pow(1.-abs(dot(n,v)),1.82);
 float lit=.48+.49*dot(n,normalize(vec3(-.45,.75,.45)));
 float r=length(pos.xz);
 vec3 c;
 int id=int(mat.y+.5);
 if(id==0){
  c=mat.x/255.*vec3(.72,.83,1.075)*(.36+.61*lit);
  c+=vec3(.02,.024,.032)*rim;
  if(abs(r-12.)<.35)c+=vec3(.027,.092,.156)*strike()*smoothstep(-.46,.42,pos.y);
 }else if(id==1){
  c=mat.x/255.*vec3(1.,.72,.38)*(.53+.63*lit)+vec3(.12,.06,.01)*rim;
  if(r<.5)c+=vec3(.38,.23,.065)*(.17+.62*flash()+gauss((time-12.5)/.5));
 }else if(id==2)c=vec3( .045,.091,.178)*(.35+lit)+vec3(.04,.108,.245)*rim;
 else if(id==3){
  float key=clamp(dot(n,normalize(vec3(.69,.67,-.54))),0.,1.);
  float outline=pow(1.-abs(dot(v,n)),.82);
  c=vec3(.21,.115,.044)+vec3(.37,.233,.071)*(lit+.61*key)+vec3(1.,.798,.468)*(outline*.81+.15*flash());
  c+=vec3(.88,.64,.22)*(.21+.19*flash())*smoothstep(1.51,1.74,pos.y);
 }else if(id==4){
  float g=exp(-abs(r-29.)*.143);
  float d=-pos.z;
  float track=smoothstep(12.4,14.8,time)*456.;
  float axis=smoothstep(31.,36.,d)*(1.-smoothstep(track,track+18.,d))*(1.-smoothstep(448.,470.,d));
  float way=(.64+.36*gauss((d-track)/22.))*axis;
  float glow=.3*gauss(pos.x/4.8)+.6*gauss((abs(pos.x)-2.45)/.22);
  if(d>139. && d<219.)way*=.23;
  c=vec3(.019,.027,.055)+vec3(.017,.024,.039)*g;
  c+=vec3(.042,.035,.03)*exp(-abs(r-56.)*.105);
  c+=vec3(.38,.247,.10)*glow*way;
  c+=vec3(.042,.056,.098)*exp(-length(pos.xz-vec2(0,-460.))*.017);
  c+=vec3(.07,.09,.16)*exp(-length(pos.xz-vec2(0,-161.))*.027);
 }else c=paving(r,mat.y-5.);
 col=vec4(c,1.);
}
""",
    faces,
    "3f 2f",
    "p props",
)
lines = geom(
    """
in vec3 a;in vec3 b;in vec3 vl;
out vec3 attr;out float radius;
void main(){
 vec4 A=project(a),B=project(b);
 vec2 scale=vec2(600,360);
 vec2 dir=normalize((B.xy/B.w-A.xy/A.w)*scale+vec2(.0000001));
 int k=gl_VertexID;
 float side=k%2==0?1.:-1.;
 vec4 pos=k<2?A:B;
 if(A.w<.09 || B.w<.09){gl_Position=vec4(2.,2.,2.,1.);return;}
 float sc=cam.z/pos.w;
 float width=vl.x*clamp(pow(sc/24.,.30),.55,1.6);
 pos.xy+=(vec2(-dir.y,dir.x)*side*max(.135,width*.5)+dir*(k<2?-.19:.19))/scale*pos.w;
 pos.z-=.16*min(.001,.029/cam.w);
 gl_Position=pos;attr=vec3(vl.y,vl.z,sc);radius=length(a.xz);
}
""",
    """
in vec3 attr;in float radius;out vec4 col;
void main(){
 float a=attr.x;
 vec3 c=vec3(.874,.921,1.);
 if(attr.y>.5)c=attr.y<1.5?vec3(1.25,.96,.53):vec3(.40,.564,.77);
 if(radius<32. && radius>2.){
  float tier=floor((radius-9.)/8.);
  float f=gauss((time-11.09-tier*.245)/.22);
  c=mix(c,vec3(1.21,.97,.68),.29*build()+f*.68);
  if(abs(radius-12.)<.58)c+=vec3(.15,.52,.89)*strike();
 }
 if(radius<1.)c*=1.03+flash()*.32;
 float distFade=mix(.77,1.,smoothstep(3.,11.,attr.z));
 col=vec4(c*a*distFade,1.);
}
""",
    edges,
    "3f 3f 3f /i",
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


world = fb(W * S, H * S, True)
a1, a2 = fb(W, H), fb(W, H)
reduce = shader("""uniform sampler2D t0;
void main(){col=texture(t0,uv);}""")
blur = shader("""uniform sampler2D t0;uniform vec2 stepUV;
void main(){
 vec3 a=texture(t0,uv).rgb*.227027;
 a+=.316216*(texture(t0,uv-stepUV*1.384615).rgb+texture(t0,uv+stepUV*1.384615).rgb);
 a+=.070270*(texture(t0,uv-stepUV*3.230769).rgb+texture(t0,uv+stepUV*3.230769).rgb);
 col=vec4(a,1.);
}""")
levels = [(fb(W >> i, H >> i), fb(W >> i, H >> i)) for i in range(1, 7)]
bright = shader("""uniform sampler2D t0;
void main(){
 vec3 rgb=texture(t0,uv).rgb;
 col=vec4(rgb*smoothstep(.19,.87,max(max(rgb.r,rgb.b),rgb.g)),1.);
}""")
mixfx = shader("""uniform sampler2D t0,t1,t2,t3,t4,t5,t6;
void main(){
 vec3 c=texture(t0,uv).rgb;
 vec3 g=.147*texture(t1,uv).rgb+.167*texture(t2,uv).rgb+.19*texture(t3,uv).rgb+.247*texture(t4,uv).rgb+.21*texture(t5,uv).rgb+.23*texture(t6,uv).rgb;
 vec3 rgb=c+g;
 vec3 hi=max(rgb-.78,0.);
 col=vec4(min(rgb,.78)+.22*(1.-exp(-hi/.22)),1.);
}""")


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


# time, screen center, px per unit, angle, sine of elevation, focal length
keys = np.array(
    [
        [0, 600, 426, 57.4, 0.204, 0.59, 985],
        [0.63, 600, 417, 53.6, 0.222, 0.60, 985],
        [1.23, 600, 410, 44.3, 0.245, 0.609, 975],
        [2.27, 600, 395, 27.0, 0.265, 0.626, 947],
        [3, 600, 392, 23.4, 0.274, 0.636, 942],
        [3.8, 600, 391, 22.6, 0.282, 0.64, 944],
        [4.63, 600, 388, 27.5, 0.216, 0.855, 963],
        [6.43, 600, 377, 29, 0.152, 0.882, 963],
        [7.18, 600, 374, 28.8, 0.129, 0.882, 963],
        [8.6, 600, 364, 24, 0.148, 0.865, 968],
        [10.0, 600, 361, 15.25, 0.196, 0.796, 994],
        [11.3, 602, 366, 10.89, 0.201, 0.668, 1010],
        [12.52, 610, 378, 8.74, 0.181, 0.552, 993],
        [13.56, 631, 398, 7.89, 0.164, 0.467, 940],
        [14.55, 651, 413, 7.19, 0.193, 0.412, 868],
        [15, 661, 418, 6.91, 0.204, 0.406, 859],
    ]
)
camPath = PchipInterpolator(keys[:, 0], keys[:, 1:])


def render(t):
    X, Y, sc, ang, st, f = camPath(t)
    ct = sqrt(1 - st * st)
    D = f / sc
    world.use()
    world.clear(0.015, 0.022, 0.051, 1.0)
    ctx.enable(gl.DEPTH_TEST)
    ctx.depth_func = "<="
    for p, ar in [walls, lines]:
        p["cam"] = (X, Y, sc, D)
        p["eye"] = (cos(ang), sin(ang), st, ct)
        p["time"] = t
        if ar == lines[1]:
            ar.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(edges))
        else:
            p["cameraPos"] = (-D * ct * sin(ang), D * st, D * ct * cos(ang))
            ar.render()
    ctx.disable(gl.DEPTH_TEST)
    run(a1, reduce, [world])
    prev = a1
    for dst, tmp in levels:
        run(dst, bright if prev == a1 else reduce, [prev])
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

    title = 1 - smooth((t - 3.91) / 0.48)
    for j, s in enumerate(shot.TITLE):
        for i, c in enumerate(s):
            text(
                107 + 55 * i,
                151 + j * 75,
                c,
                50,
                title,
                (255, 204, 112)
                if shot.ACCENT in s
                and s.find(shot.ACCENT) <= i < s.find(shot.ACCENT) + len(shot.ACCENT)
                else (251, 251, 255),
                735,
            )
    text(
        1110,
        361,
        shot.NOTE,
        16,
        smooth((t - 1.24) / 0.34) * title,
        (189, 220, 243),
        530,
        "rm",
    )
    for words, start, end in shot.CAPTIONS:
        amt = 1 - smooth((t - end) / 0.39)
        for j, c in enumerate(words):
            text(
                600 + (j - (len(words) - 1) / 2) * 43.5,
                609 + 11 * smooth((t - 10.28) / 0.32),
                c,
                39,
                amt * smooth((t - start - j * 0.037) / 0.21),
                (249, 249, 250),
                673,
            )
    return im.tobytes()


labels = ctx.texture((W, H), 4)
out = fb(W, H, byte=True)
finish = shader("""
uniform sampler2D t0,t1;
uniform float show,time;
void main(){
 vec2 q=uv-.5;vec2 v=vec2(uv.x,1.-uv.y);
 vec3 c=texture(t0,uv).rgb;
 float gradient=(1.-smoothstep(.24,.50,v.y))*(1.-smoothstep(.37,.655,v.x))*(1.-smoothstep(3.91,4.39,time));
 float sub=smoothstep(.64,.855,v.y)*smoothstep(4.2,4.63,time);
 c*=1.-.34*dot(q,q);
 c*=1.-show*(.61*sub+.86*gradient);
 vec4 txt=texture(t1,v);
 float shade=0.;
 if(show>.5){
 for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)
  shade+=texture(t1,v+(vec2(i,j)*3.-vec2(1,4))/vec2(2400,1440)).a;
 }
 c=mix(c*exp(-shade*.112),txt.rgb,txt.a*show);
 col=vec4(c,1.);
}""")


def result(c):
    run(out, finish, [a2, labels], show=float(c), time=now)
    return out.read(components=3)


def frame(t):
    global now
    now = t
    render(t)
    labels.write(overlay(t))
    return result(1)

