import os, sys, json, re, subprocess, queue, threading, ctypes
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

CONFIG = Path(os.getenv("LOCALAPPDATA", Path.home()))/"ClipVideo"/"config.json"
OPTIONS = {"Melhor disponível":0, **{f"Até {i}p":i for i in (2160,1440,1080,720,480,360,240,144)}}

def youtube(text):
    if len(text)>8192: return
    try:
        u=urlsplit(text.strip())
        if u.scheme not in ('https','http') or u.username is not None: return
        path=u.path.strip('/').split('/')
        if u.hostname=='youtu.be' and len(path)==1:
            key=path[0]
        elif u.hostname in ('youtube.com','www.youtube.com','m.youtube.com'):
            if path==['watch']: key=parse_qs(u.query).get('v',[''])[0]
            elif len(path)==2 and path[0] in ('shorts','live','embed'): key=path[1]
            else: return
        else: return
        if re.fullmatch('[a-zA-Z0-9_-]{11}',key):
            return 'https://www.youtube.com/watch?v='+key
    except ValueError: return

def selector(n):
    limit=f'[height<={n}]' if n else ''
    if n:
        return f'bv*{limit}+ba/b{limit}/bv*[width<={n}]+ba/b[width<={n}]'
    return 'bv*+ba/b'

def command(url,folder,n,ffmpeg):
    exe=Path(sys.executable).with_name('python.exe') if os.name=='nt' else sys.executable
    return [str(exe),'-m','yt_dlp','--ignore-config','--no-playlist','--no-overwrites',
            '--newline','--encoding','utf-8','--no-color','--progress','--no-simulate',
            '--progress-template','download:P|%(progress._percent_str)s|%(progress._speed_str)s',
            '--print','before_dl:T|%(title)s','--print','after_move:F|%(filepath)s',
            '--ffmpeg-location',str(ffmpeg),'-f',selector(n),'-S','res,ext:mp4:m4a',
            '--windows-filenames','-P',str(folder),'-o','%(title).110s [%(id)s] - %(resolution)s.%(ext)s','--',url]

from collections import deque
from types import SimpleNamespace

BG='#081323'
PANEL='#10233b'
SOFT='#213c5b'
BLUE='#1064d9'
WHITE='#eef6ff'
MUTED='#b0c5df'
MINT='#54e2c0'
RED='#ff9b90'

def links(text):
    if len(text)>131072: return []
    found=[]
    for part in text.split():
        addr=youtube(part.strip('<>()[],;"\''))
        if addr and addr not in found: found.append(addr)
    return found

def label(parent,text='',color=WHITE,size=10,bold=False,**kw):
    return tk.Label(parent,text=text,bg=parent['bg'],fg=color,anchor='w',
                    font=('Segoe UI',size,'bold' if bold else 'normal'),**kw)

def button(parent,text,fn,bg=SOFT,**kw):
    return tk.Button(parent,text=text,command=fn,bg=bg,fg=WHITE,relief='flat',
        activebackground='#285994',activeforeground=WHITE,font=('Segoe UI',10,'bold'),
        cursor='hand2',bd=0,padx=12,pady=7,**kw)

class App:
    def __init__(self,r):
        self.r=r
        self.rows={}
        self.waiting=deque()
        self.active=None
        self.events=queue.Queue()
        self.sequence=None
        self.lower_timer=None
        self.dialog=False
        self.counter=0
        try:
            cfg=json.loads(CONFIG.read_text('utf8'))
            if not isinstance(cfg,dict): cfg={}
        except (ValueError,OSError): cfg={}
        self.folder=tk.StringVar(value=cfg.get('folder',str(Path.home()/'Downloads')))
        quality=cfg.get('quality','Até 1080p')
        self.quality=tk.StringVar(value=quality if quality in OPTIONS else 'Até 1080p')
        self.auto=tk.BooleanVar(value=cfg.get('auto',True))
        self.raise_on=tk.BooleanVar(value=cfg.get('raise',True))
        r.title('ClipVideo 2  •  Downloads')
        r.configure(bg=BG)
        r.minsize(710,430)
        r.geometry('880x600')
        style=ttk.Style()
        style.theme_use('clam')
        style.configure('TProgressbar',background=MINT,troughcolor=SOFT,borderwidth=0,thickness=4)
        style.configure('Vertical.TScrollbar',background=SOFT,troughcolor=BG,arrowcolor=WHITE,borderwidth=0)
        style.configure('TCombobox',padding=5)
        outer=tk.Frame(r,bg=BG)
        outer.pack(fill='both',expand=True,padx=20,pady=15)
        head=tk.Frame(outer,bg=BG)
        head.pack(fill='x',pady=(0,12))
        label(head,'ClipVideo',WHITE,19,True).pack(side='left')
        for title,var in [('Sobrepor ao detectar',self.raise_on),('Detectar links copiados',self.auto)]:
            tk.Checkbutton(head,text=title,variable=var,command=self.settings,bg=BG,
                fg=MUTED,activebackground=BG,activeforeground=WHITE,selectcolor=SOFT,
                font=('Segoe UI',10)).pack(side='right',padx=4)
        p=tk.Frame(outer,bg=PANEL,padx=14,pady=13)
        p.pack(fill='x')
        p.columnconfigure(0,weight=1)
        self.entry=tk.Entry(p,font=('Segoe UI',11),bg=BG,fg=WHITE,insertbackground=WHITE,relief='flat',width=22)
        self.entry.grid(row=0,column=0,sticky='nsew',ipady=6)
        self.entry.bind('<Return>',lambda e:self.manual())
        button(p,'Adicionar link',self.manual,BLUE).grid(row=0,column=1,sticky='ew',padx=(8,0))
        button(p,'Colar links',lambda:self.clip(True)).grid(row=0,column=2,sticky='ew',padx=(8,0))
        loc=tk.Entry(p,textvariable=self.folder,state='readonly',readonlybackground=PANEL,fg=MUTED,
                     font=('Segoe UI',10),relief='flat',width=15)
        loc.grid(row=1,column=0,sticky='ew',pady=(10,0))
        button(p,'Escolher pasta',self.choose).grid(row=1,column=1,sticky='ew',padx=(8,0),pady=(10,0))
        box=ttk.Combobox(p,textvariable=self.quality,values=list(OPTIONS),state='readonly',width=17,font=('Segoe UI',10))
        box.grid(row=1,column=2,sticky='ew',padx=(8,0),pady=(10,0))
        box.bind('<<ComboboxSelected>>',self.settings)
        tools=tk.Frame(outer,bg=BG)
        tools.pack(fill='x',pady=12)
        self.count=label(tools,'Vídeos  0',WHITE,11,True)
        self.count.pack(side='left')
        button(tools,'Baixar todos',self.all,BLUE).pack(side='right')
        button(tools,'Limpar concluídos',self.clear).pack(side='right',padx=8)
        self.note=label(outer,'Copie um link do YouTube ou cole vários de uma vez.',MUTED,width=1)
        self.note.pack(side='bottom',fill='x',pady=(10,0))
        area=tk.Frame(outer,bg=BG)
        area.pack(fill='both',expand=True)
        self.canvas=c=tk.Canvas(area,bg=BG,highlightthickness=0,width=1,height=1)
        scroll=ttk.Scrollbar(area,orient='vertical',command=c.yview)
        scroll.pack(side='right',fill='y')
        c.pack(side='left',fill='both',expand=True)
        c.configure(yscrollcommand=scroll.set)
        self.list=tk.Frame(c,bg=BG)
        win=c.create_window(0,0,window=self.list,anchor='nw')
        self.list.bind('<Configure>',lambda e:c.configure(scrollregion=c.bbox('all')))
        c.bind('<Configure>',lambda e:c.itemconfigure(win,width=e.width))
        r.bind_all('<MouseWheel>',lambda e:c.yview_scroll(-int(e.delta/120),'units'))
        self.empty=label(self.list,'Os links detectados aparecerão aqui.',MUTED,12)
        self.empty.pack(pady=50)
        r.protocol('WM_DELETE_WINDOW',self.close)
        self.poll()

    def settings(self,*args):
        self.sequence=None
        if not self.raise_on.get(): self.r.attributes('-topmost',False)
        try:
            CONFIG.parent.mkdir(exist_ok=True,parents=True)
            CONFIG.write_text(json.dumps({'folder':self.folder.get(),'quality':self.quality.get(),
                'auto':self.auto.get(),'raise':self.raise_on.get()}),'utf8')
        except OSError: self.note.config(text='Não foi possível salvar as preferências.')

    def choose(self):
        self.dialog=True
        try: path=filedialog.askdirectory(initialdir=self.folder.get(),title='Salvar vídeos em')
        finally: self.dialog=False
        if path:
            self.folder.set(path)
            self.settings()

    def front(self):
        if self.lower_timer: self.r.after_cancel(self.lower_timer)
        if self.r.state() in ('iconic','withdrawn'): self.r.deiconify()
        self.r.attributes('-topmost',True)
        self.r.lift()
        self.lower_timer=self.r.after(4000,self.release)

    def release(self):
        self.r.attributes('-topmost',False)
        self.lower_timer=None

    def manual(self):
        if self.add(self.entry.get(),True): self.entry.delete(0,'end')

    def clip(self,manual=False):
        seq=ctypes.windll.user32.GetClipboardSequenceNumber() if os.name=='nt' else None
        if not manual and seq is not None and seq==self.sequence: return
        try: text=self.r.clipboard_get()
        except (tk.TclError,UnicodeError):
            if manual: self.note.config(text='Copie um endereço de vídeo do YouTube.')
            return
        self.sequence=seq
        self.add(text,manual)

    def add(self,text,manual):
        urls=links(text)
        if not urls:
            if manual: self.note.config(text='Use um link completo do YouTube, incluindo https://')
            return False
        fresh=[url for url in urls if url not in self.rows]
        for url in fresh: self.newrow(url)
        if fresh:
            self.refresh()
            self.note.config(text=f'Novos links: {len(fresh)}. Clique em Baixar na ordem que preferir.')
            self.r.after_idle(lambda:self.canvas.yview_moveto(1))
            if not manual and self.raise_on.get(): self.front()
        elif manual: self.note.config(text='Este vídeo já está na lista.')
        return True

    def newrow(self,url):
        self.empty.pack_forget()
        self.counter+=1
        f=tk.Frame(self.list,bg=PANEL,padx=12,pady=10)
        f.pack(fill='x',pady=(0,5))
        f.columnconfigure(1,weight=1)
        j=SimpleNamespace(url=url,frame=f,state='new',error='',result='',cancelled=False,proc=None)
        self.rows[url]=j
        label(f,f'{self.counter:02}',MUTED,11,True).grid(row=0,column=0,rowspan=2,padx=(0,12))
        j.title=label(f,'youtu.be/'+url[-11:],WHITE,11,True,width=1)
        j.title.grid(row=0,column=1,sticky='ew')
        j.status=label(f,'Pronto para baixar',MUTED,10,width=1)
        j.status.grid(row=1,column=1,sticky='ew')
        j.bar=ttk.Progressbar(f,maximum=100,length=1)
        j.action=button(f,'Baixar',lambda:self.act(j),BLUE,width=12)
        j.action.grid(row=0,column=2,rowspan=2,padx=7)
        j.remove=button(f,'×',lambda:self.remove(j),width=2)
        j.remove.grid(row=0,column=3,rowspan=2)

    def refresh(self):
        done=sum(j.state=='done' for j in self.rows.values())
        self.count.config(text=f'Vídeos  {len(self.rows)}    •    Na fila  {len(self.waiting)}    •    Salvos  {done}')
        for pos,j in enumerate(self.waiting,1):
            j.status.config(text=f'Fila • {pos}º a baixar   /   {j.quality}',fg=MUTED)
        if not self.rows: self.empty.pack(pady=50)

    def remove(self,j):
        if j is self.active: return
        if j.state=='waiting': self.waiting.remove(j)
        self.rows.pop(j.url)
        j.frame.destroy()
        self.refresh()

    def clear(self):
        for j in list(self.rows.values()):
            if j.state=='done': self.remove(j)

    def all(self):
        for j in self.rows.values():
            if j.state in ('new','cancelled'): self.enqueue(j)
        self.advance()

    def act(self,j):
        if j.state=='waiting':
            self.waiting.remove(j)
            self.reset(j)
            self.refresh()
        elif j.state=='running': self.cancel(j)
        elif j.state=='done':
            try: os.startfile(str(Path(j.result).parent))
            except OSError as e: self.note.config(text=str(e))
        else:
            self.enqueue(j)
            self.advance()

    def enqueue(self,j):
        j.folder=Path(self.folder.get())
        j.quality=self.quality.get()
        j.state='waiting'
        j.cancelled=False
        j.error=j.result=''
        j.action.config(text='Sair da fila',bg=SOFT)
        self.waiting.append(j)

    def advance(self):
        while not self.active and self.waiting:
            j=self.waiting.popleft()
            try:
                import imageio_ffmpeg
                j.folder.mkdir(parents=True,exist_ok=True)
                env=os.environ.copy()
                env['PATH']=str(Path(sys.executable).parent)+os.pathsep+env.get('PATH','')
                j.proc=subprocess.Popen(command(j.url,j.folder,OPTIONS[j.quality],imageio_ffmpeg.get_ffmpeg_exe()),
                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,encoding='utf8',errors='replace',
                    env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            except Exception as e:
                j.error=str(e)
                self.reset(j)
                continue
            self.active=j
            j.state='running'
            j.action.config(text='Cancelar',bg='#843949')
            j.remove.config(state='disabled')
            j.status.config(text='Consultando formatos…   /   '+j.quality,fg=MINT)
            j.bar['value']=0
            j.bar.grid(row=2,column=1,sticky='ew',pady=(6,0))
            threading.Thread(target=self.read,args=(j.proc,),daemon=True).start()
        self.refresh()

    def read(self,p):
        with p.stdout:
            for line in p.stdout: self.events.put(line.strip())
        self.events.put(p.wait())

    def reset(self,j):
        j.state='error' if j.error else 'cancelled'
        j.action.config(text='Tentar de novo' if j.error else 'Baixar',bg=BLUE)
        j.status.config(text=j.error[:160] if j.error else 'Fora da fila',fg=RED if j.error else MUTED)
        if j.error: self.note.config(text=j.error[:180])

    def update(self,line):
        j=self.active
        if isinstance(line,int):
            self.active=None
            j.bar.grid_remove()
            j.remove.config(state='normal')
            if j.cancelled:
                j.error=''
                self.reset(j)
            elif line==0 and j.result:
                j.state='done'
                j.status.config(text='Salvo   /   '+Path(j.result).name,fg=MINT)
                j.action.config(text='Abrir pasta',bg=SOFT)
            else:
                j.error=j.error or 'Falha no download. Verifique a conexão ou a qualidade.'
                self.reset(j)
            self.advance()
        elif line.startswith('P|'):
            _,pct,speed=line.split('|',2)
            try: j.bar['value']=float(pct.strip().rstrip('%'))
            except ValueError: pass
            j.status.config(text=f'Baixando  {pct.strip()}    /    {speed.strip()}    /    {j.quality}')
        elif line.startswith('T|'): j.title.config(text=line[2:145]+'   •   '+j.url[-11:])
        elif line.startswith('F|'): j.result=line[2:]
        elif '[Merger]' in line: j.status.config(text='Unindo vídeo e áudio…')
        elif 'ERROR' in line: j.error=line[:500]

    def poll(self):
        try:
            if self.auto.get() and not self.dialog: self.clip()
            for _ in range(500):
                try: line=self.events.get_nowait()
                except queue.Empty: break
                self.update(line)
        finally: self.r.after(160 if self.active else 280,self.poll)

    def cancel(self,j):
        if j.proc.poll() is None:
            j.cancelled=True
            if os.name=='nt':
                subprocess.run(['taskkill','/PID',str(j.proc.pid),'/T','/F'],creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True)
            if j.proc.poll() is None: j.proc.kill()

    def close(self):
        if self.active or self.waiting:
            self.dialog=True
            try: ok=messagebox.askyesno('ClipVideo','Cancelar os downloads e fechar a lista?')
            finally: self.dialog=False
            if not ok: return
            if self.active: self.cancel(self.active)
        self.r.destroy()

if __name__=='__main__':
    if os.name=='nt': ctypes.windll.user32.SetProcessDPIAware()
    root=tk.Tk()
    App(root)
    root.mainloop()
