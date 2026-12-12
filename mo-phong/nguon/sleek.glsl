#version 330
#define SCENE 0
#define PI 3.14159265359
#define TAU 6.28318530718
in vec2 v;
uniform float phase,asp;
out vec4 colour;
const vec3 bg=vec3(8.,15.,32.)/255.;
const vec3 ice=vec3(.041,.823,.793), fire=vec3(1.,.20,.032);
float T;
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float box(vec3 p,vec3 b,float r){
    vec3 d=abs(p)-b+r;
    return min(max(d.x,max(d.y,d.z)),0.)+length(max(d,0.))-r;
}
float cyl(vec3 p,float r,float h,float e){
    vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h)+e;
    return min(max(d.x,d.y),0.)+length(max(d,0.))-e;
}
float ring(vec3 p,float R,float w,float h,float r){
    vec2 d=abs(vec2(length(p.xz)-R,p.y))-vec2(w,h)+r;
    return min(max(d.x,d.y),0.)+length(max(d,0.))-r;
}
float wire(vec3 p,vec3 a,vec3 b,float r){
    vec3 ab=b-a; p-=a; return length(p-ab*clamp(dot(p,ab)/dot(ab,ab),0.,1.))-r;
}
float reps(float x,float d,float n){return x-clamp(round(x/d),-n,n)*d;}
vec2 m;
void hit(float f,float id){if(f<m.x)m=vec2(f,id);}
void face(vec3 q,float n){ // front of each brushed rack
    hit(box(q,vec3(1.45,.264,1.12),.100),n==3.?2.:1.);
    hit(box(q-vec3(0,0,1.104),vec3(1.33,.188,.047),.042),4.);
    hit(box(q-vec3(0,0,1.137),vec3(1.29,.148,.024),.022),3.);
    vec3 f=q-vec3(0.,0.,1.16);
    vec3 e=f-vec3(-1.073,0,.01);
    hit(cyl(e.xzy,.091,.020,.01),8.);
    hit(cyl(e.xzy-vec3(0,.024,0),.062,.012,.006),n==1.?6.:5.);
    e=f-vec3(-.76,0.,.012);
    e.y=reps(e.y,.056,1.);
    hit(box(e,vec3(.116,.012,.012),.010),8.);
    e=f-vec3(.04,0.,.005);
    e.x=reps(e.x,.070,8.);
    e.x+=e.y*.26;
    hit(box(e,vec3(.018,.098,.013),.012),9.);
    e=f-vec3(1.,0,.003);
    float bar=round(clamp(e.x/.080,-2.,2.));
    e.x-=bar*.080;
    hit(box(e,vec3(.022,.064,.012),.010),sin((n*2.+bar)*3.1+T*2.)>-.45?5.:8.);
    e=vec3(abs(q.x)-1.448,q.y,q.z+.26);
    e.z=reps(e.z,.086,7.);
    hit(box(e,vec3(.012,.104,.021),.010),4.);
    e=vec3(abs(q.x)-1.450,q.y,q.z-.77);
    hit(box(e,vec3(.012,.05,.127),.012),n==3.?6.:8.);
    e=vec3(q.x,q.y+.288,q.z);
    hit(box(e,vec3(1.286,.034,.994),.032),3.);
    hit(box(e,vec3(1.298,.009,1.000),.009),n==3.?6.:5.);
}
void rack(vec3 p,float expand) {
    float stepH=.624+.12*expand;
    float n=clamp(round(p.y/stepH+1.5),0.,3.);
    vec3 q=p-vec3(0.,(n-1.5)*stepH,0.);
    face(q,n);
    float h=1.5*stepH+.264;
    vec3 e=p-vec3(0,h,0);
    hit(cyl(e,.889,.048,.03),8.);
    hit(cyl(e-vec3(0,.048,0),.79,.042,.031),4.);
    hit(ring(e-vec3(0,.086,0),.749,.018,.011,.008),5.);
    vec3 screw=vec3(abs(e.x)-1.176,e.y,abs(e.z)-.87);
    hit(cyl(screw,.060,.014,.012),3.);
    hit(box(screw-vec3(0,.014,0),vec3(.031,.004,.007),.002),9.);
    vec3 g=e; g.xz=rot(-T)*g.xz;
    hit(ring(g-vec3(0,.055,0),.850,.024,.019,.012),abs(g.z)<.169?6.:2.);
    // Sculpted circular backup symbol on the top face
    vec3 u=e-vec3(0,.115,0);
    u.xz=rot(-.52-.177*sin(T))*u.xz;
    hit(max(ring(u,.477,.067,.042,.018),min(-u.x+.035,u.z-.023)),6.);
    vec3 b=u-vec3(-.477,0,.041);
    b.xz=rot(.136)*b.xz;
    hit(max(abs(b.y)-.037,max(-b.z-.131,abs(b.x)*1.24+b.z-.124))-.010,6.);
    u.xz=rot(T)*u.xz;
    hit(wire(u,vec3(0,0,-.25),vec3(0),.046),1.);
    hit(wire(u,vec3(0),vec3(.207,0,.123),.046),1.);
}
void storage(vec3 p,float expand) {
    float stepH=.494+.12*expand;
    float n=clamp(round(p.y/stepH+1.5),0.,3.);
    vec3 q=p-vec3(0.,(n-1.5)*stepH,0.);
    hit(cyl(q,1.016,.218,.072),n==3.?2.:1.);
    hit(cyl(q-vec3(0,-.228,0),.960,.023,.020),3.);
    hit(ring(q-vec3(0,-.209,0),.973,.015,.013,.009),n==3.?6.:5.);
    hit(ring(q,.994,.033,.055,.023),3.);
    vec3 c=q;
    c.xz=rot(T+n*.86)*c.xz;
    hit(max(ring(c,1.025,.013,.022,.010),min(abs(c.x)-.29,abs(c.z)-.12)),n==3.?6.:5.);
    vec3 e=p-vec3(0,1.5*stepH+.218,0);
    hit(cyl(e,.834,.013,.011),8.);
    hit(cyl(e-vec3(0,.025,0),.697,.027,.02),4.);
    hit(ring(e-vec3(0,.052,0),.555,.017,.012,.010),5.);
    hit(cyl(e-vec3(0,.059,0),.325,.034,.029),2.);
    hit(cyl(e-vec3(0,.082,0),.138,.019,.017),3.);
}
void checkMark(vec3 p,float sz, bool yes){
    vec3 q=p/sz;float r=.068;
    if(yes){
        hit(wire(q,vec3(-.39,.01,0),vec3(-.125,-.25,0),r)*sz,5.);
        hit(wire(q,vec3(-.125,-.25,0),vec3(.38,.273,0),r)*sz,5.);
    }else{
        hit(wire(q,vec3(-.259,-.259,0),vec3(.259,.259,0),r)*sz,7.);
        hit(wire(q,vec3(-.259,.259,0),vec3(.259,-.259,0),r)*sz,7.);
    }
}
void drive(vec3 p,bool good){
    float id=good?5.:7.;
    hit(box(p,vec3(.957,1.327,.28),.145),1.);
    hit(box(p-vec3(0,.047,.261),vec3(.852,1.15,.066),.062),8.);
    hit(box(p-vec3(0,.081,.307),vec3(.784,1.03,.062),.061),4.);
    vec3 e=p-vec3(0.,.196,.370);
    hit(cyl(e.xzy,.707,.048,.036),3.);
    hit(ring(e.xzy-vec3(0,.045,0),.610,.022,.020,.015),id);
    hit(cyl(e.xzy-vec3(0,.060,0),.523,.041,.039),4.);
    checkMark(e-vec3(0,0,.118),.927,good);
    vec3 g=e;g.xy=rot(T*(good?1.:-1.))*g.xy;
    hit(max(ring(g.xzy-vec3(0,.064,0),.675,.021,.012,.008),abs(g.x)-.196),2.);
    e=vec3(abs(p.x)-.719,abs(p.y-.091)-.949,p.z-.366);
    hit(cyl(e.xzy,.048,.018,.014),1.);
    hit(box(e-vec3(0.,0.,.018),vec3(.024,.006,.004),.003),9.);
    e=p-vec3(0,-.742,.371);
    hit(box(e,vec3(.523,.081,.012),.010),9.);
    e.x=reps(e.x,.084,5.);
    hit(box(e-vec3(0.,0.,.016),vec3(.022,.048,.010),.008),sin(6.*p.x+T*(good?1.:-1.))>-.43?id:8.);
    e=p-vec3(0,-1.213,.268);e.x=reps(e.x,.111,5.);
    hit(box(e,vec3(.033,.061,.024),.012),10.);
    e=vec3(abs(p.x)-.957,p.y,p.z);
    hit(box(e,vec3(.023,.89,.058),.014),3.);
    hit(box(e-vec3(.021,0,0),vec3(.009,.323,.019),.009),id);
}
void clock3(vec3 p){
    vec3 q=p.xzy;
    hit(cyl(q,1.44,.283,.112),1.);
    hit(cyl(q-vec3(0,.253,0),1.342,.074,.043),4.);
    hit(ring(q-vec3(0,.326,0),1.28,.017,.02,.015),5.);
    hit(cyl(q-vec3(0,.335,0),1.122,.028,.019),3.);
    float sect=TAU/60.;
    float a=round(atan(p.y,p.x)/sect);
    vec2 s=rot(-a*sect)*p.xy;
    bool big=mod(a,5.)<.5;
    hit(box(vec3(s.x-1.155,s.y,p.z-.370),vec3(big?.092:.046,big?.026:.011,.020),.009),big?1.:2.);
    vec2 u=vec2(sin(T),cos(T));
    hit(wire(p,vec3(0,0,.469),vec3(u*.965,.469),.038),6.);
    hit(wire(p,vec3(0,0,.417),vec3(.535,.339,.417),.075),1.);
    hit(cyl(q-vec3(0,.484,0),.136,.081,.04),10.);
    hit(cyl(q-vec3(0,.56,0),.071,.020,.014),4.);
    q.xz=rot(-T)*q.xz;
    hit(max(ring(q-vec3(0,.261,0),1.424,.023,.026,.020),abs(q.x)-.36),6.);
    q=p.xzy;
    hit(ring(q-vec3(0,-.135,0),1.432,.023,.038,.020),8.);
    hit(ring(q-vec3(0,-.135,0),1.454,.008,.011,.007),5.);
    q=vec3(abs(p.x)-.935,p.y+1.157,p.z);
    hit(box(q,vec3(.188,.22,.22),.048),2.);
}
void webscreen(vec3 p) {
    vec3 b=p-vec3(0,.186,0);
    hit(box(b,vec3(1.39,.934,.138),.116),1.);
    hit(box(b-vec3(0.,0.,.11),vec3(1.307,.848,.071),.066),4.);
    hit(box(b-vec3(0.,-.103,.170),vec3(1.237,.667,.036),.034),3.);
    vec3 e=b-vec3(-.981,.669,.183);
    float i=clamp(round(e.x/.161),-1.,1.);
    e.x-=i*.161;
    hit(cyl(e.xzy,.047,.017,.015),i==1.?5.:(i<0.?7.:6.));
    hit(box(b-vec3(.221,.674,.188),vec3(.855,.046,.012),.011),8.);
    hit(box(p-vec3(0,-.952,-.04),vec3(.254,.314,.081),.054),2.);
    hit(box(p-vec3(0,-1.232,.005),vec3(.734,.061,.363),.056),1.);
    e=b-vec3(0.,-.105,.216);
    bool up=cos(T+2.75)<.55;
    hit(ring(e.xzy, .486, .021,.017,.013),up?5.:7.);
    checkMark(e,.825,up);
}
void dataBus(vec3 p,float packets,float lengthX){
    for(int j=0;j<3;j++){
        float d=float(j-1);
        vec3 e=p-vec3(0.,-.354+d*.267,-d*.183);
        hit(box(e,vec3(lengthX,.022,.03),.018),8.);
        hit(box(e-vec3(0,.009,.022),vec3(lengthX,.010,.014),.009),5.);
    }
    for(int k=0;k<4;k++){
        float i=float(k); float t=fract(phase*packets+i*.25);
        float x=(2.*t-1.)*lengthX;
        float y=.076+.626*sin(PI*t);
        vec3 g=p-vec3(x,y,0.);
        g.xz=rot(t*PI+.133)*g.xz;
        g.xy=rot(.136*sin(t*TAU))*g.xy;
        float w=.167*(.187+.813*smoothstep(0.,.136,min(t,1.-t)));
        hit(box(g,vec3(w),w*.216),k==1?6.:5.);
        hit(box(g,vec3(w*1.022,w*.148,w*1.022),w*.122),k==1?10.:2.);
    }
}
vec2 map3(vec3 p){
    m=vec2(100.,0.);
#if SCENE==0
    rack(p,.55);
#elif SCENE==1
    vec3 r=p+vec3(2.02,0.,0.);r.xz=rot(-.121)*r.xz;
    rack(r/.806,.0);m.x*=.806;
    storage(p-vec3(2.16,0.,0.),.20);
    dataBus(p-vec3(.056,0.,.0),1.,1.163);
#elif SCENE==2
    vec3 q=p;q.xz=rot(.258)*q.xz;q.xy=rot(-.089)*q.xy;
    clock3(q);
#elif SCENE==3
    vec3 a=p+vec3(1.366,.112,0.);
    a.xz=rot(.16)*a.xz;a.yz=rot(-.11)*a.yz;
    vec3 b=p-vec3(1.366,.118,0.);
    b.xz=rot(-.132)*b.xz;b.yz=rot(-.11)*b.yz;
    drive(a,true);drive(b,false);
#elif SCENE==4
    storage(p+vec3(2.126,0.,0.),.17);
    vec3 q=p-vec3(2.036,.024,0.);
    q.xz=rot(-.163)*q.xz;
    webscreen(q);
    dataBus(p+vec3(.249,0.,.149),1.,.990);
#elif SCENE==5
    vec3 a=p+vec3(2.17,.058,0.);
    a.xz=rot(-.101)*a.xz;
    {
        rack(a/.708,.18);m.x*=.708;
    }
    vec2 old=m;{
        vec3 b=p-vec3(2.17,.058,0.);
        b.xz=rot(-.20)*b.xz;
        m=vec2(100.,0.);rack(b/.708,.18);m.x*=.708;if(old.x<m.x)m=old;
    }
    dataBus(p,1.,1.27);
#else
    vec3 c=p;c.xz=rot(.094)*c.xz;
    storage(c,.19);
#endif
    return m;
}
vec3 normal3(vec3 p){
    vec2 e=vec2(.0012,0.);
    return normalize(vec3(map3(p+e.xyy).x-map3(p-e.xyy).x,
                     map3(p+e.yxy).x-map3(p-e.yxy).x,map3(p+e.yyx).x-map3(p-e.yyx).x));
}
float ao(vec3 p,vec3 n){
    float occ=0.,weight=1.;
    for(int i=0;i<5;++i){
        float t=.018+float(i*i)*.021;
        float d=map3(p+n*t).x;
        occ+=max(t-d,0.)*weight;
        weight*=.71;
    }
    return clamp(1.-1.92*occ,.18,1.);
}
float soft(vec3 p,vec3 l){
    float a=1.,t=.045;
    for(int i=0;i<13;++i){
        float s=map3(p+l*t).x;
        a=min(a,5.*s/t);
        t+=clamp(s,.018,.25);
        if(a<.02||t>2.7) break;
    }
    return .27+.73*clamp(a,0.,1.);
}
vec3 coat(vec3 p,vec3 n,vec3 d,float id){
    vec3 b=vec3(.535,.622,.806);
    float gloss=.75;
    if(id==2.) b=vec3(.19,.238,.395);
    if(id==3.) b=vec3(.027,.040,.080);
    if(id==4.) b=vec3(.006,.011,.025);
    if(id==5.) b=ice;
    if(id==6.) b=fire;
    if(id==7.) b=vec3(1.,.046,.062);
    if(id==8.) b=vec3(.10,.149,.24);
    if(id==9.) b=vec3(.001,.004,.006);
    if(id==10.)b=vec3(.91,.276,.045);
    vec3 l=normalize(vec3(-3.,5.,2.));
    vec3 r=reflect(d,n);
    vec3 h=normalize(l-d);
    float dotNL=clamp(dot(n,l),0.,1.);
    float k=1.-clamp(dot(-d,n),0.,1.);
    float fres=.047+.953*pow(k,4.);
    float f=ao(p,n),sh=soft(p+n*.005,l);
    float spec=pow(max(dot(n,h),0.),64.);
    vec3 cool=vec3(.20,.45,1.),warm=vec3(1.,.32,.095);
    vec3 c= b*(.26+vec3(.79,.86,1.)*dotNL*sh*.85+.18*n.y);
    c+=cool*max(0.,dot(n,normalize(vec3(1.,.8,-.42))))*b*.98;
    c+=warm*max(0.,dot(n,normalize(vec3(1.,0.,.1))))*b*.43;
    // soft studio strips reflected in beveled metal
    vec3 env=vec3(.039,.082,.18)+vec3(.52,.65,1.0)*smoothstep(.59,.94,r.y);
    env+=vec3(.56,.73,1.0)*(1.-smoothstep(.005,.198,abs(r.x+.49)))*smoothstep(-.036,.28,r.y);
    env+=vec3(.48,.63,1.)*(1.-smoothstep(.018,.183,abs(r.y-.18)))*smoothstep(.2,.83,-r.x);
    env+=vec3(1.,.66,.369)*smoothstep(.89,.991,dot(r,normalize(vec3(.86,.42,-.43))))*1.56;
    env+=vec3(.055,.5,1.)*smoothstep(.903,.99,dot(r,normalize(vec3(.33,.65,-.55))))*1.78;
    c+=env*(fres*.67+mix(.07,.44,b.x))+.66*spec*sh;
    c+=pow(k,2.7)*vec3(.094,.15,.27);
    c*=f;
    if(id==5.||id==6.||id==7.){c=b*(.82+.55*dotNL)+fres*.24+spec*.25;if(id==5.)c+=vec3(.022,.06,.10);}
    if(id==1.||id==2.||id==8.){
       float s=fract(sin(dot(floor(p*570.),vec3(47.33,19.19,7.35)))*1476.92);
       c*=.977+.045*s;
    }
#if SCENE==0
    c+=vec3(.009,.053,.086)*pow(1.-abs(sin((p.y+.28)*5.)),4.)*f;
#endif
    return pow(clamp(c,0.,1.),vec3(.454545));
}
void main(){
   T=TAU*phase;
   vec3 cam;float size;
#if SCENE==0
   cam=vec3(.55,.657,1.);size=4.89;
#elif SCENE==1 || SCENE==4 || SCENE==5
   cam=vec3(.23,.476,1.);size=4.67;
#elif SCENE==2
   cam=vec3(.253,.287,1.);size=3.84;
#elif SCENE==3
   cam=vec3(.298,.329,1.);size=3.98;
#else
   cam=vec3(.313,.614,1.);size=3.80;
#endif
   vec3 fw=normalize(-cam),ri=normalize(cross(fw,vec3(0.,1.,0.))),up=cross(ri,fw);
   vec2 q=v*vec2(asp,1.)*size*.5;
   vec3 ro=-fw*7.0+ri*q.x+up*q.y;
   float total=0.;
   vec2 rec=vec2(0.);
   for(int i=0;i<138;i++){
       rec=map3(ro+fw*total);
       if(rec.x<.0015||total>12.)break;
       total+=rec.x*.82;
   }
   vec3 p=ro+fw*total;
   float u=(1.-smoothstep(.28,1.,abs(v.x)))*(1.-smoothstep(.35,1.,abs(v.y)));
   vec3 result=bg+vec3(.027,.058,.113)*u;
   if(total<=12.&&rec.x<.0015)result=coat(p,normal3(p),fw,rec.y);
   colour=vec4(result,1.);
}
