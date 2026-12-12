# Real 3D ray-marched animation frames. All materials and geometry are procedural.
from pathlib import Path
import sys, time
P = Path(__file__).resolve().parent
import moderngl as gl
from PIL import Image
mode = sys.argv[1]
ctx = gl.create_standalone_context(require=330)
print('Renderer:',ctx.info['GL_RENDERER'],flush=True)
def render(scene,phase_count,aa,w,h):
    frag = (P/'sleek.glsl').read_text(encoding='utf8').replace('#define SCENE 0', '#define SCENE '+str(scene))
    dest=P/'sleek'/str(scene)
    dest.mkdir(parents=True,exist_ok=True)
    shader = ctx.program(vertex_shader="""#version 330
    out vec2 v;
    void main() {
      vec2 xy=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
      v=xy*2.0-1.0;
      gl_Position=vec4(v,0,1);
    }""",fragment_shader=frag)
    shader['asp'].value=w/h
    # Tone-mapped emissive light bloom in a second GPU pass
    tex=ctx.texture((w*aa,h*aa),3)
    tex.repeat_x=tex.repeat_y=False
    buf=ctx.framebuffer(color_attachments=[tex])
    lit=ctx.simple_framebuffer((w*aa,h*aa),components=3)
    post=ctx.program(vertex_shader="""#version 330
    out vec2 st;
    void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(st*2.-1.,0.,1.);}""",fragment_shader="""#version 330
    in vec2 st;uniform sampler2D pic;out vec4 color;
    void main(){ vec3 b=texture(pic,st).rgb;vec3 e=vec3(0.);
       for (int i=1;i<=36;i++){
           float r=float(i)*.036;
           vec2 dir=vec2(sin(2.39996*i),cos(2.39996*i));
           vec3 c=texture(pic,st+dir*r*r*.027).rgb;
           float w=smoothstep(.32,.61,max(c.g-c.r,c.r-c.b))*smoothstep(.62,.96,max(c.r,c.g));
           e+=w*c*c*(1.-.28*r);
       }color=vec4(1.-(1.-b)*exp(-e*.032),1.);
    }""")
    glow=ctx.vertex_array(post,[])
    quad=ctx.vertex_array(shader,[])
    buf.use()
    t0=time.time()
    if mode=='preview': phases=[float(a) for a in sys.argv[3:]] or [0.0]
    else: phases=[j/phase_count for j in range(phase_count)]
    for i,p in enumerate(phases):
        out=dest/(('test%02d'%i if mode=='preview' else 'f%03d'%i)+'.png')
        if mode=='resume' and out.exists(): continue
        buf.use()
        shader['phase'].value=p
        quad.render(mode=gl.TRIANGLES, vertices=3)
        lit.use();tex.use(location=0)
        glow.render(mode=gl.TRIANGLES,vertices=3)
        raw=lit.read(components=3,alignment=1)
        img=Image.frombytes('RGB',(w*aa,h*aa),raw,'raw','RGB',0,-1)
        if aa>1: img=img.resize((w,h),Image.Resampling.LANCZOS)
        img.save(out,compress_level=2)
        if i%12==0: print(scene, i, out.name, '%.2fs'%(time.time()-t0),flush=True)
    lit.release();tex.release();post.release();glow.release()
    buf.release(); quad.release(); shader.release()
    print('Done',scene,'%.2fs' %(time.time()-t0),flush=True)
for item in sys.argv[2].split(','):
    s=int(item)
    w,h={0:(672,720),1:(792,480),2:(720,480),3:(760,500),4:(792,480),5:(792,480),6:(660,510)}[s]
    render(s,60 if s in (0,2,3) else 75,1 if mode=='preview' else 2,w,h)
ctx.release()
