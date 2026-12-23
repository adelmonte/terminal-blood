from stress import *
def one(t):
    c=Comp(os.path.abspath(f'st-{t}')); d=os.path.abspath(f'run-start-{t}'); os.makedirs(d,exist_ok=True); open(d+'/c.toml','w').write(cfg)
    env=dict(os.environ,WAYLAND_DISPLAY=c.path); t0=time.perf_counter(); p=subprocess.Popen([EXE[t],'-c',d+'/c.toml','-e','cat'],env=env,stderr=subprocess.DEVNULL)
    while c.frames==0: 
        select.select([c.l]+([c.c] if c.c else []),[],[],.01); c.pump(.001,cap=.001)
        if time.perf_counter()-t0>3: break
    x=time.perf_counter()-t0; u=cpu(p.pid); p.kill(); p.wait(); return x,u
a={'rust':[],'blood':[]}
for i in range(12):
    for t in a: a[t].append(one(t))
for t,v in a.items(): print(f'{t}: start to first frame median {sorted(x for x,_ in v)[6]*1e3:.0f} ms, CPU {sum(u for _,u in v)/12*1e3:.0f} ms')
