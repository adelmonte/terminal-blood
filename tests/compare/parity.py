import sys,json,re; from fakeway import *
EXE={'rust':os.path.expanduser("~/.local/bin/terminal-rust"),'blood':os.path.abspath('../tb')}
SC={}
def sc(f): SC[f.__name__]=f; return f
L=0x110;Rt=0x111;Mi=0x112
def new(tag,args,cfg='',**k): r=Run(EXE[tag],args,cfg,tag=tag+'-'+cur,**k); r.c.focus(); r.c.got_at=0; return r
KEYS=dict(esc=1,one=2,minus=12,equal=13,bs=14,tab=15,q=16,lb=26,ret=28,a=30,semi=39,z=44,slash=53,space=57,f1=59,f5=63,f12=88,home=102,up=103,pgup=104,left=105,right=106,end=107,down=108,pgdn=109,ins=110,dele=111,kp7=71,kp5=76,kpent=96,kpplus=78,lctrl=29,lshift=42,lalt=56,sup=125)
MODS=dict(none=0,shift=1,ctrl=4,alt=8,ctrlalt=12,ctrlshift=5,altshift=9,logo=64)
def keys(tag,seq,out,locked=0,cfg=''):
    r=new(tag,['-e','probe',seq],cfg)
    for mn,m in MODS.items():
        for k,c in KEYS.items():
            if m==5 and k in('q','ret','lb','f5','equal','minus','bs','tab','left','right','home','end','up','down','pgup','pgdn','dele','ins','f1','f12','one'): continue
            if m==4 and k in('tab',): continue
            r.c.key(c,m,locked=locked); out[f'{mn}+{k}']=r.got()
    return r
@sc
def keys_legacy(t,o): return keys(t,'',o)
@sc
def keys_appcursor_numlock(t,o): return keys(t,'\\x1b[?1h',o,16)
@sc
def keys_kitty1(t,o): return keys(t,'\\x1b[>1u',o)
@sc
def keys_kitty31(t,o): return keys(t,'\\x1b[>31u',o)
@sc
def keys_kitty15_num(t,o): return keys(t,'\\x1b[>15u',o,18)
@sc
def repeat(t,o):
    r=new(t,['-e','probe','']); r.c.key(30,hold=0.6); d=r.got(); o['repeats']=6<len(d)<12; o['only a']=set(d)
    return r
def mouse(t,seq,o,cfg=''):
    r=new(t,['-e','probe',seq],cfg); c=r.c
    c.enter(100,100); o['enter']=r.got()
    for b in(L,Mi,Rt,0x113):
        c.button(b,1); o[f'd{b:x}']=r.got(); c.move(140,120); o[f'm{b:x}']=r.got(); c.move(141,120); c.button(b,0); o[f'u{b:x}']=r.got()
    c.move(200,200); o['move']=r.got(); c.wheel(1); o['wheel down']=r.got(); c.wheel(-2); o['wheel up']=r.got(); c.touch(40); o['touch']=r.got(); c.touch(-400); o['touch up']=r.got()
    c.mods(1); c.button(L,1); c.move(300,200); c.button(L,0); o['shift drag']=r.got(); c.mods(4); c.click(); o['ctrl click']=r.got(); c.mods(0)
    c.button(L,1); c.leave(); o['lost']=r.got(); o['shape']=c.shape; o['clip']=c.clip()
    c.enter(-5,-5); c.move(799,599); o['corner']=r.got()
    return r
for n,s in dict(none='',x10='\\x1b[?9h',normal='\\x1b[?1000h',btn='\\x1b[?1002h',anym='\\x1b[?1003h',sgr='\\x1b[?1000h\\x1b[?1006h',sgrany='\\x1b[?1003h\\x1b[?1006h',alt='\\x1b[?1049h',altapp='\\x1b[?1049h\\x1b[?1h',pix='\\x1b[?1003h\\x1b[?1016h').items():
    SC['mouse_'+n]=(lambda s:lambda t,o:mouse(t,s,o))(s)
SC['mouse_nograb']=lambda t,o:mouse(t,'\\x1b[?1000h\\x1b[?1006h',o,'[mouse]\nshift-overrides-grab = false\n')
TXT='first line of words here\\r\\nhttps://example.org/path?q=1 and more\\r\\n\\x1b]8;;https://osc.example/x\\x1b\\\\linked text\\x1b]8;;\\x1b\\\\\\r\\n/usr/bin/file wide \\xe6\\xbc\\xa2\\xe5\\xad\\x97 end\\r\\n'
def geom(r):
    return 10,22 # cell width/height guess in logical px; replaced below
@sc
def select(t,o):
    r=new(t,['-e','probe',TXT],'[mouse]\ncopy-on-select = true\n'); c=r.c
    for y in(8,20,32,44,56,68,80):
        c.enter(60,y); c.click(n=2); o[f'word {y}']=c.clip(); time.sleep(.45); c.click(n=3); o[f'line {y}']=c.clip(); time.sleep(.45)
        c.button(L,1); c.move(160,y+15); c.button(L,0); o[f'drag {y}']=c.clip(); o[f'sel {y}']=r.text('selection'); time.sleep(.45)
        c.click(n=2); c.button(L,1); c.move(200,y+40); o[f'after {y}']=c.clip(); c.button(L,0); o[f'prog {y}']=r.got(); time.sleep(.45); c.click(); o[f'clear {y}']=r.text('selection'); time.sleep(.45)
    c.key(46,5); o['types']=c.sources.get(c.sel)[:4]
    return r
@sc
def paste(t,o):
    r=new(t,['-e','probe','']); c=r.c
    c.set_clip({'text/plain;charset=utf-8':b'one\ntwo\r\nthr\x1bee'}); c.key(47,5); c.pump(); o['plain']=r.got()
    c.set_clip({'TEXT':b'x','image/png':b'zz'}); c.key(47,5); c.pump(); o['TEXT']=r.got()
    c.set_clip({'image/png':b'zz'}); c.key(47,5); c.pump(); o['none']=r.got(); r.stop()
    r=new(t,['-e','probe','\\x1b[?2004h\\x1b[?1004h\\x1b]52;c;aGVsbG8=\\x07']); c=r.c; o['osc52']=c.clip(); c.key(47,5); c.pump(); o['own']=r.got()
    c.set_clip({'text/plain;charset=utf-8':b'one\ntwo\r\nthr\x1bee\xff'}); c.key(47,5); c.pump(); o['bracket']=r.got(); c.focus(False); o['blur']=r.got(); c.focus(); o['focus']=r.got()
    big=b'0123456789'*20000; c.set_clip({'text/plain;charset=utf-8':big[:60000]}); c.key(47,5); c.pump(0.4); o['big']=len(r.got())
    return r
@sc
def links(t,o):
    r=new(t,['-e','probe',TXT],'[links]\nopen-command = ["opener"]\n[[open-actions]]\nprotocol = ["file"]\nmime = ["text/*"]\ncommand = ["opener", "text", "${URL}", "${FILE_PATH}", "${FILE}"]\n'); c=r.c
    for y in(8,20,32,44,56,68,80):
        c.enter(60,y); s=c.shape; c.click(); c.pump(0.2); o[f'{y}']=(s,r.got('spawned')); time.sleep(.45)
    return r
@sc
def filelinks(t,o):
    seq=''.join(f'\\x1b]8;;{u}\\x1b\\\\link link link link\\x1b]8;;\\x1b\\\\\\r\\n\\r\\n\\r\\n' for u in('file:///etc/fstab','file:///usr/bin','file://otherhost/etc/fstab','file:///etc/fst%61b#L3','mailto:a@b.c','file:///nonexistent'))
    r=new(t,['-e','probe','\\x1b]7;file://h/usr/share\\x07'+seq],'[links]\nopen-command = ["opener", "fallback"]\n[[open-actions]]\nprotocol = ["file"]\nmime = ["text/*"]\ncommand = ["opener", "text", "${URL}", "${FILE_PATH}", "${FILE}"]\n[[open-actions]]\nmime = ["inode/directory"]\nwindow = true\ncommand = ["lister", "${FILE_PATH}"]\n'); c=r.c
    for i in range(24):
        y=5+i*14; c.enter(60,y); s=c.shape; c.click(); c.pump(0.15); g=r.got('spawned')
        if g and (not o or list(o.values())[-1]!=(s,g)): o[f'{len(o)}']=(s,g)
        time.sleep(.42)
    o['windows']=[x for i,x in enumerate(c.log) if x[0]=='client' and x not in c.log[:i]]
    return r
@sc
def shell_scroll(t,o):
    r=new(t,['-e','probe',''.join(f'line {i}\\r\\n' for i in range(300))],'[scrollbar]\nmode = "always"\nwidth = 6\n'); c=r.c; c.enter(100,100)
    c.wheel(-1); o['wheel']=r.text(); c.wheel(-3); o['wheel3']=r.text(); c.wheel(1); o['down']=r.text(); c.touch(-300); o['touch']=r.text(); c.touch(-20);c.touch(-20); o['touch2']=r.text()
    c.key(102,5); o['home']=r.text(); c.key(109,5); o['pgdn']=r.text(); c.key(108,5); o['ldown']=r.text(); c.key(103,5); o['lup']=r.text(); c.key(107,5); o['end']=r.text(); c.key(104,5); o['pgup']=r.text()
    c.enter(797,590); o['bar shape']=c.shape; c.button(L,1); c.move(797,300); o['bar']=r.text(); c.move(797,10); o['bar top']=r.text(); c.button(L,0); c.move(400,300); c.key(30); o['key returns']=r.text(); o['got']=r.got()
    c.enter(797,200); c.click(); o['bar click']=r.text(); o['all']=r.text('all')
    return r
@sc
def tabs(t,o):
    r=new(t,['-e','probe','ONE'],'shell = "/bin/sh"\n[tab-bar]\nmin-tabs = 2\n'); c=r.c
    size=lambda: r.text('screen').count('\n')
    o['size1']=size(); c.key(20,5); c.pump(0.3); o['title2']=c.title; o['size2']=size()
    for ch in(18,46,35,24,57,1+1,28): c.key(ch)   # echo 1
    c.pump(0.2); o['shell']=r.text(); c.key(20,5); c.pump(0.3)
    o['set']=r.rc('set-tab-title','my','tab'); c.key(105,5); c.pump(); o['prev']=r.text(); c.key(105,5); c.pump(); o['prev2']=r.text(); c.key(105,5); o['wrap']=r.text(); c.key(106,5); c.pump(); o['next']=(r.text(),c.title)
    c.key(30); o['typed']=r.got(); c.enter(500,5); o['bar shape']=c.shape; c.click(); c.pump(); o['click']=(c.title,r.text()); c.move(20,5); c.click(Mi); c.pump(0.2); o['mid']=(c.title,r.text()); c.move(300,5); c.click(); c.pump(); o['click2']=(c.title,r.text())
    c.key(16,5); c.pump(0.2); o['closed']=(c.title,size(),r.alive()); c.key(16,5); c.pump(0.4); time.sleep(.5); o['alive at end']=r.alive()
    return r
@sc
def splits(t,o):
    acts={'f1':'launch --location=vsplit --cwd=current','f2':'launch --location=hsplit probe two keys2','f3':'neighboring_window left','f4':'neighboring_window right','f5':'move_window left','f6':'resize_window wider 5','f7':'next_layout','f8':'start_resizing_window','f9':'set_tab_title','f10':'nth_window 1','f11':'close_window','f12':'launch --type=overlay probe over keys3'}
    cfg='shell = "/bin/sh"\nenabled-layouts = ["splits","stack","grid","vertical","horizontal"]\n[window]\nmargin = 3\npadding = 4\n[keys]\n'+''.join(f'"{k}" = "{v}"\n' for k,v in acts.items())
    r=new(t,['-e','sh','-c','stty size; exec probe one'],cfg); c=r.c
    sizes=lambda: [r.rc('get-text',f'--match=id:{i}') for i in(1,2,3,4,5,6)]
    F=lambda n: (c.key(58+n if n<11 else 76+n),c.pump(0.25))
    o['start']=sizes(); F(1); o['v']=sizes()
    for ch in(31,20,20,21,57,31,23,44,18,28): c.key(ch)
    c.pump(0.2); o['stty']=sizes(); F(2); c.key(30); o['two got']=(r.got(),r.got('keys2')); o['h']=sizes(); F(3); c.key(30); o['left got']=(r.got(),r.got('keys2')); F(4); F(5); F(6); o['moved']=sizes()
    F(8); c.key(17); c.key(49); c.key(31,4); c.key(1); c.key(30); o['after resize']=(r.got(),r.got('keys2'))
    for i in range(5): F(7); o[f'layout{i}']=sizes(); o[f'title{i}']=c.title
    F(12); c.key(48); o['over']=(r.got(),r.got('keys2'),r.got('keys3'),c.title); c.enter(20,20); c.click(); c.key(30); o['click focus']=(r.got(),r.got('keys2'),r.got('keys3')); c.enter(780,580); c.click(); c.key(30); o['click focus2']=(r.got(),r.got('keys2'),r.got('keys3'))
    c.move(403,100); o['div shape']=c.shape; c.button(L,1); c.move(300,100); c.button(L,0); c.pump(0.2); o['dragged']=sizes()
    F(10); c.key(30); o['nth']=(r.got(),r.got('keys2'),r.got('keys3')); F(9); c.key(45);c.key(14);c.key(21);c.key(28); c.pump(); o['tab title']=c.title
    F(11); o['close1']=sizes(); F(11); o['close2']=sizes(); F(11); F(11); c.pump(0.3); time.sleep(.5); o['alive']=r.alive()
    return r
@sc
def title_bell(t,o):
    r=new(t,['-e','probe','\\x1b]2;my title\\x07\\x07\\x07\\x1b]9;note body\\x07\\x1b]777;notify;Ti\'tle;bo\\\\\\\\dy\\x07\\x1b]99;;kitty note\\x1b\\\\'],'[bell]\ncommand = ["bell", "x"]\n'); c=r.c; c.pump(0.3); o['title']=c.title; o['spawned']=sorted(r.got('spawned').split(b'\n')); r.stop()
    r=new(t,['--title','locked','-e','probe','\\x1b]2;my title\\x07']); o['locked']=r.c.title; r.c.configure(500,300); r.c.pump(0.3); o['dest']=r.c.dest; o['text']=r.text(); o['app']=r.c.app_id
    r.c.key(13,5); r.c.pump(); o['bigger']=r.text().count('\n'); r.c.ev(r.c.tl,'close'); r.c.pump(0.4); time.sleep(.5); o['closed']=r.alive()
    return r
@sc
def oswindow(t,o):
    r=new(t,['-d','/usr/share','-o','window.padding=1','-e','sh','-c','cd /usr/lib; exec probe x'],'[keys]\n"f1" = "launch --type=os-window --cwd=current"\n"f2" = "launch --type=os-window btop -x"\n"f3" = "launch --type=tab --cwd=current pwd"\n'); c=r.c
    c.key(59); c.pump(0.3); c.key(60); c.pump(0.3); o['w']=[x for x in c.log if x[0]=='client']; return r
@sc
def drops(t,o):
    r=new(t,['-e','probe','words to drag\\r\\n']); c=r.c
    c.drag_in({'text/uri-list':b"file:///tmp/a%20b\r\nhttps://x.y/z\r\n",'text/plain':b'no'},100,100); c.pump(0.3); o['files']=(r.got(),c.accepts[-3:],[x for x in c.log if x[0]!='pool']); c.log=[]; c.accepts=[]
    c.drag_in({'text/plain':b'dropped\ntext'},100,100); c.pump(0.3); o['text']=(r.got(),c.log); c.log=[]; c.drag_in({'image/png':b'..'},100,100); o['png']=(r.got(),c.accepts[-2:],c.log); c.log=[]
    c.drag_in({'text/plain':b'left'},100,100,drop=False); o['left']=(r.got(),c.log); c.log=[]
    c.enter(30,10); c.click(n=2); c.pump(0.05); time.sleep(.5); o['sel']=r.text('selection'); c.button(L,1); c.move(33,12); c.move(80,60); c.pump(0.2); src=c.dragged; o['drag out']=([x for x in c.log if x[0]!='pool'],src is not None and c.sources.get(src))
    if src: o['data']=c.read_source(src,'text/plain'); c.ev(src,'dnd_drop_performed'); c.ev(src,'dnd_finished'); c.pump(); o['gone']=src in c.o
    c.button(L,0); o['after']=(r.text('selection'),r.alive()); time.sleep(.45); c.click(n=2); time.sleep(.5); c.click(); o['plain click clears']=r.text('selection')
    return r
@sc
def osc72(t,o):
    r=new(t,['-e','probe','\\x1b]72;t=a:i=7\\x1b\\\\\\x1b]72;t=o:x=1:i=9\\x1b\\\\\\x1b]72;t=q:i=3\\x1b\\\\\\x1b[c\\x1b[>q\\x1b[?u\\x1b]10;?\\x07\\x1b]4;1;?\\x07\\x1b[14t\\x1b[16t\\x1b[18t\\x1bP+q544e\\x1b\\\\\\x1b[?2026$p\\x1b[6n']); c=r.c; o['answers']=r.got()
    c.drag_in({'text/plain':b'hey','text/html':b'<b>'},100,100); o['drop']=r.got(); c.button; c.enter(50,50); c.button(L,1); c.move(52,52); o['small']=r.got(); c.move(80,80); o['gesture']=r.got(); c.button(L,0); o['end']=(c.dragged,r.got())
    return r
@sc
def errors(t,o):
    r=new(t,['-o','nope=3','-o','font.size=9','-e','probe','x'],'[window]\npadding = "a"\n[keys]\n"ctrl+foo" = "copy"\n"ctrl+a" = "bar"\n'); o['text']=r.text(); r.stop()
    r=new(t,['-e','/nonexistent/prog']); r.c.pump(0.5); o['bad prog']=r.alive(); o['code']=r.p.poll(); return r
clean=lambda v:str(v).replace('run-rust','run-X').replace('run-blood','run-X').replace(' (os error 2)','').replace('terminal @: no','terminal  no')
def run(t,name):
    global cur; cur=name; o={}; r=None
    try: r=SC[name](t,o)
    except Exception as e: import traceback; o['EXC']=traceback.format_exc()[-500:]
    if r: o['~errors']=r.c.errors[:3]; o['~stderr']=[l for l in r.stop().split('\n') if 'XKB' not in l and l]
    return o
names=sys.argv[1:] or list(SC); bad=0
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
    with ProcessPoolExecutor(6) as ex:
        fs={(n,t):ex.submit(run,t,n) for n in names for t in EXE}
        for n in names:
            a,b=fs[n,'rust'].result(),fs[n,'blood'].result(); d=[k for k in list(a)+[k for k in b if k not in a] if clean(a.get(k))!=clean(b.get(k))]
            [print('  EXC',n,x['EXC']) for x in(a,b) if 'EXC' in x]; print(f'{"DIFF" if d else "ok  "} {n}: {len(a)} checks, {len(d)} differ')
            for k in d[:int(os.environ.get('N','6'))]: print(f'     {k}\n        rust  {str(a.get(k))[:400]}\n        blood {str(b.get(k))[:400]}')
