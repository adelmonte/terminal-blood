from stress import *
open('tui.py','w').write('''import sys,time
w=sys.stdout.buffer
fr=[]
for k in range(8):
    o=b"\\x1b[?2026h\\x1b[H"
    for y in range(32): o+=b"\\x1b[%dH"%(y+1)+b"".join(b"\\x1b[38;5;%dm%s "%(17+(x*7+y*3+k*5)%200,b"word%d"%((x+y+k)%10)) for x in range(14))
    fr.append(o+b"\\x1b[?2026l")
i=0
while True: w.write(fr[i%8]); w.flush(); i+=1; time.sleep(1/60)
''')
t=sys.argv[1]; r=Run(EXE[t],['-e','python3',os.path.abspath('tui.py')],cfg,tag='busy-'+t); c=r.c; c.focus(); c.pump(1,cap=1); u=cpu(r.p.pid); f=c.frames; c.pump(8,cap=8); print(f'{t}: full screen changing: {(cpu(r.p.pid)-u)/8*100:.1f}% CPU at {(c.frames-f)/8:.0f} fps, {(cpu(r.p.pid)-u)/(c.frames-f)*1e3:.2f} ms per frame, {pss(r.p.pid)} MB'); r.stop()
