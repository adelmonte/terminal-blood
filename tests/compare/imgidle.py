from stress import *
t=sys.argv[1]; r=Run(EXE[t],['-e','sh','-c',os.path.expanduser("~/Documents/Development/fetch/target/release/fetch")+"; exec cat"],cfg,tag='ii-'+t,size=(900,800)); c=r.c; c.focus(); c.pump(3,cap=3); u=cpu(r.p.pid); f=c.frames; c.pump(9,cap=9); print(f'{t}: {(cpu(r.p.pid)-u)/9*100:.2f}% CPU, {(c.frames-f)/9:.0f} fps, {pss(r.p.pid)} MB'); r.stop()
