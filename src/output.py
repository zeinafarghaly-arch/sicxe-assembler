from src.shared import Item, TRecord, errors
MAX_T_BYTES=30

class RecordBuilder:
    def __init__(self):           
        self.records=[]        
        self.current=None 
        self.seen_lines = set()     
        self.shown_errors = set()    

    def add_item(self, item:Item):
        if item.size==0:
            return
        if self.current:
            gap=item.address != self.current.start + self.current.length
            full=self.current.length + item.size > MAX_T_BYTES
            if gap or full:
                self.flush()
        if self.current is None:
            self.current=TRecord(start=item.address)
            self.records.append(self.current)
        self.current.items.append(item)
        if item.reloc:             
            self.flush()

    def flush(self):
        if self.current:
            self.current.is_open=False
            self.current=None

    def correction(self, item: Item):
        self.flush()              
        self.add_item(item)       
        self.flush()

class Output(RecordBuilder):
    def object_program(self, name, start, length, entry)->str:
        self.flush()
        lines=[f"H{name[:6]:<6}{start:06X}{length:06X}"]
        lines+=[t.to_string() for t in self.records]
        lines.append(f"E{entry:06X}")
        return "\n".join(lines)
    def record_lines(self, name, start, length=0):
        lines=[f"H{name[:6]:<6}{start:06X}{length:06X}"]
        for t in self.records:
            mark="  (open)" if t.is_open else ""  
            lines.append(t.to_string()+mark)
        return lines
    def trace_block(self, line, locctr, code, symtab, litab,
                    name, start, length=0, entry=None):
        if entry is not None:
            self.flush()
        out=[f"Line {line.number}  LOCCTR {locctr:04X}  {line.text}",
               f"Object code: {code or '-'}"]

        self.seen_lines.add(line.number)         
        for k, (line_no, msg) in enumerate(errors):   
            ready=line_no in self.seen_lines or entry is not None
            if ready and k not in self.shown_errors:  
                out.append(f"ERROR(line {line_no}): {msg}")
                self.shown_errors.add(k)     

        out.append("SYMTAB:")
        for s in symtab.values():
            addr=f"{s.address:04X}" if s.defined else "----"  
            state="defined" if s.defined else "undefined"
            waiting=", ".join(f"{r.address:04X}" for r in s.refs) or "-"
            out.append(f"  {s.name}  {addr}  {state}  pending: {waiting}")

        out.append("LITTAB:")
        for lit in litab.values():
            addr=f"{lit.address:04X}" if lit.placed else "----"
            state="placed" if lit.placed else "not placed"
            waiting=", ".join(f"{r.address:04X}" for r in lit.refs) or "-"
            out.append(f"  {lit.text}  len {lit.length}  {addr}  {state}  pending: {waiting}")

        out.append("Records:")
        out+=self.record_lines(name, start, length)
        if entry is not None:                 
            out.append(f"E{entry:06X}")
        return "\n".join(out) + "\n"

    def save_files(self, prefix, obj_text, report, blocks):
        with open(f"{prefix}_obj.txt", "w") as f:
            f.write(obj_text+"\n")
        with open(f"{prefix}_trace.txt", "w") as f:
            f.write("REARRANGEMENT REPORT\n")
            f.write("\n".join(report)+"\n")
            f.write("\n".join(blocks))
    


