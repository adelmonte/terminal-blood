import sys,zlib,base64; from fakeway import *
if not os.path.exists("cmpf"): subprocess.run(["cc","-O2","cmpf.c","-o","cmpf"],check=True)
EXE={'rust':os.path.expanduser('~/.local/bin/terminal-rust'),'blood':os.path.abspath('../tb')}
user=open(os.path.expanduser('~/.config/terminal/config.toml')).read()
def raw(w,h,f): return base64.b64encode(bytes(v for y in range(h) for x in range(w) for v in f(x,y))).decode()
IMG='\\x1b_Ga=T,f=32,s=40,v=30,c=12,r=5;'+raw(40,30,lambda x,y:(x*6,y*8,128,255 if x<20 else 120))+'\\x1b\\\\'
STY='plain \\x1b[1mbold\\x1b[0m \\x1b[3mital\\x1b[0m \\x1b[4mund\\x1b[4:3mcurl\\x1b[0m \\x1b[9mstrike\\x1b[0m \\x1b[7minv\\x1b[0m \\x1b[2mdim\\x1b[0m \\x1b[31mred\\x1b[44m on blue\\x1b[0m \\x1b[38;2;250;150;0mrgb\\x1b[0m\\r\\n'
UNI='\\xe6\\xbc\\xa2\\xe5\\xad\\x97 \\xf0\\x9f\\x98\\x80 \\xef\\x84\\xa0 \\xee\\x82\\xb0 \\xe2\\x94\\x8c\\xe2\\x94\\x80\\xe2\\x94\\x90\\xe2\\x96\\x88\\xe2\\x96\\x91 \\xc3\\xa9 https://a.example/x\\r\\n'
SZ='\\x1b]66;s=2;Big\\x07 \\x1b]66;n=1:d=2;half\\x07\\r\\n\\r\\n'
def shots(t):
    out={}; r=Run(EXE[t],['-o','cursor.blink-interval=0','-o','window.padding=3','-e','probe',STY+UNI+SZ+IMG+''.join(f'\\r\\nrow {i}' for i in range(12))],user,tag='look-'+t); c=r.c; c.focus()
    def s(n): c.pump(.25,cap=1); out[n]=c.snap()
    s('styles'); c.enter(60,8); c.button(0x110,1); c.move(260,30); c.button(0x110,0); s('selection'); c.enter(230,20)
    for x in range(100,420,40):
        c.move(x,22)
        if c.shape==4: break
    s('link hover '+str(c.shape)); c.move(500,400); c.focus(False); s('unfocused'); c.focus()
    c.key(20,5); c.pump(.4); r.rc('set-tab-title','a tab'); s('two tabs'); c.key(20,5); r.rc('set-tab-title','third tab with a rather long name so that it is cut off somewhere, surely it is'); s('three tabs'); c.key(105,5);c.key(105,5); s('first tab')
    c.key(28,5); r.rc('set-tab-title','split'); s('split'); c.configure(500,420); s('resized'); r.stop()
    r=Run(EXE[t],['-o','cursor.blink-interval=0','-o','cursor.shape="beam"','-e','probe',''.join(f'line {i} \\x1b[4{i%8}mx\\x1b[0m\\r\\n' for i in range(200))],user,tag='look2-'+t); c=r.c; c.focus(); s('beam'); c.enter(100,100); c.wheel(-4); s('scrolled'); c.key(13,5); s('bigger font'); r.stop()
    return out
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as e: a,b=e.map(shots,['rust','blood'])
    for k in a:
        n=k.replace(' ','_'); (w,h,f,d),(w2,h2,f2,d2)=a[k],b.get(k,(0,0,0,b''))
        if (w,h)!=(w2,h2): print(k,'SHAPE/NAME',w,h,w2,h2); continue
        bgr=f in(0x34325241,0x34325258); open(f'l-{n}-r','wb').write(d); open(f'l-{n}-b','wb').write(d2); png(f'l-{n}-r.png',w,h,d,bgr); png(f'l-{n}-b.png',w,h,d2,bgr)
        print(f'{k} {w}x{h}:',subprocess.run(['./cmpf',f'l-{n}-r',f'l-{n}-b',str(w),str(h)],capture_output=True,text=True).stdout.strip())
    if set(b)-set(a): print('extra',set(b)-set(a))
