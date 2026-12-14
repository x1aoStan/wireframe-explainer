uniform sampler3D t0;
uniform float time, horizon, shot, zoom;
float ns(vec3 p,float lod){return textureLod(t0,p/128.,lod).r;}
float field(vec3 p,float lod){
 vec3 r=p*vec3(.815,2.38,2.83);
 float f=.46*ns(r,lod)+.29*ns(2.17*r,lod)+.145*ns(4.76*r,lod)+.076*ns(10.3*r,lod)+.029*ns(21.6*r,lod);
 return (f-.5)*1.04+.69-p.y*1.61;
}
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
void main(){
 vec2 pix=(uv*vec2(1,-1)+vec2(0,1))*vec2(1248,720);
 float a=(pix.y-horizon+42.)/(1080.+shot*170.);
 float x=(pix.x-624.)/1170.;
 vec3 sky=mix(vec3(.003,.013,.046),vec3(.017,.04,.084),exp(-abs(a)*6.));
 sky+=vec3(.113,.065,.031)*exp(-abs(a-.023)*58.-abs(x-.04)*9.);
 vec2 star=pix/24.;
 vec2 cell=floor(star);float w=hash(cell*1.52);
 float st=length((fract(star)-.14-.72*vec2(hash(cell),hash(cell+17.)))*24.);
 sky+=step(.76,w)*(.13+.09*sin(w*260.+time*1.2))*exp(-st*st*1.4);
 vec3 C=vec3(0);float T=1.;
 float j=hash(gl_FragCoord.xy);
 if(a>.012){
  vec3 dir=vec3(x,-a,1.);
  float dz=.735/(a*156.);
  float t=.39/a+dz*j;
  for(int i=0;i<156;i++,t+=dz){
   if(T<.006 || t>22.)break;
   vec3 p=vec3(3.24+shot*12.+time*.045,1.15,8.21+time*.017-zoom*.085)+dir*t;
   float lod=max(0.,log2(t*.103));
   float rho=field(p,lod);
   if(rho<.007)continue;
   float d1=field(p+vec3(.034,.056,.062),lod);
   float d2=field(p+vec3(.12,.17,.11),lod);
   float l=clamp(.376+1.39*(rho-d1)+.43*(rho-d2)-1.18*rho+2.15*(p.y-.46),0.,1.);
   vec3 light=mix(vec3(.15,.17,.23),vec3(.70,.74,.859),l);
   light+=vec3(.18,.103,.038)*smoothstep(6.,18.,t)*max(0.,1.-abs(x)*3.);
   light=mix(light,vec3(.19,.235,.34),smoothstep(5.,27.,t)*.2);
   float alpha=1.-exp(-rho*min(1.,dz)*61.);
   C+=light*T*alpha; T*=1.-alpha;
  }
 }
 vec3 rgb=C+sky*T;
 if(shot>1.5){
   float fade=smoothstep(.023,.32,a);
   float fog=ns(vec3(uv.x*3.,uv.y*3.,time*.54),0.);
   rgb=mix(rgb,vec3(.21,.25,.328)+.063*(fog-.5),fade*.94);
 }
 col=vec4(rgb,0.);
}
