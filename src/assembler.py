import re
from src.shared import Ref, Item, TRecord, Symbol, Literal, error, reset_errors, reloc_mask,errors
from src.output import Output

class Assembler:
    def __init__(self, out=None):
        reset_errors()
        self.locctr=0
        self.start=0
        self.name=""
        self.symtab={}
        self.litab={}
        self.first_exec= None
        self.entry=None
        self.length=0
        self.ended= False
        self.out= out or Output()

    def assemble(self, lines, on_line=None):
        for ln in lines:
            self.process(ln)
            if on_line:
                on_line(ln, self.snapshot())
            if self.ended:
                break
        if not self.ended:
            error(lines[-1].number if lines else 0, "missing END")

    def process(self, ln):
        op=ln.op
        if op== "START":
            self.start=self.locctr=int(ln.operand or "0",16)
            self.name=ln.label or ""
            return
        if ln.label:
            self.define_symbol(ln)
        if op =="END":
            self.finish(ln)
        elif op== "LTORG":
            self.place_pool()
        elif op in ("RESW", "RESB"):
            self.do_res(ln)
        elif op in ("WORD", "BYTE"):
            self.do_data(ln)
        else:
            if self.first_exec is None:
                self.first_exec=self.locctr
            self.do_instruction(ln)

    def do_res(self,ln):
        try:
            n=int(ln.operand)
        except(TypeError, ValueError):
            error(ln.number, f"bad operand {ln.operand}")
            return
        self.out.flush()
        self.locctr+= n*(3 if ln.op== "RESW" else 1)


    def snapshot(self):
        return {
            "locctr": self.locctr,
            "name": self.name,
            "start": self.start,
            "entry": self.entry,
            "length": self.length,
            "ended": self.ended,
            "symbols":[
                {"name": s.name, "address": s.address, "defined": s.defined, 
                 "pending":[r.address for r in s.refs]} 
                 for s in self.symtab.values()],
            "literals":[
                {"text":l.text, "length":l.length, "address":l.address,
                 "placed":l.placed, "pending":[r.address for r in l.refs]} 
                 for l in self.litab.values()],
            "errors": list(errors),
            "records": self.out.record_lines(self.name, self.start, self.length),
        }


    def define_symbol(self,ln):
        sym=self.symtab.get(ln.label)
        if sym and sym.defined:
            error(ln.number, f"duplicate label {ln.label}")
            return
        if not sym:
            sym=self.symtab[ln.label]=Symbol(ln.label)
        sym.address, sym.defined= self.locctr, True
        if sym.refs:
            self.out.flush()
            self.apply_refs(sym.refs, sym.address)
            sym.refs=[]

    def resolve(self, name, ref, length=None):
        if name.startswith("="):
            holder= self.litab.get(name)
            if holder is None:
                holder= self.litab[name]=Literal(name, length)
            known,address=holder.placed,holder.address
        else:
            holder=self.symtab.get(name)
            if holder is None:
                holder=self.symtab[name]=Symbol(name)
            known,address=holder.defined,holder.address
            if known:
                return address
            holder.refs.append(ref)
            return None

    def apply_refs(self, refs, target):
        for r in refs:
            if r.is_word:
                value=target
            elif r.fmt ==3 :
                value=target-(r.address+3)
                if not -2048 <=value<= 2047:
                    error(r.line_no, f"displacement {value} out of range")
                    continue
                value &= 0xFFF
            elif r.fmt ==6 and target > 0xFFFF:
                error(r.line_no, "format 6 address above FFFF")
                continue
            else:
                value=target
            self.out.correction(correction_item(r,value))

    def place_pool(self):
        pending=[l for l in self.litab.values() if not l.placed]
        if not pending:
            return
        for lit in pending:
            lit.address,lit.placed= self.locctr, True
            self.out.add_item(Item(self.locctr, literal_bytes(lit.text), lit.length ))
            self.locctr += lit.length
        self.out.flush()
        for lit in pending:
            self.apply_refs(lit.refs, lit.address)
            lit.refs=[]

    def finish(self, ln):
        self.place_pool()
        self.out.flush()
        entry=self.first_exec
        if ln.operand:
            sym=self.symtab.get(ln.operand)
            if sym and sym.defined:
                entry=sym.address
            elif sym is None:
                error(ln.number, f"undefined symbol {ln.operand}")
        for s in self.symtab.values():
            if not s.defined:
                error(ln.number, f"undefined symbol {s.name}")
        self.entry = self.start if entry is None else entry
        self.length= self.locctr-self.start
        self.ended= True

def instruction_size(ln):
    return {"":3, "+":4, "&":6}[ln.prefix]

def literal_bytes(text):
    kind,body=text[1].upper(), text[3:-1]
    return body.upper() if kind == "X" else "".join(f"{ord(c):02X}" for c in body)

def correction_item(ref, value):
    size=3 if (ref.is_word or ref.fmt in (3,6)) else 4
    if ref.is_word:
        hexs=f"{value:06X}"
    else:
        hexs= f"{ref.opcode:02X}" + f"{value:0{2*size-2}X}"
    final=ref.is_word or ref.fmt in (4,6)
    return Item(ref.address, hexs, size, final, 
                reloc_mask(ref.fmt, ref.is_word) if final else "000",ref.fmt)

def _do_instruction(self,ln):
    at,fmt=self.locctr,{"":3, "+":4, "&":6}[ln.prefix]
    size=instruction_size(ln)
    self.locctr+=size
    opd=(ln.operand or "").lstrip("#@").split(",")[0]
    pending=None
    if opd.startswith("=") or re.fullmatch(r"[A-Za-z_]\w*", opd):
        length= len(literal_bytes(opd)) // 2 if opd.startswith("=") else None
        if self.resolve(opd, Ref(at, fmt, 0,1,1,0,False,ln.number),length) is None:
            pending=opd
    self.out.add_item(Item(at,"00"*size, size, fmt=fmt, pending=pending))

def _do_data(self,ln):
    at=self.locctr
    if ln.op=="BYTE":
        h = literal_bytes("=" + ln.operand)
        self.locctr+= len(h)//2
        self.out.add_item(Item(at, h, len(h)//2))
        return
    self.locctr+=3
    if re.fullmatch(r"[A-Za-z_]\w*", ln.operand):
        addr=self.resolve(ln.operand, Ref(at, 0,is_word=True,line_no=ln.number))
        if addr is None:
            self.out.add_item(Item(at,f"{addr:06X}", 3, True, reloc_mask(0, True)))
            return
        self.out.add_item(Item(at,"000000", 3, pending=ln.operand))
    else:
        self.out.add_item(Item(at,f"{int(ln.operand) & 0xFFFFFF:06X}", 3))

Assembler.do_instruction=_do_instruction
Assembler.do_data=_do_data

if __name__=="__main__":
    from src.shared import Line
    def L(n, label, op, operand=None, prefix=""):
        return Line(n, label, op, operand, prefix)

    prog = [
        L(1, "COPY", "START", "1000"),
        L(2, "FIRST", "LDA", "ALPHA"),
        L(3, None, "JSUB", "SUBR"),
        L(4, None, "LDA", "=C'EOF'"),
        L(5, None, "LDA", "BETA", "&"),
        L(6, None, "LTORG"),
        L(7, "ALPHA", "WORD", "5"),
        L(8, "BETA", "RESW", "1"),
        L(9, "SUBR", "RSUB"),
        L(10, None, "LDA", "=X'05'", "+"),
        L(11, None, "WORD", "SUBR"),
        L(12, None, "END", "FIRST"),
    ]
    a=Assembler()
    a.assemble
    print(a.out.object_program(a.name, a.start, a.length, a.entry))