import mmap,fcntl; from stress import *
C='[cursor]\nblink-interval = 0.6\nblink-ease = true\n'
def cell(c,i):
    fd,off,st,mod,w,h,f=c.bufs[c.shown]; m=mmap.mmap(fd,off+st*40,mmap.MAP_SHARED,mmap.PROT_READ); fcntl.ioctl(fd,0x40086200,struct.pack('<Q',1))
    x=(3+13*i)*4; d=b''.join(m[off+st*y+x:off+st*y+x+52] for y in range(3,32)); fcntl.ioctl(fd,0x40086200,struct.pack('<Q',5)); m.close(); return d
def lat2(t,hz=120):
    r=Run(EXE[t],['-e','cat'],C,tag='lat2-'+t); c=r.c; c.focus(); c.pump(.2,cap=.3); k=c.one('wl_keyboard'); out=[]; nf=0; c.hold_frames=True; ref=None; nextv=time.perf_counter()
    def tick():
        nonlocal nextv
        now=time.perf_counter()
        if now>=nextv:
            c.fire(); nextv=now+1/hz
        c.step()
    import random; rnd=random.Random(4)
    for i in range(85):
        end=time.perf_counter()+.03+rnd.random()*.05
        while time.perf_counter()<end: tick(); time.sleep(.0001)
        c.ev(k,'key',c.ser(),c.ms(),30,1); t0=time.perf_counter(); n=c.frames; c0=n
        while time.perf_counter()-t0<.1:
            tick()
            if c.frames!=n:
                n=c.frames; d=cell(c,i)
                if ref is None or d==ref: break
        dt=time.perf_counter()-t0
        if ref is None and i==0:
            for _ in range(200): tick(); time.sleep(.0002)
            ref=cell(c,0)
        else: out.append(dt); nf+=n-c0
        c.ev(k,'key',c.ser(),c.ms(),30,0)
    out.sort(); r.stop(); return f'{t}: letter visible: median {out[len(out)//2]*1e3:.2f} ms, mean {sum(out)/len(out)*1e3:.2f}, p95 {out[int(len(out)*.95)]*1e3:.2f} ms; frames per key {nf/len(out):.2f}'
if __name__=='__main__': print(lat2(sys.argv[1]),flush=True)
