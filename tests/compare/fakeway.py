import os,socket,struct,select,time,glob,subprocess,ctypes,array,signal
import xml.etree.ElementTree as ET
R=os.path.expanduser('~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/')
P=R+'wayland-protocols-0.32.13/protocols/'
FILES=[R+'wayland-client-0.31.15/wayland.xml',P+'stable/linux-dmabuf/linux-dmabuf-v1.xml',P+'stable/viewporter/viewporter.xml',P+'stable/xdg-shell/xdg-shell.xml',P+'staging/cursor-shape/cursor-shape-v1.xml',P+'staging/fractional-scale/fractional-scale-v1.xml',P+'staging/xdg-activation/xdg-activation-v1.xml',P+'unstable/xdg-decoration/xdg-decoration-unstable-v1.xml']
IF={}
for f in FILES:
    for i in ET.parse(f).getroot().iter('interface'):
        def msgs(tag):
            out=[]
            for m in i.findall(tag):
                out.append((m.get('name'),[(a.get('name'),a.get('type'),a.get('interface')) for a in m.findall('arg')]))
            return out
        IF[i.get('name')]=(msgs('request'),msgs('event'))
GLOBALS=[('wl_compositor',6),('wl_subcompositor',1),('wl_shm',1),('wl_output',4),('wl_seat',8),('wl_data_device_manager',3),('xdg_wm_base',6),('wp_viewporter',1),('wp_fractional_scale_manager_v1',1),('wp_cursor_shape_manager_v1',1),('zxdg_decoration_manager_v1',1),('xdg_activation_v1',1),('zwp_linux_dmabuf_v1',4)]
def keymap():
    x=ctypes.CDLL('libxkbcommon.so.0'); V=ctypes.c_void_p
    x.xkb_context_new.restype=V; x.xkb_keymap_new_from_names.restype=V; x.xkb_keymap_get_as_string.restype=ctypes.c_char_p
    class N(ctypes.Structure): _fields_=[(n,ctypes.c_char_p) for n in('rules','model','layout','variant','options')]
    c=x.xkb_context_new(0); k=x.xkb_keymap_new_from_names(V(c),ctypes.byref(N(b'evdev',b'pc105',b'us',b'',b'')),0)
    return x.xkb_keymap_get_as_string(V(k),1)+b'\0'
KM=keymap()
def mem(data):
    fd=os.memfd_create('x'); os.write(fd,data); return fd
class Comp:
    def __init__(s,path,scale=180,size=(800,600)):
        s.path=path
        try: os.unlink(path)
        except OSError: pass
        s.l=socket.socket(socket.AF_UNIX); s.l.bind(path); s.l.listen(5)
        s.c=None; s.buf=b''; s.fds=[]; s.o={1:'wl_display'}; s.log=[]; s.serial=10; s.scale=scale; s.size=size
        s.sv=0xfeffffff; s.frames=0; s.commits=0; s.title=None; s.sel=None; s.dragged=None; s.sources={}; s.shape=None; s.offers={}; s.offered=[]; s.configured=False; s.accepts=[]; s.extra=0; s.dest=None; s.damage=0; s.hold_frames=False; s.pending=[]; s.errors=[]
    def find(s,iface): return [k for k,v in s.o.items() if v==iface]
    def one(s,iface): return (s.find(iface) or [0])[0]
    def ev(s,oid,name,*args):
        if not oid: return
        evs=IF[s.o[oid]][1]; op=[e[0] for e in evs].index(name); spec=evs[op][1]; b=b''; fds=[]
        for (n,t,i),a in zip(spec,args):
            if t in('uint','object','new_id'): b+=struct.pack('<I',a&0xffffffff)
            elif t=='int': b+=struct.pack('<i',a)
            elif t=='fixed': b+=struct.pack('<i',round(a*256))
            elif t=='string': d=a.encode()+b'\0'; b+=struct.pack('<I',len(d))+d+b'\0'*(-len(d)%4)
            elif t=='array': b+=struct.pack('<I',len(a))+a+b'\0'*(-len(a)%4)
            elif t=='fd': fds.append(a)
        m=struct.pack('<IHH',oid,op,8+len(b))+b
        try: socket.send_fds(s.c,[m],fds) if fds else s.c.sendall(m)
        except OSError as e: s.errors.append(str(e))
    def ser(s): s.serial+=1; return s.serial
    def ms(s): return int(time.monotonic()*1000)&0xffffffff
    def pump(s,t=0.12,cap=1.5,until=None):
        """handles requests until quiet for t seconds"""
        end=time.time()+cap; last=time.time()
        while time.time()<end and time.time()-last<t:
            if until and until(): return True
            rs=[s.l]+([s.c] if s.c else [])
            r,_,_=select.select(rs,[],[],0.01)
            if s.l in r:
                c,_=s.l.accept()
                if s.c is None: s.c=c
                else:
                    pid=struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[0]
                    s.extra+=1; s.log.append(('client',open(f'/proc/{pid}/cmdline').read().split('\0')[1:-1])); c.close()
                last=time.time()
            if s.c in r and s.c:
                try: d,f,_,_=socket.recv_fds(s.c,65536,28)
                except OSError: d=b'';f=[]
                if not d: s.c=None; return False
                s.buf+=d; s.fds+=f; q=s.parse()
                if q: last=time.time()
        return bool(until and until())
    def parse(s):
        busy=False
        while len(s.buf)>=8:
            oid,op,n=struct.unpack_from('<IHH',s.buf)
            if len(s.buf)<n: break
            m=s.buf[8:n]; s.buf=s.buf[n:]
            iface=s.o.get(oid)
            if not iface: s.errors.append(f'request to unknown object {oid} op {op}'); continue
            name,spec=IF[iface][0][op]; a=[]; p=0
            for (an,t,i) in spec:
                if t=='fd': a.append(s.fds.pop(0)); continue
                if t in('string','array'):
                    L,=struct.unpack_from('<I',m,p); p+=4
                    a.append(None if t=='string' and L==0 else (m[p:p+L-1].decode() if t=='string' else m[p:p+L])); p+=(L+3)&~3; continue
                if t=='new_id' and not i:
                    L,=struct.unpack_from('<I',m,p); p+=4; nm=m[p:p+L-1].decode(); p+=(L+3)&~3; ver,=struct.unpack_from('<I',m,p); p+=4
                    nid,=struct.unpack_from('<I',m,p); p+=4; s.o[nid]=nm; a+= [nm,ver,nid]; continue
                v,=struct.unpack_from('<i' if t in('int','fixed') else '<I',m,p); p+=4
                if t=='fixed': v/=256
                if t=='new_id': s.o[v]=i
                a.append(v)
            h=getattr(s,f'on_{iface}_{name}',None)
            if h: h(oid,*a)
            if name in('destroy','release') or (iface=='wl_data_offer' and name=='destroy'):
                s.o.pop(oid,None)
                if oid<0xff000000: s.ev(1,'delete_id',oid)
            if iface not in('wl_buffer','zwp_linux_buffer_params_v1','zwp_linux_dmabuf_v1','wl_callback') and name not in('frame','attach','damage','damage_buffer','commit'): busy=True
            if name=='commit': busy=busy or not s.quiet_commits
        return busy
    quiet_commits=True
    def on_wl_display_sync(s,o,cb): s.ev(cb,'done',0); s.o.pop(cb); s.ev(1,'delete_id',cb)
    def on_wl_display_get_registry(s,o,r):
        for i,(n,v) in enumerate(GLOBALS): s.ev(r,'global',i+1,n,v)
    def on_wl_registry_bind(s,o,num,nm,ver,nid):
        if nm=='wl_shm': s.ev(nid,'format',0); s.ev(nid,'format',1)
        if nm=='wl_seat': s.ev(nid,'capabilities',3); s.ev(nid,'name','seat0')
        if nm=='wl_output': s.ev(nid,'geometry',0,0,300,200,0,'x','y',0); s.ev(nid,'mode',3,1920,1200,60000); s.ev(nid,'scale',2); s.ev(nid,'done')
    def feedback(s,o,f):
        t=b''.join(struct.pack('<IIQ',fmt,0,mod) for fmt in(0x34325241,0x34325258,0x34324241,0x34324258) for mod in(0,0x00ffffffffffffff))
        dev=struct.pack('<Q',os.stat('/dev/dri/renderD128').st_rdev); fd=mem(t)
        s.ev(f,'format_table',fd,len(t)); s.ev(f,'main_device',dev); s.ev(f,'tranche_target_device',dev); s.ev(f,'tranche_flags',0); s.ev(f,'tranche_formats',b''.join(struct.pack('<H',i) for i in range(8))); s.ev(f,'tranche_done'); s.ev(f,'done'); os.close(fd)
    def on_zwp_linux_dmabuf_v1_get_default_feedback(s,o,f): s.feedback(o,f)
    def on_zwp_linux_dmabuf_v1_get_surface_feedback(s,o,f,surf): s.feedback(o,f)
    def on_zwp_linux_buffer_params_v1_add(s,o,fd,plane,off,stride,mh,ml):
        s.__dict__.setdefault('par',{})[o]=(fd,off,stride,mh<<32|ml)
    def on_zwp_linux_buffer_params_v1_create_immed(s,o,n,w,h,f,fl): s.__dict__.setdefault('bufs',{})[n]=s.par[o]+(w,h,f)
    def on_wl_buffer_destroy(s,o):
        b=s.__dict__.get('bufs',{}).pop(o,None)
        if b: os.close(b[0])
    def snap(s):
        import mmap,fcntl
        fd,off,st,mod,w,h,f=s.bufs[s.shown]
        m=mmap.mmap(fd,off+st*h,mmap.MAP_SHARED,mmap.PROT_READ); fcntl.ioctl(fd,0x40086200,struct.pack('<Q',1))
        d=b''.join(m[off+st*y:off+st*y+w*4] for y in range(h)); fcntl.ioctl(fd,0x40086200,struct.pack('<Q',5)); m.close()
        return w,h,f,d
def png(path,w,h,d,bgr=True):
    import zlib
    a=bytearray(d); 
    if bgr: a[0::4],a[2::4]=d[2::4],d[0::4]
    a[3::4]=b'\xff'*(w*h)
    raw=b''.join(b'\0'+a[y*w*4:(y+1)*w*4] for y in range(h)); k=lambda t,x: struct.pack('>I',len(x))+t+x+struct.pack('>I',zlib.crc32(t+x))
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+k(b'IDAT',zlib.compress(raw))+k(b'IEND',b''))
class Comp(Comp):
    def on_wl_shm_create_pool(s,o,n,fd,size): s.log.append(('pool',size)); os.close(fd)
    def on_wl_seat_get_keyboard(s,o,k):
        fd=mem(KM); s.ev(k,'keymap',1,fd,len(KM)); os.close(fd); s.ev(k,'repeat_info',25,300)
    def on_xdg_surface_get_toplevel(s,o,t): s.xs=o; s.tl=t
    def on_xdg_toplevel_set_title(s,o,t): s.title=t
    def on_xdg_toplevel_set_app_id(s,o,t): s.app_id=t
    def on_wp_fractional_scale_manager_v1_get_fractional_scale(s,o,f,surf): s.ev(f,'preferred_scale',s.scale)
    def on_wp_viewport_set_destination(s,o,w,h): s.dest=(w,h)
    def on_wl_surface_attach(s,o,b,x,y): s.att=getattr(s,'att',{}); s.att[o]=b
    def on_wl_surface_frame(s,o,cb): s.pending.append(cb)
    def on_wl_compositor_create_surface(s,o,n): s.surface=getattr(s,'surface',None) or n
    def on_wl_surface_commit(s,o):
        if o!=s.surface: s.log.append(('icon-commit',)); return
        s.commits+=1
        if not s.configured: s.configured=True; s.configure(*s.size)
        b=getattr(s,'att',{}).pop(o,None)
        if b: s.shown=b; s.frames+=1; s.ev(b,'release')
        if not s.hold_frames: s.fire()
    def fire(s):
        for cb in s.pending: s.ev(cb,'done',s.ms()); s.o.pop(cb,None); s.ev(1,'delete_id',cb)
        s.pending=[]
    def configure(s,w,h): s.ev(s.tl,'configure',w,h,struct.pack('<I',4)); s.ev(s.xs,'configure',s.ser())
    def on_wp_cursor_shape_device_v1_set_shape(s,o,ser,sh): s.shape=sh
    def on_wl_pointer_set_cursor(s,o,*a): s.shape=('cursor',)
    def on_wl_data_device_manager_create_data_source(s,o,n): s.sources[n]=[]
    def on_wl_data_source_offer(s,o,m): s.sources.setdefault(o,[]).append(m)
    def on_wl_data_source_set_actions(s,o,a): s.log.append(('source-actions',a))
    def on_wl_data_device_set_selection(s,o,src,ser):
        old=s.sel; s.sel=src
        if old and old!=src and old in s.o: s.ev(old,'cancelled')
    def on_wl_data_device_start_drag(s,o,src,origin,icon,ser): s.dragged=src; s.log.append(('start_drag',bool(icon)))
    def on_wl_data_offer_accept(s,o,ser,m): s.accepts.append(m)
    def on_wl_data_offer_set_actions(s,o,a,p): s.log.append(('offer-actions',a,p))
    def on_wl_data_offer_finish(s,o): s.log.append(('finish',))
    def on_wl_data_offer_receive(s,o,m,fd):
        d=s.offers.get(o,{}).get(m,b''); s.log.append(('receive',m)); os.write(fd,d); os.close(fd)
    # helpers
    def offer(s,data,actions=None):
        s.sv+=1; o=s.sv; s.o[o]='wl_data_offer'; s.offers[o]=data; dd=s.one('wl_data_device'); s.ev(dd,'data_offer',o)
        for m in data: s.ev(o,'offer',m)
        if actions is not None: s.ev(o,'source_actions',actions); s.ev(o,'action',actions&1)
        return o
    def set_clip(s,data): s.ev(s.one('wl_data_device'),'selection',s.offer(data))
    def drag_in(s,data,x,y,drop=True):
        dd=s.one('wl_data_device'); o=s.offer(data,3); s.ev(dd,'enter',s.ser(),s.surface,x,y,o); s.pump(); s.ev(dd,'motion',s.ms(),x+20,y+5); s.pump()
        if drop: s.ev(dd,'drop'); s.pump()
        else: s.ev(dd,'leave'); s.pump()
    def read_source(s,src,m):
        r,w=os.pipe(); s.ev(src,'send',m,w); os.close(w); s.pump(); out=b''
        while select.select([r],[],[],1)[0]:
            d=os.read(r,65536)
            if not d: break
            out+=d
        os.close(r); return out
    def clip(s,m='text/plain;charset=utf-8'): return s.read_source(s.sel,m) if s.sel and s.sel in s.o else None
    def focus(s,on=True):
        k=s.one('wl_keyboard')
        if on: s.ev(k,'enter',s.ser(),s.surface,b''); s.mods(0)
        else: s.ev(k,'leave',s.ser(),s.surface)
        s.pump()
    def mods(s,m,locked=0): s.m=m; s.ev(s.one('wl_keyboard'),'modifiers',s.ser(),m,0,locked,0)
    def key(s,code,mods=0,hold=0,locked=0):
        k=s.one('wl_keyboard'); s.mods(mods,locked); s.ev(k,'key',s.ser(),s.ms(),code,1)
        if hold: s.pump(hold,cap=hold)
        s.ev(k,'key',s.ser(),s.ms(),code,0); s.mods(0,locked); s.pump(0.04)
    def pframe(s): s.ev(s.one('wl_pointer'),'frame')
    def enter(s,x,y): s.ev(s.one('wl_pointer'),'enter',s.ser(),s.surface,x,y); s.pframe(); s.pump(0.05)
    def leave(s): s.ev(s.one('wl_pointer'),'leave',s.ser(),s.surface); s.pframe(); s.pump(0.05)
    def move(s,x,y): s.ev(s.one('wl_pointer'),'motion',s.ms(),x,y); s.pframe(); s.pump(0.05)
    def button(s,b,down): s.ev(s.one('wl_pointer'),'button',s.ser(),s.ms(),b,int(down)); s.pframe(); s.pump(0.05)
    def click(s,b=0x110,n=1):
        for _ in range(n): s.button(b,1); s.button(b,0)
    def wheel(s,clicks):
        p=s.one('wl_pointer'); s.ev(p,'axis_source',0); s.ev(p,'axis_value120',0,clicks*120); s.ev(p,'axis',s.ms(),0,clicks*15.0); s.pframe(); s.pump(0.05)
    def touch(s,px):
        p=s.one('wl_pointer'); s.ev(p,'axis_source',1); s.ev(p,'axis',s.ms(),0,px); s.pframe(); s.pump(0.05)
class Run:
    """a terminal in a compositor of its own"""
    def __init__(s,exe,args=[],cfg='',tag='x',**kw):
        s.dir=os.path.abspath(f'run-{tag}'); os.makedirs(s.dir,exist_ok=True)
        for f in glob.glob(s.dir+'/*'): os.unlink(f)
        open(s.dir+'/config.toml','w').write(cfg)
        s.c=Comp(s.dir+'/wl',**kw)
        env=dict(os.environ,WAYLAND_DISPLAY=s.dir+'/wl',PATH=os.path.abspath('bin')+':'+os.environ['PATH'],OUT=s.dir,SHELL='/bin/sh')
        for k in('XDG_ACTIVATION_TOKEN','TERMINAL_WINDOW_ID','TERMINAL_LISTEN_ON','DISPLAY'): env.pop(k,None)
        s.err=open(s.dir+'/stderr','w'); s.exe=exe
        s.p=subprocess.Popen([exe,'-c',s.dir+'/config.toml']+args,env=env,stderr=s.err,stdout=s.err,cwd='/tmp')
        s.c.pump(0.3,until=lambda:s.c.frames>0); s.c.pump(0.3)
    def rc(s,*a):
        e=dict(os.environ,TERMINAL_LISTEN_ON=f"{os.environ['XDG_RUNTIME_DIR']}/terminal-{s.p.pid}.sock",TERMINAL_WINDOW_ID='0')
        q=subprocess.Popen([s.exe,'@']+list(a),env=e,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        s.c.pump(3,until=lambda:q.poll() is not None); return q.communicate(timeout=3)[0].decode()
    def text(s,ext='screen',*a): return s.rc('get-text','--extent='+ext,*a)
    def got(s,name='keys'):
        try: d=open(f'{s.dir}/{name}','rb').read(); open(f'{s.dir}/{name}','wb').close(); return d
        except OSError: return b''
    def alive(s): return s.p.poll() is None
    def stop(s):
        if s.alive(): s.p.terminate()
        try: s.p.wait(3)
        except Exception: s.p.kill()
        return open(s.dir+'/stderr').read()
