import subprocess, glob, re, os, sys
U = glob.glob('/root/.claude/uploads/*')[0]
S = '/tmp/claude-0/-home-user-AI-STUDIO/0fd02afd-6142-5f6d-bddd-4d5e7feb92db/scratchpad/seg'
IMG = '/tmp/claude-0/-home-user-AI-STUDIO/0fd02afd-6142-5f6d-bddd-4d5e7feb92db/images'
OUT = '/home/user/AI-STUDIO/episode1'
os.makedirs(S, exist_ok=True)
def f(p): return glob.glob(f'{U}/{p}*')[0]
def run(*a): subprocess.run(a, check=True, capture_output=True)
def dur(p): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
def speech(p):
    d = dur(p)
    o = subprocess.run(['ffmpeg','-i',p,'-af','silencedetect=noise=-38dB:d=0.2','-f','null','-'],capture_output=True,text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)',o)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)',o)]
    s, e = 0.0, d
    if st and st[0] < 0.05 and en: s = en[0]
    if st and (len(st) > len(en)): e = st[-1]
    return s, e, d
# static graphic bands cut from the original still (no regeneration of Hebrew)
from PIL import Image
im = Image.open(f'{IMG}/1.webp').convert('RGB')
W, H = im.size
im.resize((1080,1920), Image.LANCZOS).save(f'{S}/still.png')
def band(y0, y1, name):
    Image.open(f'{S}/still.png').crop((0,y0,1080,y1)).save(f'{S}/{name}.png')
band(1530, 1790, 'tagbar')   # tag + bar
band(1626, 1790, 'bar')      # bar only
def seg(name, src, head=0.12, tail=0.25, overlay=None, hold=None):
    p = f(src); s, e, d = speech(p)
    a = max(0, s - head)
    b = min(d, e + (hold if hold is not None else tail))
    out = f'{S}/{name}.mp4'
    vf = 'scale=1080:1920:flags=lanczos,fps=30,setsar=1'
    ins = ['-ss',f'{a:.3f}','-to',f'{b:.3f}','-i',p]
    if overlay:
        ins += ['-i', f'{S}/{overlay}.png']
        y = 1530 if overlay=='tagbar' else 1626
        fc = f'[0:v]{vf}[v0];[v0][1:v]overlay=0:{y},format=yuv420p[v]'
    else:
        fc = f'[0:v]{vf},format=yuv420p[v]'
    run('ffmpeg','-y',*ins,'-filter_complex',fc+';[0:a]aresample=48000,aformat=channel_layouts=stereo,dynaudnorm=f=150:g=15[a]','-map','[v]','-map','[a]','-c:v','libx264','-crf','14','-preset','medium','-c:a','aac','-b:a','192k','-r','30',out)
    print(name, f'{a:.2f}-{b:.2f} of {d:.2f}')
    return out
Image.open(f'{IMG}/2.webp').convert('RGB').resize((1080,1920), Image.LANCZOS).crop((60,1490,1020,1570)).save(f'{S}/satire.png')
run('ffmpeg','-y','-loop','1','-framerate','30','-t','3.5','-i',f'{S}/../logo.png','-loop','1','-framerate','30','-t','3.5','-i',f'{S}/satire.png','-i',f('f846020c'),'-filter_complex',
 "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5,eq=brightness=-0.15[bg];[b]scale=2160:-1,zoompan=z='1.0+0.06*on/105':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s=1080x826:fps=30[fg];[bg][fg]overlay=0:(H-h)/2:shortest=1[m];[m][1:v]overlay=60:1500:shortest=1,fade=t=in:st=0:d=0.15,fade=t=out:st=3.3:d=0.2,format=yuv420p[v];[2:a]atrim=0:3.5,afade=t=out:st=3.0:d=0.5,aresample=48000,aformat=channel_layouts=stereo[a]",
 '-map','[v]','-map','[a]','-t','3.5','-r','30','-c:v','libx264','-crf','14','-c:a','aac','-b:a','192k',f'{S}/p0.mp4')
parts = [f'{S}/p0.mp4', f'{S}/../p1.mp4', f'{S}/../p2.mp4']
plan = [
 ('car1','6099f837',{}), ('car2','aa3c93c1',{}), ('mom','71744369',{'hold':1.0}),
 ('sol1','4025f773',{}), ('sol2','b160b144',{}), ('sol3','b3a7c5d4',{'hold':0.5}),
 ('bus','347e33d7',{}),
 ('anchor2','50ecf08f',{}),
 ('boy','2f92851a',{'overlay':'tagbar'}), ('girl','745ca067',{'overlay':'bar','hold':0.8}), ('summary','c1796e1c',{'overlay':'bar'}),
 ('anchor_end','32959590',{'hold':1.0}),
]
for n, s, kw in plan: parts.append(seg(n, s, **kw))
# end slide, 4.5s, news theme, light sweep in edit only
sl = f'{S}/slide.png'
Image.open(f'{IMG}/2.webp').convert('RGB').resize((1080,1920), Image.LANCZOS).save(sl)
run('ffmpeg','-y','-loop','1','-framerate','30','-t','4.5','-i',sl,'-i',f('f846020c'),
 '-filter_complex',"[0:v]eq=brightness='0.035*sin(2*PI*t/2.2)':eval=frame,fade=t=in:st=0:d=0.25,fade=t=out:st=4.2:d=0.3,format=yuv420p[v];[1:a]atrim=0:4.5,afade=t=in:st=0:d=0.15,afade=t=out:st=3.7:d=0.8,aresample=48000,aformat=channel_layouts=stereo[a]",
 '-map','[v]','-map','[a]','-t','4.5','-c:v','libx264','-crf','14','-c:a','aac','-b:a','192k','-r','30',f'{S}/slide.mp4')
parts.append(f'{S}/slide.mp4')
# part1 audio is mono?; normalise via concat filter
cmd = ['ffmpeg','-y']
for p in parts: cmd += ['-i', p]
n = len(parts)
fc = ''.join(f'[{i}:v]setsar=1[v{i}];[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}];' for i in range(n))
fc += ''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[v][a]'
cmd += ['-filter_complex',fc,'-map','[v]','-map','[a]','-c:v','libx264','-crf','15','-preset','medium','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-movflags','+faststart',f'{OUT}/AI_NATI_ESHKOL_NEWS_EP01_DRAFT.mp4']
run(*cmd)
print('done', dur(f'{OUT}/AI_NATI_ESHKOL_NEWS_EP01_DRAFT.mp4'))
