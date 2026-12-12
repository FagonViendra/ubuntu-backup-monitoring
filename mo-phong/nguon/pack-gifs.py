from pathlib import Path
import subprocess as sp,sys,hashlib
base=Path(__file__).resolve().parent; root=base/'sleek'
from PIL import Image
names=['01-server','02-backup','03-timer','04-checksum','05-restore','06-mirror','07-storage']
def run(*args):
    sp.run(['ffmpeg','-loglevel','error','-nostdin','-y','-threads','2','-filter_threads','1','-filter_complex_threads','1',*args],check=True)
def produce(i,step=1,colors=240):
    folder=root/str(i);pal=folder/'palette.png'; frames=60 if i in (0,2,3) else 75
    target=root/(names[i]+'.gif')
    if not (folder/('f%03d.png'%(frames-1))).is_file(): print('absent',i);return
    src=['-framerate','16.6666667','-i',str(folder/'f%03d.png')]
    extra='fps=10,' if step==2 else ''
    run(*src,'-vf',f'{extra}palettegen=max_colors={colors}:reserve_transparent=1:stats_mode=full','-frames:v','1',str(pal))
    run(*src,'-i',str(pal),'-filter_complex',f'[0:v]{extra}format=rgb24[raw];[raw][1:v]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-gifflags','+offsetting+transdiff','-loop','0',str(target))
    with Image.open(target) as im:
        assert im.n_frames==frames//step and im.info['loop']==0 and im.info['duration']==60*step
        h=set()
        for j in range(im.n_frames):
            im.seek(j)
            h.add(hashlib.sha1(im.convert('RGB').tobytes()).digest())
        assert len(h)>15
        print(i,im.size,'frames',im.n_frames,'unique',len(h),target.stat().st_size,hashlib.sha256(target.read_bytes()).hexdigest(),flush=True)
for k in sys.argv[1].split(','):produce(int(k),int(sys.argv[2]) if len(sys.argv)>2 else 1,int(sys.argv[3]) if len(sys.argv)>3 else 240)
