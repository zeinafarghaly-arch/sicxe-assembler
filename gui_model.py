from src.reader import read_source
from src.rearrange import rearrange, write_rearranged
from src.assembler import Assembler

EMPTY= {"locctr":0,"symbols": [], "literals": [], "errors": [], "records": [],
         "code": "", "ended": False, "entry": None, "length": 0}

class Session:
    def __init__(self):
        self.path=None
        self.original=[]
        self.parsed=[]
        self.lines=[]
        self.report=[]
        self.history=[]
        self.asm=None
        self.index=0
        self.ready=False

    def open(self,path):
        with open(path) as f:
            original = [l.rstrip("\n") for l in f]
        parsed=read_source(path)
        self.path, self.original, self.parsed=path,original,parsed
        self.lines,self.report,self.history=[],[],[]
        self.asm, self.index, self.ready= None, 0, False

    def rearrange(self):
        self.lines,self.report=rearrange(self.parsed)
        self.asm=Assembler()
        self.history=[]
        self.asm.assemble(self.lines, on_line=lambda ln,snap: self.history.append((ln,snap)))
        self.index,self.ready=0,True

    def total(self):
        return len(self.history)

    def go(self,n):
        self.index=max(0,min(n,self.total()))

    def step(self):
        self.go(self.index+1)

    def back(self):
        self.go(self.index-1)

    def run_end(self):
        self.go(self.total())

    def reset(self):
        self.go(0)

    def current(self):
        if self.index==0:
            return None, EMPTY, EMPTY
        ln,snap=self.history[self.index-1]
        prev=self.history[self.index-2][1] if self.index > 1 else EMPTY
        return ln,snap,prev

    def save_rearranged(self,path):
        write_rearranged(self.lines,path)

    def object_text(self):
        a=self.asm
        return a.out.object_program(a.name, a.start, a.length, a.entry)+ "/n"

    def trace_text(self):
        out = ["REARRANGEMENT REPORT"] + self.report + [""]
        for ln, snap in self.history:
            out.append(f"Line {ln.number}  LOCCTR {snap['locctr_before']:04X}  {ln.text.strip()}")
            out.append(f"Object code: {snap['code'] or '-'}")
            out.append("SYMTAB:")
            for s in snap["symbols"]:
                addr = f"{s['address']:04X}" if s["defined"] else "----"
                pend = ", ".join(f"{p:04X}" for p in s["pending"]) or "-"
                out.append(f"  {s['name']}  {addr}  {'defined' if s['defined'] else 'undefined'}  pending: {pend}")
            out.append("LITTAB:")
            for l in snap["literals"]:
                addr = f"{l['address']:04X}" if l["placed"] else "----"
                pend = ", ".join(f"{p:04X}" for p in l["pending"]) or "-"
                out.append(f"  {l['text']}  len {l['length']}  {addr}  {'placed' if l['placed'] else 'not placed'}  pending: {pend}")
            out.append("Records:")
            out += snap["records"]
            if snap["ended"]:
                out.append(f"E{snap['entry']:06X}")
            for no, msg in snap["errors"]:
                out.append(f"ERROR (line {no}): {msg}")
            out.append("")
        return "\n".join(out)

def classify_records(record_lines):
    out, max_end = [], 0
    for text in record_lines:
        if text.startswith("H"):
            out.append(("H", text))
        elif text.startswith("T"):
            clean = text.split()[0]
            start, length = int(clean[1:7], 16), int(clean[7:9], 16)
            if text.rstrip().endswith("(open)"):
                kind = "open"
            elif start < max_end:
                kind = "correction"
            else:
                kind = "T"
            out.append((kind, clean))
            max_end = max(max_end, start + length)
    return out


def mask_rows(t_record):
    t = t_record.split()[0]
    mask, code = t[9:12], t[12:]
    bits = format(int(mask, 16), "012b")
    digits = code[-12:].rjust(12)
    header = f"{t[:7]} mask {mask}"
    return header, list(digits), list(bits)

def _plural(n, one, many):
    return one if n == 1 else many

def describe_changes(prev, snap):
    old_s = {s["name"]: s for s in prev["symbols"]}
    old_l = {l["text"]: l for l in prev["literals"]}
    notes, sym_changed, lit_changed = [], set(), set()
    for s in snap["symbols"]:
        o = old_s.get(s["name"])
        if o != s:
            sym_changed.add(s["name"])
        if s["defined"] and not (o and o["defined"]):
            n = len(o["pending"]) if o else 0
            if n:
                notes.append(f"{s['name']} defined at {s['address']:X}: its {n} waiting "
                             f"{_plural(n, 'reference was', 'references were')} corrected.")
            else:
                notes.append(f"{s['name']} defined at {s['address']:X}.")
        elif len(s["pending"]) > len(o["pending"] if o else []):
            notes.append(f"{s['name']} is not defined yet: dummy zeros written, reference waiting.")
    placed = []
    for l in snap["literals"]:
        o = old_l.get(l["text"])
        if o != l:
            lit_changed.add(l["text"])
        if l["placed"] and not (o and o["placed"]):
            placed.append(f"{l['text']} at {l['address']:X}")
        elif not l["placed"] and len(l["pending"]) > len(o["pending"] if o else []):
            notes.append(f"{l['text']} is a literal: dummy zeros written until its pool is placed.")
    if placed:
        notes.append("Literal pool placed: " + ", ".join(placed) + ".")
    if snap["ended"] and not prev["ended"] and snap["entry"] is not None:
        notes.append(f"END reached. Entry point {snap['entry']:06X}.")
    return " ".join(notes) or "No table changes on this line.", sym_changed, lit_changed

    