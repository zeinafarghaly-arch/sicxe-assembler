import re
from src.shared import Ref, Item, TRecord, Symbol, Literal, error, reset_errors, reloc_mask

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
        self.out= out or StubOutput()

    def assemble(self, lines):
        for ln in lines:
            self.process(ln)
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