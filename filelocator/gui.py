"""Tk desktop GUI; background worker only sends messages to the UI thread."""
from pathlib import Path
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .engine import search, export, Report


def open_file(path):
    p = Path(path).resolve()
    if not p.is_file(): raise OSError('File no longer exists')
    if sys.platform == 'win32': os.startfile(str(p))
    else: subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open',str(p)])


class App:
    def __init__(self, root):
        self.root=root; root.title('FileLocator — Search inside your files'); root.geometry('1100x700'); root.minsize(760,520)
        self.path=tk.StringVar(); self.query=tk.StringVar(); self.mode=tk.StringVar(value='flexible'); self.status=tk.StringVar(value='Choose a folder or file to begin.'); self.q=queue.Queue(); self.cancel=threading.Event(); self.report=Report(); self.worker=None
        style=ttk.Style(root); style.configure('Treeview',rowheight=26); style.configure('Title.TLabel',font=('TkDefaultFont',22,'bold'))
        main=ttk.Frame(root,padding=20); main.pack(fill='both',expand=True); main.columnconfigure(0,weight=1); main.rowconfigure(4,weight=1)
        ttk.Label(main,text='FileLocator',style='Title.TLabel').grid(row=0,column=0,sticky='w')
        ttk.Label(main,text='Search locally. Find the exact location in your documents.').grid(row=1,column=0,sticky='w',pady=(0,16))
        controls=ttk.Frame(main); controls.grid(row=2,column=0,sticky='ew'); controls.columnconfigure(1,weight=1)
        ttk.Label(controls,text='Location').grid(row=0,column=0,sticky='w',padx=(0,12)); ttk.Entry(controls,textvariable=self.path).grid(row=0,column=1,sticky='ew',padx=4)
        ttk.Button(controls,text='Folder…',command=lambda:self.choose(True)).grid(row=0,column=2,padx=4); ttk.Button(controls,text='File…',command=lambda:self.choose(False)).grid(row=0,column=3)
        ttk.Label(controls,text='Search for').grid(row=1,column=0,sticky='w',pady=8); entry=ttk.Entry(controls,textvariable=self.query); entry.grid(row=1,column=1,sticky='ew',padx=4); entry.bind('<Return>',lambda _:self.start())
        ttk.Combobox(controls,textvariable=self.mode,values=['flexible','normalized','exact','fuzzy'],state='readonly',width=13).grid(row=1,column=2,padx=4)
        self.go=ttk.Button(controls,text='Search',command=self.start); self.go.grid(row=1,column=3,sticky='ew')
        toolbar=ttk.Frame(main); toolbar.grid(row=3,column=0,sticky='ew',pady=8)
        self.stop=ttk.Button(toolbar,text='Cancel',command=self.cancel.set,state='disabled'); self.stop.pack(side='left'); self.save=ttk.Button(toolbar,text='Export…',command=self.save_report,state='disabled'); self.save.pack(side='left',padx=5)
        ttk.Button(toolbar,text='Open file',command=self.open_selected).pack(side='left'); ttk.Button(toolbar,text='Warnings',command=self.warnings).pack(side='left',padx=5)
        self.bar=ttk.Progressbar(toolbar,mode='determinate'); self.bar.pack(side='right',fill='x',expand=True,padx=(16,0))
        pane=ttk.Panedwindow(main,orient='vertical'); pane.grid(row=4,column=0,sticky='nsew')
        table=ttk.Frame(pane); pane.add(table,weight=3); table.rowconfigure(0,weight=1); table.columnconfigure(0,weight=1)
        self.tree=ttk.Treeview(table,columns=('file','location','match','score'),show='headings',selectmode='browse'); self.tree.grid(row=0,column=0,sticky='nsew')
        for key,label,width in [('file','File',250),('location','Location',200),('match','Matched text',280),('score','Similarity',90)]: self.tree.heading(key,text=label); self.tree.column(key,width=width,stretch=key!='score')
        scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview); scroll.grid(row=0,column=1,sticky='ns'); self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind('<<TreeviewSelect>>',self.details); self.tree.bind('<Double-1>',lambda _:self.open_selected())
        detail=ttk.Frame(pane); pane.add(detail,weight=1); ttk.Label(detail,text='Source location and context').pack(anchor='w'); self.preview=tk.Text(detail,height=7,wrap='word',state='disabled'); self.preview.pack(fill='both',expand=True)
        ttk.Label(main,textvariable=self.status,wraplength=900).grid(row=5,column=0,sticky='w',pady=(12,0)); root.after(100,self.poll)
        root.protocol('WM_DELETE_WINDOW',self.close)
    def choose(self,folder):
        p=filedialog.askdirectory() if folder else filedialog.askopenfilename()
        if p: self.path.set(p)
    def start(self):
        if self.worker and self.worker.is_alive(): return
        path=self.path.get().strip(); query=self.query.get(); mode=self.mode.get()
        if not path or not query.strip(): messagebox.showerror('Missing input','Choose a file or folder and enter a search phrase.'); return
        self.cancel.clear(); self.report=Report(); self.tree.delete(*self.tree.get_children()); self.show_text(''); self.go.config(state='disabled'); self.stop.config(state='normal'); self.save.config(state='disabled'); self.bar['value']=0; self.status.set('Discovering files…')
        def run():
            try: self.q.put(('done',search(path,query,mode,cancelled=self.cancel.is_set,progress=lambda i,n,p:self.q.put(('progress',(i,n,p))))))
            except Exception as exc: self.q.put(('error',str(exc)))
        self.worker=threading.Thread(target=run,daemon=True); self.worker.start()
    def poll(self):
        try:
            for _ in range(200):
                kind,data=self.q.get_nowait()
                if kind=='progress':
                    i,n,p=data; self.bar['maximum']=max(n,1); self.bar['value']=i-1; self.status.set(f'Attempting {i}/{n}: {Path(p).name}')
                else:
                    self.go.config(state='normal'); self.stop.config(state='disabled')
                    if kind=='error': self.status.set('Search failed.'); messagebox.showerror('Search error',data)
                    else:
                        self.report=data
                        for i,h in enumerate(data.hits): self.tree.insert('', 'end',iid=str(i),values=(Path(h.path).name,h.location,h.matched,f'{h.score:.0%}'))
                        self.save.config(state='normal'); self.status.set(f'{len(data.hits)} matches · {data.files_attempted}/{data.files_found} files attempted · {len(data.issues)} warnings' + (' · Cancelled / partial' if data.cancelled else '') + (' · Result limit reached / partial' if data.truncated else ''))
                        if not data.cancelled and not data.truncated: self.bar['value']=data.files_attempted
        except queue.Empty: pass
        self.root.after(100,self.poll)
    def selected(self):
        s=self.tree.selection(); return self.report.hits[int(s[0])] if s else None
    def show_text(self,text):
        self.preview.config(state='normal'); self.preview.delete('1.0','end'); self.preview.insert('1.0',text); self.preview.config(state='disabled')
    def details(self,_=None):
        h=self.selected()
        if h: self.show_text(f'{h.path}\n{h.location}\n\nMatch: {h.matched}\n\n{h.context}')
    def open_selected(self):
        h=self.selected()
        if not h: return
        try:
            # Never launch executable/script files through file associations.
            if Path(h.path).suffix.lower() not in {'.pdf','.docx','.xlsx','.txt','.md','.csv','.log'}: raise ValueError('For safety, open this source type manually in a text editor.')
            open_file(h.path)
        except (OSError,ValueError) as exc: messagebox.showerror('Open file',str(exc))
    def warnings(self):
        top=tk.Toplevel(self.root); top.title('Search warnings'); top.geometry('750x420'); text=tk.Text(top,wrap='word'); text.pack(fill='both',expand=True); text.insert('1.0','\n\n'.join(f'{i.path}\n{i.message}' for i in self.report.issues) or 'No warnings recorded.'); text.config(state='disabled')
    def save_report(self):
        p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON (complete report)','*.json'),('CSV (matches only)','*.csv')],confirmoverwrite=False)
        if p:
            try: export(self.report,p); messagebox.showinfo('Export','Report saved.')
            except (ValueError,OSError) as exc: messagebox.showerror('Export',str(exc))
    def close(self): self.cancel.set(); self.root.destroy()


def main():
    root=tk.Tk(); App(root); root.mainloop()
