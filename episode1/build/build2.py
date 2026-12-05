import subprocess, glob, json, os, re
from PIL import Image, ImageDraw, ImageFont
from bidi.algorithm import get_display
U = glob.glob('/root/.claude/uploads/*')[0]
B = '/tmp/claude-0/-home-user-AI-STUDIO/0fd02afd-6142-5f6d-bddd-4d5e7feb92db'
S = f'{B}/scratchpad/v2'; IMG = f'{B}/images'
OUT = '/home/user/AI-STUDIO/episode1'
os.makedirs(S, exist_ok=True)
TR = json.load(open('/tmp/m/tr.json'))
def f(p): return glob.glob(f'{U}/{p}*')[0]
MUS = f('d86875a4')
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); raise SystemExit(1)
def dur(p): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
def words(key):
    return [(w[0], w[1], w[2].strip()) for s in TR[[k for k in TR if k.startswith(key)][0]] for w in s['words']]
def make_panel(logo=True, name='panel'):
    im = Image.new('RGB',(1080,1920))
    px = im.load()
    for y in range(1920):
        t=y/1919; c=(int(6+10*t),int(18+20*(1-abs(2*t-1))),int(52+30*(1-t)))
        for x in range(1080): px[x,y]=c
    if not logo:
        im.save(f'{S}/{name}.png'); return
    lg = Image.open(f'{IMG}/2.webp').convert('RGB').crop((100,250,840,560))   # logo block from the supplied slide
    lg = lg.resize((int(740*0.62),int(310*0.62)), Image.LANCZOS)
    im.paste(lg,((1080-lg.width)//2,(253-lg.height)//2+6))
    im.save(f'{S}/{name}.png')
make_panel(); make_panel(False,'panel_nologo')
# ---------- static layers (cut from still images / the clip's own first frame; never regenerated)
still = Image.open(f'{IMG}/1.webp').convert('RGB').resize((1080,1920), Image.LANCZOS)
still.crop((0,1530,1080,1790)).save(f'{S}/tagbar.png'); still.crop((0,1626,1080,1790)).save(f'{S}/bar.png')
def first_frame(key):
    out = f'{S}/ff_{key}.png'
    run('ffmpeg','-y','-i',f(key),'-vf','select=eq(n\\,0),scale=1080:1920:flags=lanczos','-frames:v','1',out)
    return Image.open(out).convert('RGB')
def studio_layers(key, ybot):
    im = first_frame(key)
    im.crop((540,128,1052,338)).save(f'{S}/logo_{key}.png'); im.crop((0,ybot,1080,1920)).save(f'{S}/bot_{key}.png')
    return [(f'{S}/logo_{key}.png',540,128),(f'{S}/bot_{key}.png',0,ybot)]
def fit_layers(key):
    p=f(key); o=f'{S}/ff_{key}.png'
    run('ffmpeg','-y','-i',p,'-vf','select=eq(n\\,0),scale=1080:-2:flags=lanczos','-frames:v','1',o)
    im=Image.open(o).convert('RGB'); h=im.size[1]; y0=int(h*0.78); y_off=(1920-h)//2
    im.crop((0,y0,1080,h)).save(f'{S}/fitbar_{key}.png'); return [(f'{S}/fitbar_{key}.png',0,y_off+y0)]
def make_bar(text, out, height=164):
    im = Image.open(f'{S}/bar.png').convert('RGB'); W,H = im.size
    col = [im.getpixel((226,y)) for y in range(H)]
    o = im.copy(); px = o.load()
    for y in range(H):
        for x in range(236,W-6): px[x,y]=col[y]
    d = ImageDraw.Draw(o); sz = 66
    while True:
        ft = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', sz); w = d.textlength(text, font=ft)
        if w <= 780: break
        sz -= 2
    d.text((W-40-w, (H-sz)//2-8), text, font=ft, fill=(255,255,255))
    if height!=H: o = o.resize((W,height), Image.LANCZOS)
    o.save(out); return out
make_bar('תחבורה ציבורית באחריות הציבור', f'{S}/bar_summary.png')
make_bar('כשההורים הופכים לנהגי מוניות', f'{S}/bar_mom.png', 190)
# studio bar re-titled for the Ashkelon topic (same design, only the words change)
def studio_ash():
    im = first_frame('e6623fda').crop((0,1440,1080,1920)); px = im.load()
    for y in range(1545-1440,1645-1440):
        c = px[226,y]
        for x in range(236,1048): px[x,y]=c
    for y in range(1660-1440,1720-1440):
        c = px[158,y]
        for x in range(190,1005): px[x,y]=c
    d = ImageDraw.Draw(im); FB='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
    ft = ImageFont.truetype(FB, 84); t='החזרה מאשקלון'; w=d.textlength(t,font=ft); d.text((1040-w,1560-1440),t,font=ft,fill=(255,255,255))
    ft = ImageFont.truetype(FB, 40); t='קו 36 · אשקלון'; w=d.textlength(t,font=ft); d.text((1000-w,1670-1440),t,font=ft,fill=(20,30,60))
    im.save(f'{S}/bot_ash.png'); return [(f'{S}/logo_e6623fda.png',540,128),(f'{S}/bot_ash.png',0,1440)]
# closing: reveal graphics only as they are spoken
def closing_patches():
    im = Image.open(f'{S}/bot_32959590.png').convert('RGB'); px = im.load(); W,H = im.size
    def patch(name, x0,y0,x1,y1, sx):
        p = Image.new('RGB',(x1-x0,y1-y0)); pp = p.load()
        for y in range(y0,y1):
            c = px[sx,y]
            for x in range(x0,x1): pp[x-x0,y-y0]=c
        p.save(f'{S}/{name}.png'); return f'{S}/{name}.png',x0,1392+y0
    A = patch('pa',50,362,1030,515,20); B = patch('pb',50,420,1030,515,20)
    Rt = patch('pr',700,170,1000,360,388); Mt = patch('pm',410,170,690,360,388); Lt = patch('pl',80,170,385,360,388)
    return [(*Mt,0,5.1),(*Rt,0,5.95),(*Lt,0,6.8),(*A,0,9.08),(*B,0,10.8)]
LAY = {
 'a89a7d41': [(f'{S}/bar_mom.png',0,1502)],
 'b5fc483d': [(f'{S}/tagbar.png',0,1530)],
 '12badfdf': [(f'{S}/bar.png',0,1626)],
 'ff7546e2': [(f'{S}/bar.png',0,1626)],
 '059410f5': studio_layers('059410f5',1440),
 'e6623fda': studio_layers('e6623fda',1440),
 '32959590': studio_layers('32959590',1392),
 '2f92851a': [(f'{S}/tagbar.png',0,1530)],
 '745ca067': [(f'{S}/bar.png',0,1626)],
 'c1796e1c': [(f'{S}/bar_summary.png',0,1626)],
}
LAY['e6623fda'] = studio_ash()
CLOSE_OVER = closing_patches()
# ---------- Ashkelon data card (Hebrew text laid out in the editor; data only from the recorded dialogue)
def card():
    FB = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
    rows = [('האוטובוס שהוחמץ: 13:00',(235,240,255,255),64,92),('האוטובוס הבא: 18:35',(235,240,255,255),64,92),('5 שעות ו-35 דקות המתנה',(255,214,64,255),84,130)]
    W=1000; HH=100
    for k in range(4):
        H = HH+sum(r[3] for r in rows[:k])+ (14 if k else 0)
        im = Image.new('RGBA',(W,H+10),(0,0,0,0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0,0,W-1,H+8),radius=20,fill=(9,24,64,242),outline=(140,185,255,255),width=4)
        d.rounded_rectangle((0,0,W-1,HH-6),radius=20,fill=(200,22,36,255)); d.rectangle((0,50,W-1,HH-6),fill=(200,22,36,255))
        def rt(txt, y, size, fill, x=W-44):
            ft = ImageFont.truetype(FB, size); w = d.textlength(txt, font=ft); d.text((x-w, y), txt, font=ft, fill=fill)
        rt('קו 36 · מאשקלון', 14, 66, (255,255,255,255))
        y = HH+8
        for i,(t,c,sz,rh) in enumerate(rows[:k]):
            if i==2: d.line((44,y-4,W-44,y-4), fill=(140,185,255,255), width=3); y += 8
            rt(t, y+(rh-sz)//2-6, sz, c); y += rh
        im.save(f'{S}/card{k+1}.png')
card()
# ---------- segments
SEGS = []  # (label, file, start, end, extra_hold, layers, subs-key, subs-style)
def seg(label, key, fit=False, whole=False, head=0.12, tail=0.30, freeze=0.0, layers=None, subs=True, sstyle='N', over=None, a_vol=1.0, tbounds=None):
    p = f(key); d = dur(p); w = [x for x in words(key)] if subs else []
    if whole or not w: a, b = 0.0, d
    else:
        a = max(0.0, w[0][0]-head); b = min(d, w[-1][1]+tail)
    if tbounds: a, b = tbounds
    out = f'{S}/{label}.mp4'
    ly = (LAY.get(key,[]) if layers is None else layers)
    ins = ['-ss',f'{a:.3f}','-to',f'{b:.3f}','-i',p]; fc = '[0:v]scale=1080:1920:flags=lanczos,fps=30,setsar=1[v0]'; last='v0'
    if fit:
        fc = f'movie={S}/panel_nologo.png,loop=loop=-1:size=1,fps=30[pn];[0:v]fps=30,setsar=1,scale=1080:-2:flags=lanczos[ffg];[pn][ffg]overlay=0:(H-h)/2:shortest=1[v0]'
    for i,(png,x,y) in enumerate(ly):
        ins += ['-i',png]; fc += f';[{last}][{i+1}:v]overlay={x}:{y}[o{i}]'; last=f'o{i}'
    n = len(ly)
    for j,(png,x,y,t0,t1) in enumerate(over or []):   # (png,x,y,t0,t1) in source time
        ins += ['-i',png]
        fc += f';[{last}][{n+1+j}:v]overlay={x}:{y}:enable=\'between(t,{t0-a:.2f},{t1-a:.2f})\'[oz{j}]'; last=f'oz{j}'
    tp = f',tpad=stop_mode=clone:stop_duration={freeze}' if freeze else ''
    fc += f';[{last}]format=yuv420p{tp}[v]'
    ap = f',apad=pad_dur={freeze}' if freeze else ''
    fc += f';[0:a]aresample=48000,aformat=channel_layouts=stereo,dynaudnorm=f=150:g=15{ap}[a]'
    run('ffmpeg','-y',*ins,'-filter_complex',fc,'-map','[v]','-map','[a]','-c:v','libx264','-crf','14','-preset','medium','-c:a','aac','-b:a','192k','-r','30',out)
    # captions (source time -> segment time)
    ev = []
    if subs and w and not whole:
        ev = chunks(w, a, sstyle)
    elif subs and w and whole and key not in ('aa3c93c1','347e33d7'):
        ev = chunks(w, a, sstyle)
    SEGS.append(dict(label=label,key=key,file=out,dur=dur(out),subs=ev,src=(a,b,d)))
FIX = {'אשכול.':'באשכול.'}
def chunks(w, a, style):
    # group words into chunks <=6 words, break after commas; captions never show words before they are spoken
    out, cur = [], []
    for i,x in enumerate(w):
        cur.append(x)
        end = x[2].endswith((',','.','?','!'))
        if len(cur)>=6 or (x[2].endswith(',') and len(cur)>=3) or (end and len(cur)>=2) or i==len(w)-1:
            out.append(cur); cur=[]
    ev = []
    for i,c in enumerate(out):
        t0 = c[0][0]-a; t1 = (out[i+1][0][0]-a-0.03) if i+1<len(out) else c[-1][1]-a+0.45
        t1 = max(t1, t0+0.9) if i+1==len(out) else t1
        ev.append((t0,t1,' '.join(x[2] for x in c),style))
    return ev
_w = words('a787927d')
def _t(tok):
    for x in _w:
        if x[2].strip(' .,')==tok: return x[0]
t_kav=_t('קו'); t_13=_t('13'); t_635=[x[0] for x in _w if '35' in x[2]][-1]
_end=dur(f('a787927d'))
CARD=[(f'{S}/card1.png',40,1430,t_kav,_end),(f'{S}/card2.png',40,1430,t_13,_end),(f'{S}/card3.png',40,1430,t_635,_end),(f'{S}/card4.png',40,1430,t_635+1.0,_end)]
print('card times',t_kav,t_13,t_635)
def nseg(label, vkey, akey, mode, fit=False):
    ap=f(akey); ad=dur(ap); T=round(ad+0.45,2); vp=f(vkey)
    base=f'{S}/{label}_base.mp4'
    if fit: vf=f'movie={S}/panel.png,loop=loop=-1:size=1,fps=30[pn];[in]fps=30,setsar=1,scale=1080:-2:flags=lanczos[ffg];[pn][ffg]overlay=0:(H-h)/2:shortest=1[out]'
    else: vf='scale=1080:1920:flags=lanczos,fps=30,setsar=1'
    if fit:
        fcx = vf.replace('[in]','[0:v]').replace('[out]',',format=yuv420p[o]')
        run('ffmpeg','-y','-i',vp,'-an','-filter_complex',fcx,'-map','[o]','-c:v','libx264','-crf','14',base)
    else:
        run('ffmpeg','-y','-i',vp,'-an','-vf',vf+',format=yuv420p','-c:v','libx264','-crf','14',base)
    bd=dur(base); out=f'{S}/{label}.mp4'; vid=f'{S}/{label}_v.mp4'
    if mode=='soldier':
        parts=[]
        def piece(name, ss, to, vfx, rev=False):
            o=f'{S}/{label}_{name}.mp4'
            f_ = vfx + (',reverse' if rev else '')
            run('ffmpeg','-y','-ss',str(ss),'-to',str(to),'-i',base,'-an','-vf',f_+',setsar=1,fps=30,format=yuv420p','-c:v','libx264','-crf','14',o); parts.append(o)
        # A wide, B medium reframe (digital punch-in, no stretch), C wide reversed with slow push
        piece('a',0,4.4,'null')
        piece('b',2.0,6.0,"crop=700:1244:380:520,scale=1080:1920:flags=lanczos")
        piece('c',1.5,6.0,"zoompan=z='1.0+0.0002*on':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s=1080x1920:fps=30",True)
        run('ffmpeg','-y',*sum([['-i',p] for p in parts],[]),'-filter_complex','[0:v][1:v][2:v]concat=n=3:v=1:a=0,trim=duration=%s,setpts=PTS-STARTPTS'%T,'-an','-c:v','libx264','-crf','14',vid)
    elif mode=='boomerang':
        run('ffmpeg','-y','-stream_loop','3','-i',base,'-an','-vf','split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0','-t',str(T),'-c:v','libx264','-crf','14',vid) if False else None
        run('ffmpeg','-y','-i',base,'-filter_complex',f'[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0,loop=loop=2:size=1000,trim=duration={T},setpts=PTS-STARTPTS,format=yuv420p','-an','-c:v','libx264','-crf','14',vid)
    else:
        src = base
        fr=f'{S}/{label}_fr.png'
        run('ffmpeg','-y','-ss',f'{max(bd-0.05,0):.2f}' if mode=='freeze' else '0','-i',base,'-frames:v','1',fr)
        rest = T-bd if mode=='freeze' else T
        n = int(rest*30)+1
        hold=f'{S}/{label}_hold.mp4'
        run('ffmpeg','-y','-loop','1','-framerate','30','-t',f'{rest:.2f}','-i',fr,'-vf',f"scale=2160:-1,zoompan=z='1.0+0.05*on/{n}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s=1080x1920:fps=30,format=yuv420p",'-an','-c:v','libx264','-crf','14',hold)
        if mode=='freeze':
            run('ffmpeg','-y','-i',base,'-i',hold,'-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0,trim=duration=%s,setpts=PTS-STARTPTS'%T,'-an','-c:v','libx264','-crf','14',vid)
        else:
            run('ffmpeg','-y','-i',hold,'-vf',f'trim=duration={T},setpts=PTS-STARTPTS','-an','-c:v','libx264','-crf','14',vid)
    run('ffmpeg','-y','-i',vid,'-i',ap,'-filter_complex',f'[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=150|150,dynaudnorm=f=150:g=15,apad=whole_dur={T}[a]','-map','0:v','-map','[a]','-t',str(T),'-c:v','copy','-c:a','aac','-b:a','192k',out)
    w=[x for x in words(akey)]
    SEGS.append(dict(label=label,key=akey+'+'+vkey,file=out,dur=dur(out),subs=chunks(w,-0.15,'N'),src=(0,T,T)))
def times(key):
    w=words(key); g=lambda t:[x[0] for x in w if x[2].strip(' .,')==t]
    return g
seg_defs = [
 ('anchor_open','059410f5',dict(whole=True)),
 ('rep_terminal','650acce0',dict(whole=True)),
 ('rep_narration_mom','a89a7d41',dict(whole=True,fit=True)),
 ('mom_beeri','2a5df416',dict(whole=True)),
 ('rep_2h40','6099f837',dict()),
 ('mom_class','71744369',dict(tail=0.5)),
 ('NARR',('narr_soldier','7435e4be','87e1a84c','soldier',False),None),
 ('sol_base','b3a7c5d4',dict()),
 ('rep_tzelim','4025f773',dict()),
 ('bus_arrives','347e33d7',dict(whole=True,subs=False)),
 ('rep_why','b160b144',dict()),
 ('sol_nospace','7c37f9fb',dict(tail=0.45)),
 ('NARR',('narr_ashkelon','a787927d','88ae8839','first',False),None),
 ('rep_ashkelon','a787927d',dict(whole=True,over=CARD)),
 ('anchor_ashkelon','e6623fda',dict(whole=True)),
 ('rep_dinner_charger','40ca3861',dict(whole=True)),
 ('NARR',('narr_teens','4c280e25','39ca8779','freeze',True),None),
 ('rep_asks_boy','12badfdf',dict(whole=True)),
 ('boy_dad','2f92851a',dict(tail=0.4)),
 ('boy_china','b5fc483d',dict(whole=True)),
 ('rep_asks_girl','ff7546e2',dict(whole=True)),
 ('girl_cart','745ca067',dict(whole=True,freeze=0.4)),
 ('rep_summary','c1796e1c',dict(whole=True)),
 ('anchor_close','32959590',dict(whole=True,freeze=0.65,sstyle='C',over=CLOSE_OVER)),
]
# opening (3.5s) built earlier; reuse
OPEN = f'{S}/open.mp4'
Image.open(f'{IMG}/2.webp').convert('RGB').resize((1080,1920), Image.LANCZOS).crop((60,1490,1020,1570)).save(f'{S}/satire.png')
run('ffmpeg','-y','-loop','1','-framerate','30','-t','3.5','-i',f'{B}/scratchpad/logo.png','-loop','1','-framerate','30','-t','3.5','-i',f'{S}/satire.png','-i',MUS,'-filter_complex',
 "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5,eq=brightness=-0.15[bg];[b]scale=2160:-1,zoompan=z='1.0+0.06*on/105':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s=1080x826:fps=30[fg];[bg][fg]overlay=0:(H-h)/2:shortest=1[m];[m][1:v]overlay=60:1500:shortest=1,fade=t=in:st=0:d=0.15,fade=t=out:st=3.3:d=0.2,format=yuv420p[v];[2:a]atrim=0:3.5,afade=t=out:st=3.0:d=0.5,aresample=48000,aformat=channel_layouts=stereo[a]",
 '-map','[v]','-map','[a]','-t','3.5','-r','30','-c:v','libx264','-crf','14','-c:a','aac','-b:a','192k',OPEN)
SEGS.append(dict(label='opening',key='f846020c(music)',file=OPEN,dur=dur(OPEN),subs=[],src=(0,3.5,8.28)))
for lab,key,kw in seg_defs:
    if lab=='NARR':
        nseg(*key); continue
    if key is None:
        o = f'{S}/teen_still.mp4'
        run('ffmpeg','-y','-loop','1','-framerate','30','-t','2.4','-i',f'{IMG}/1.webp','-i',MUS,'-filter_complex',
          "[0:v]scale=2160:-1,zoompan=z='1.0+0.05*on/72':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s=1080x1920:fps=30,fade=t=in:st=0:d=0.1,format=yuv420p[v];[1:a]atrim=0:2.4,volume=0.35,afade=t=in:st=0:d=0.2,afade=t=out:st=1.8:d=0.6,aresample=48000,aformat=channel_layouts=stereo[a]",
          '-map','[v]','-map','[a]','-t','2.4','-c:v','libx264','-crf','14','-c:a','aac','-b:a','192k','-r','30',o)
        SEGS.append(dict(label=lab,key='1.webp(image)',file=o,dur=dur(o),subs=[],src=(0,2.4,2.4))); continue
    seg(lab,key,**kw)
# end slide 4.5s
sl = f'{S}/slide.mp4'
Image.open(f'{IMG}/2.webp').convert('RGB').resize((1080,1920), Image.LANCZOS).save(f'{S}/slide.png')
run('ffmpeg','-y','-loop','1','-framerate','30','-t','4.5','-i',f'{S}/slide.png','-i',MUS,'-filter_complex',
 "[0:v]eq=brightness='0.035*sin(2*PI*t/2.2)':eval=frame,fade=t=in:st=0:d=0.25,fade=t=out:st=4.2:d=0.3,format=yuv420p[v];[1:a]atrim=0:4.5,afade=t=in:st=0:d=0.15,afade=t=out:st=3.7:d=0.8,aresample=48000,aformat=channel_layouts=stereo[a]",
 '-map','[v]','-map','[a]','-t','4.5','-c:v','libx264','-crf','14','-c:a','aac','-b:a','192k','-r','30',sl)
SEGS.append(dict(label='end_slide',key='slide(image)+f846020c',file=sl,dur=dur(sl),subs=[],src=(0,4.5,4.5)))
# ---------- ASS
FIXT = lambda t: t.replace('אשכול.','באשכול.') if t=='אשכול.' else t
import unicodedata
def clean(t):
    t = unicodedata.normalize('NFC', t)
    t = ''.join(ch for ch in t if not (0x0591<=ord(ch)<=0x05BD or ord(ch)==0x05BF or ord(ch) in (0x05C1,0x05C2,0x05C4,0x05C5,0x05C7)))
    return '\u200f'+t.strip()
def ts(t):
    h=int(t//3600); m=int(t%3600//60); s=t%60; return f'{h}:{m:02d}:{s:05.2f}'
ass = ["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 0","",
"[V4+ Styles]","Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
"Style: N,Liberation Sans,70,&H00FFFFFF,&H00FFFFFF,&H00201008,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,70,170,495,0",
"Style: C,Liberation Sans,70,&H00FFFFFF,&H00FFFFFF,&H00201008,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,70,170,565,0","",
"[Events]","Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
FIXTEXT = {'עם 6 .35':'', }
t0 = 0.0; table = []
for s in SEGS:
    for (a,b,txt,st) in s['subs']:
        txt = txt.replace('אימא','אמא').replace('6 .35','6:35').replace('13 בצהריים','13:00 בצהריים').replace('40 דקות','40 דקות')
        if txt.strip()=='אשכול.': pass
        txt = txt.replace('בתחבורה הציבורית אשכול','בתחבורה הציבורית באשכול')
        ass.append(f'Dialogue: 0,{ts(t0+a)},{ts(min(t0+b,t0+s["dur"]))},{st},,0,0,0,,{clean(txt)}')
    s['t0'] = t0; t0 += s['dur']
open(f'{S}/subs.ass','w').write('\n'.join(ass))
json.dump([{k:v for k,v in s.items() if k!='subs'} for s in SEGS], open(f'{S}/timeline.json','w'), ensure_ascii=False, indent=1)
# ---------- final concat + captions + loudness
cmd = ['ffmpeg','-y']
for s in SEGS: cmd += ['-i', s['file']]
n = len(SEGS)
fc = ''.join(f'[{i}:v]setsar=1[v{i}];[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}];' for i in range(n))
fc += ''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[cv][ca];[cv]subtitles={S}/subs.ass[v];[ca]loudnorm=I=-16:TP=-1.5:LRA=11[a]'
cmd += ['-filter_complex',fc,'-map','[v]','-map','[a]','-c:v','libx264','-crf','23','-preset','slow','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-movflags','+faststart',f'{OUT}/ESHKOL_NEWS_V7_PARTIAL.mp4']
run(*cmd)
print('total', dur(f'{OUT}/ESHKOL_NEWS_V7_PARTIAL.mp4'))
for s in SEGS: print(f"{s['t0']:7.2f} {s['dur']:5.2f} {s['label']}")
