import sys,random,threading; from fakeway import *
EXE={'rust':os.path.expanduser('~/.local/bin/terminal-rust'),'blood':os.path.abspath('../tb')}
cfg=open(os.path.expanduser('~/.config/terminal/config.toml')).read()
def cpu(p): f=open(f'/proc/{p}/stat').read().rsplit(')',1)[1].split(); return (int(f[11])+int(f[12]))/os.sysconf('SC_CLK_TCK')
def pss(p): return int([l for l in open(f'/proc/{p}/smaps_rollup') if l.startswith('Pss:')][0].split()[1])//1024
def fuzz(seed):
    old=Comp.pump; Comp.pump=lambda s,t=.12,cap=5,until=None: old(s,min(t,.02) if s.configured else t,.03 if s.configured else cap,until)
    rnd=random.Random(seed); frag=[b'\x1b[',b'\x1b]',b'\x1b_G',b'\x1bP',b'\x1b\\',b'\x07',b';',b':',b'?',b'>',b'm',b'H',b'J',b'K',b'L',b'M',b'P',b'@',b'r',b'S',b'T',b'h',b'l',b'1049',b'2026',b'66;s=2;ab',b'72;t=a',b'99;',b'52;c;aGk=',b'8;;http://a.b/c',b'999999',b'0',b'4294967296','漢字'.encode(),'é\u0301👩‍👩‍👧'.encode(),b'\n',b'\r',b'\t',b'\x08',b'text and ',b'\xff\xfe',b'\x1bc',b'\x1b[?6h',b'\x1b[2;5r',b'\x1b[?69h',b'a=T,f=24,s=2,v=2;AAAAAAAAAAAAAAAA']
    open(f'fuzz{seed}','wb').write(b''.join(rnd.choice(frag) for _ in range(150000)))
    r=Run(EXE['blood'],['-e','sh','-c',f'cat {os.path.abspath("fuzz%d"%seed)}; printf "\\033c\\033[?1049l"; exec probe FINE'],cfg,tag=f'fuzz{seed}'); c=r.c; c.focus()
    for i in range(60):
        c.configure(rnd.randint(1,1400),rnd.randint(1,900)); c.pump(0.02,cap=.05); c.enter(rnd.uniform(-9,900),rnd.uniform(-9,600)); c.button(0x110,1); c.move(rnd.uniform(0,900),rnd.uniform(0,600)); c.button(0x110,0); c.wheel(rnd.randint(-3,3))
        if i%8==0: c.key(rnd.choice([20,28,105,106,104,38]),5)
        if not r.alive(): break
    c.pump(0.5); print(f'fuzz {seed}: alive={r.alive()} errors={c.errors[:2]}',[l for l in r.stop().split('\n') if l and 'XKB' not in l][-3:],flush=True)
def lat(t):
    r=Run(EXE[t],['-e','cat'],cfg,tag='lat-'+t); c=r.c; c.focus(); out=[]
    for i in range(400):
        n=c.frames; k=c.one('wl_keyboard'); t0=time.perf_counter(); c.ev(k,'key',c.ser(),c.ms(),30,1)
        while c.frames==n and time.perf_counter()-t0<.2: select.select([c.c],[],[],.05); c.pump(0,cap=0.0001) if False else c.step()
        out.append(time.perf_counter()-t0); c.ev(k,'key',c.ser(),c.ms(),30,0); time.sleep(.012); c.step()
    out.sort(); m=pss(r.p.pid); r.stop(); return f'{t}: key to frame median {out[200]*1e3:.2f} ms, p95 {out[380]*1e3:.2f} ms; memory {m} MB'
def step(c):
    if select.select([c.c],[],[],0)[0]:
        d,f,_,_=socket.recv_fds(c.c,65536,28); c.buf+=d; c.fds+=f; c.parse()
Comp.step=step
def idle(t):
    r=Run(EXE[t],['-e','cat'],cfg,tag='idle-'+t); c=r.c; c.focus(); c.pump(1,cap=1); a=cpu(r.p.pid); f=c.frames; c.pump(10,cap=10); b=cpu(r.p.pid); g=c.frames; c.focus(False); c.pump(1,cap=1); x=cpu(r.p.pid); c.pump(10,cap=10); y=cpu(r.p.pid); r.stop(); return f'{t}: focused {(b-a)*10:.1f}% ({(g-f)/10:.0f} frames/s), unfocused {(y-x)*10:.1f}%'
def speed(t):
    if not os.path.exists('big'):
        rnd=random.Random(1); open('big','w').write(''.join(f'\x1b[3{rnd.randint(1,7)}m'+' '.join(rnd.choice(('output','of','a','build','warning:','src/main.rs','│','0x7ffe')) for _ in range(rnd.randint(3,18)))+'\x1b[m\n' for _ in range(260000)))
    r=Run(EXE[t],['-e','sh','-c','read x; for i in 1 2 3 4 5; do cat big; done; exec probe DONE'],cfg,tag='speed-'+t); c=r.c; c.focus()
    # cwd is /tmp, so give the path
    r.stop(); p=os.path.abspath('big'); r=Run(EXE[t],['-e','sh','-c',f'read x; date +%s%N >$OUT/t0; for i in 1 2 3 4 5; do cat {p}; done; printf "\\033[6n"; read -n1 x 2>/dev/null; date +%s%N >$OUT/t1; exec sleep 9'],cfg,tag='speed-'+t); c=r.c; c.focus(); c.key(28)
    c.pump(60,cap=60,until=lambda:os.path.exists(r.dir+'/t1') and os.path.getsize(r.dir+'/t1')); s=(int(open(r.dir+'/t1').read())-int(open(r.dir+'/t0').read()))/1e9; m=pss(r.p.pid); r.stop(); return f'{t}: {5*os.path.getsize("big")/s/1e6:.0f} MB/s, {m} MB memory after'
if __name__=='__main__':
    if sys.argv[1]=='fuzz':
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as e: list(e.map(fuzz,range(int(sys.argv[2]),int(sys.argv[2])+8)))
    else: print(globals()[sys.argv[1]](sys.argv[2]),flush=True)
