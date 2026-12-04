import sys
import tkinter as tk
from tkinter import ttk,filedialog,messagebox

from gui_model import Session, classify_records, mask_rows, describe_changes
ModuleNotFoundError

MONO=("Consolas",10)
BIG=("Consolas",16, "bold")
GREEN, BLUE, AMBER, RED= "#d9eedf", "#e1eaf7", "#fdebc8", "#fbe3e3"

class App:
    def __init__(self,root):
        self.root=root
        root.title("Assembler window")
        root.geometry("1320x780")
        self.s= Session()
        self.tab="original"
        self.selected=None
        self.rec_line={}
        self.autoscroll_src=tk.BooleanVar(value=True)
        self.autoscroll_rec=tk.BooleanVar(value=True)
        self.count=tk.StringVar(value="20")
        self.build()
        self.refresh()

    def build(self):
        r=self.root
        for c in range(3):
            r.columnconfigure(c,weight=1,uniform="cols")
        r.rowconfigure(1,weight=1)

        bar=ttk.Frame(r, padding=8)
        bar.grid(row=0,column=0,columnspan=3,sticky="ew")
        for text,cmd in (("Open source",self.open_file),("Rearrange",self.do_rearrange),
                         ("Back",self.back),("Step",self.step)):
            ttk.Button(bar,text=text,command=cmd).pack(side="left",padx=3)
        ttk.label(bar, text="  Lines:").pack(side="left")
        entry=ttk.Entry(bar,textvariable=self.count,width=5)
        entry.pack(side="left",padx=3)
        entry.bind("<Return>",lambda e:self.run_lines())
        for text,cmd in (("Run lines",self.run_lines),("Run to END",self.run_end),
                         ("Reset",self.reset)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left",padx=3)

        self.left=ttk.Frame(r, padding=6)
        self.mid=ttk.Frame(r, padding=6)
        self.right=ttk.Frame(r, padding=6)
        for c,f in enumerate((self.left,self.mid,self.right)):
            f.grid(row=1,column=c,sticky="nsew")
        self.build_left()
        self.build_mid()
        self.build_right()

        self.status=tk.Stringvar()
        ttk.Label(r,textvariable=self.status,padding=6).grid(row=2,column=0,columnspan=3,sticky="w")

    def build_left(self):
        f=self.left
        f.rowconfigure(1,weight=1)
        f.columnconfigure(0,weight=1)
        tabs=ttk.Frame(f)
        tabs.grid(row=0,column=0,sticky="w")
        ttk.Button(tabs,text="Original", command=lambda: self.set_tab("original")).pack(side="left, padx=2")
        ttk.Button(tabs,text="Rearranged", command=lambda: self.set_tab("rearranged")).pack(side="left, padx=2")
        self.src=tk.Text(f, font=MONO,width=40,state="disabled",wrap="none")
        self.src.grid(row=1,column=0,sticky="nsew",pady=6)
        self.src.tag_configure("cur",BACKGROUND=GREEN)
        low=ttk.Frame(f)
        low.grid(row=2,column=0,sticky="ew")
        ttk.Checkbutton(low,text="Autoscroll", variable=self.autoscroll_src).pack(side="Left")
        ttk.Button(low, text="Save Rearranged",command=self.save_rearranged).pack(side="right")
        rep=ttk.LabelFrame(f, text="Rearrangement report",padding=4)
        rep.grid(row=3,column=0,sticky="ew",pady=(8,0))
        self.report=tk.Text(rep, font=MONO,height=7,state="disabled",wrap="word")
        self.report.pack(fill="x")

    def build_mid(self):
        f=self.mid
        f.columnconfigure(0,weight=1)
        top=ttk.LabelFrame(f, text="After line",padding=6)
        top.grid(row=0,colum=0,sticky="ew")
        self.top=top
        head=ttk.Frame(top)
        head.pack(fill="x")
        self.loc=tk.Stringvar()
        self.stmt=tk.StringVar()
        self.code=tk.StringVar()
        for col,(name,var) in enumerate ((("LOCCTR",self.loc),("Statement",self.stmt),("Object code",self.code))):
            box=ttk.Frame(head)
            box.grid(row=0,column=col,sticky="w",padx=6)
            ttk.Label(box,text=name).pack(anchor="w")
            ttk.Label(box, textvariable=var, font=BIG).pack(anchor="w")
        ttk.Button(head,text="Save trace",command=self.save_trace).grid(row=0,column=3,padx=6)
        head.columnconfigure(3,weight=1)
        self.msg=tk.Label(top, anchor="w",justify="left",wraplength=380,bg=BLUE,padx=8,pady=6)
        self.msg.pack(fill="x",pady=(6,0))
        sym =ttk.LabelFrame(f, text="Symbol Table",padding=4)
        sym.grid(row=1,column=0,sticky="ew",pady=8)
        self.sym=self.table(sym,("Name","Address","Defined","Pending refs"),8)
        lit=ttk.LabelFrame(f,text="Literal Table",padding=4)
        lit.grid(row=2,column=0,sticky="ew")
        self.lit=self.table(lit,("Text","Len","Address","Placed","Refs"),4)

    def table(self,parent,cols,height):
        t=ttk.Treeview(parent,columns=cols,show="headings",height=height)
        for c in cols:
            t.headings(c,text=c)
            t.column(c,width=80,anchor="w")
        t.tag_configure("changed",background=AMBER)
        t.pack(fill="x")
        return t

    def build_right(self):
        f=self.right
        f.columnconfigure(0,weight=1)
        f.rowconfigure(0,weight=1)
        hte=ttk.LabelFrame(f,text="HTE record",padding=4)
        hte.grid(row=0,column=0,sticky="nsew")
        self.rec=tk.Text(hte,font=MONO,height=18,width=46,state="disabled",wrap="none",cursor="arrow")
        self.rec.pack(fill="both",expand=True)
        self.rec.tag_configure("correction",background=BLUE)
        self.rec.tag_configure("open",background=GREEN)
        self.rec.tag_configure("label",font=("Consolas",8,"bold"))
        self.rec.tag_configure("picked",underline=True)
        self.rec.bind("<Button-1>",self.pick_record)
        row=ttk.Frame(hte)
        row.pack(fill="x",pady=(4,0))
        ttk.Checkbutton(row,text="Autoscroll",variable=self.autoscroll_rec).pack(side="left")
        ttk.Button(row,text="Save object",command=self.save_object).pack(side="right")

        mk=ttk.LabelFrame(f,text="Mask of selected record",padding=6)
        mk.grid(row=1,column=0,sticky="ew",pady=8)
        self.mask=tk.StringVar()
        ttk.Label(mk,textvariable=self.mask,font=MONO,justofy="left").pack(anchor="w")

        er=ttk.LabelFrame(f,text="Errors",padding=4)
        er.grid(row=2,colum=0,sticky="ew")
        self.errors=tk.Text(er,font=MONO,height=6,state="disabled",wrap="word",bg=RED)
        self.errors.pack(fill="x")

    def put(self,widget,lines,tags=None):
        widget.configure(state="normal")
        widget.delete("1.0","end")
        for i,text in enumerate(lines):
            widget.insert("end",text + "\n", (tags[i],) if tags and tags[i]else())
        widget.configure(state="disabled")

    def need_ready(self):
        if not self.s.path:
            messagebox.showinfo("Assembler window","Open source file first")
            return False
        if not self.s.ready:
            self.do_rearrange()
        return self.s.ready

    def open_file(self,path=None):
        path= path or filedialog.askopenfilename(title="Open source", filetype=[("Assembly", "*.asm *.txt"), ("All", "*.*")])
        if not path:
            return
        try:
            self.s.open(path)
        except Exception as e:
            messagebox.showerror("Could not open",str(e))
            return
        self.tab,self.selected="original",None
        self.refresh()


    def do_rearrange(self):
        if not self.s.path:
            messagebox.showinfo("Assembler window","Open source file first")
            return
        self.s.rearrange()
        self.tab,self.selected="rearranged",None
        self.refresh()

    def step(self):
        if self.need_ready():
            self.s.step()
            self.refresh()

     
    def back(self):
        if self.need_ready():
            self.s.back()
            self.refresh()


    def run_lines(self):
        if not self.need_ready():
            return
        try:
            n=int(self.count.get())
        except ValueError:
            self.status.set("Enter a number of lines")
            return
        self.s.go(n)
        self.refresh()


    def run_end(self):
        if self.need_ready():
            self.s.run_end()
            self.refresh()

    def reset(self):
        if self.s.ready:
            self.s.reset()
            self.selected=None
            self.refresh()

    def set_tab(self,tab):
        self.tab=tab
        self.refresh()

    def pick_record(self,event):
        line=int(self.rec.index(f"@{event.x},{event.y}").split(".")[0])
        if line in self.rec_line:
            self.selected=self.rec_line[line]
            self.refresh()

    def save(self,title,default,write):
        if not self.s.ready:
            messagebox.showinfo("Assembler window","Press rearrange first")
            return
        path=filedialog.asksaveasfilename(title=title, initialfile=default)
        if path:
            write(path)
            self.status.set(f"Saved {path}")

    @staticmethod
    def write(path,text):
        with open(path,"w") as f:
            f.write(text)

    def save_rearranged(self):
        self.save("Save rearranged", "TESTFW_student_rearranged.txt", self.s.save_rearranged)

    def save_trace(self):
        self.save("Save trace", "TESTFW_student_trace.txt", lambda p: self.write(p, self.s.trace_text()))

    def save_object(self):
        self.save("Save object", "TESTFW_student_obj.txt", lambda p: self.write(p, self.s.object_text()))

    def refresh(self):
        s=self.s
        ln,snap,prev=s.current()
        self.draw_source()
        self.put(self.report,s.report or ["Press rearrange to see the report"])
        self.top.configure(text=f"After line {s.index}")
        self.loc.set(f"{snap['locctr']:04X}")
        self.stmt.set(ln.text.strip() if ln else "-")
        self.code.set(snap["code"] or "-")
        msg,sym_changed,lit_changed=describe_changes(prev,snap)
        self.msg.configure(text=msg if ln else "Press Step to run first line")
        self.draw_tables(snap,sym_changed,lit_changed)
        self.draw_records(snap)
        self.draw_errors(snap)
        total= s.total() if s.ready else len(s.original)
        stopped = "" if snap["ended"] else " stopped before END" if s.ready and s.index else ""
        n_err=len(snap["errors"])
        note="" if snap["ended"] else " . H length shown as 000000 until END"
        self.status.set(f"Line {s.index} of {total}{stopped} . {n_err} error{'s' if n_err !=1 else ''}{note}")

    def draw_source(self):
        s=self.s
        if self.tab=="original":
            lines= [f"{i + 1:>3}  {t}" for i, t in enumerate(s.original)] or ["Open a source file."]
        elif s.ready:
            lines= [f"{l.number:>3}  {l.text.rstrip()}" for l in s.lines]
        else:
            lines=["Press Rearrange"]
        self.put(self.src,lines)
        if self.tab=="rearranged" and s.ready and s.index:
            self.src.tag_add("cur", f"{s.index}.0", f"{s.index}.end+1c")
            if self.autoscroll_src.get():
                self.src.see(f"{s.index}.0")

    def draw_tables(self,snap,sym_changed,lit_changed):
        for t in (self.sym, self.lit):
            t.delete(*t.get_children())
        for x in snap["symbols"]:
            addr = f"{x['address']:X}" if x["defined"] else "-"
            self.sym.insert("", "end", tags=("changed",) if x["name"] in sym_changed else (),
                            values=(x["name"], addr, "yes" if x["defined"] else "no",
                                    ", ".join(f"{p:X}" for p in x["pending"]) or "-"))
        for x in snap["literals"]:
            addr = f"{x['address']:X}" if x["placed"] else "-"
            self.lit.insert("", "end", tags=("changed",) if x["text"] in lit_changed else (),
                            values=(x["text"], x["length"], addr, "yes" if x["placed"] else "no",
                                    ", ".join(f"{p:X}" for p in x["pending"]) or "-"))  

    def draw_records(self, snap):
        recs = classify_records(snap["records"])
        lines, tags, self.rec_line = [], [], {}
        t_records = []
        for kind, text in recs:
            if kind in ("correction", "open"):
                lines.append(kind.upper()); tags.append("label")
            lines.append(text); tags.append(kind if kind in ("correction", "open") else None)
            if kind != "H":
                for k in (len(lines), len(lines) - 1 if kind in ("correction", "open") else len(lines)):
                    self.rec_line[k] = text
                t_records.append(text)
        lines.append(f"E{snap['entry']:06X}" if snap["ended"] and snap["entry"] is not None else "E (written at END)")
        tags.append(None)
        self.put(self.rec, lines, tags)
        if self.selected not in t_records:
            self.selected = t_records[-1] if t_records else None
        for k, text in self.rec_line.items():
            if text == self.selected:
                self.rec.tag_add("picked", f"{k}.0", f"{k}.end")
        if self.autoscroll_rec.get():
            self.rec.see("end")
        if self.selected:
            head, digits, bits = mask_rows(self.selected)
            self.mask.set(f"{head}\n{' '.join(digits)}\n{' '.join(bits)}")
        else:
            self.mask.set("No T record yet.")

    def draw_errors(self, snap):
        self.put(self.errors, [f"Line {no} · {msg}" for no, msg in snap["errors"]] or ["No errors so far."])

def main():
    root = tk.Tk()
    app = App(root)
    if len(sys.argv) > 1:
        app.open_file(sys.argv[1])
        app.do_rearrange()
    root.mainloop()

if __name__ == "__main__":
    main()

    
        

    
