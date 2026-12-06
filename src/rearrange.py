from dataclasses import replace
from src.optab import OPTAB, size_of, byte_size


def lit_key(operand):
    op = operand.strip()
    if op.upper().endswith(",X"):
        op = op[:-2]
    return op


def is_literal(l):
    return bool(l.operand) and l.operand.startswith("=")


def layout(lines):
    addr, syms, lits = {}, {}, {}
    pending, seen = [], set()
    locctr = 0
    for i, l in enumerate(lines):
        if l.op == "START":
            try:
                locctr = int(l.operand or "0", 16)
            except ValueError:
                locctr = 0
        addr[i] = locctr
        if l.label:
            syms[l.label] = locctr
        if is_literal(l):
            k = lit_key(l.operand)
            if k not in seen:
                seen.add(k)
                pending.append(k)
        if l.op in ("LTORG", "END"):
            for k in pending:
                lits[k] = locctr
                locctr += byte_size(k[1:])
            pending = []
        else:
            locctr += size_of(l.prefix, l.op, l.operand) or 0
    return addr, syms, lits


def target_address(l, syms, lits):
    if not l.operand:
        return None
    if is_literal(l):
        return lits.get(lit_key(l.operand))
    name = l.operand.split(",")[0]
    if name[:1] in "#@":
        name = name[1:]
    return syms.get(name)


def is_fmt3(l):
    return l.prefix == "" and l.op in OPTAB and OPTAB[l.op][1] == 3 and l.op != "RSUB"


def in_range(disp):
    return -2048 <= disp <= 2047


def movable(l):
    if not l.label:
        return False
    if l.op in ("RESW", "RESB", "BYTE"):
        return True
    if l.op == "WORD":
        return bool(l.operand) and l.operand.strip().lstrip("-").isdigit()
    return False


def fmt3_status(lines):
    addr, syms, lits = layout(lines)
    status = {}
    for i, l in enumerate(lines):
        if is_fmt3(l):
            t = target_address(l, syms, lits)
            if t is not None:
                status[id(l)] = in_range(t - (addr[i] + 3))
    return status


def rearrange(lines):
    n = len(lines)
    end = n - 1 if lines[-1].op == "END" else None
    body_end = end if end is not None else n
    original = fmt3_status(lines)

    def build(moved):
        order = [0] + moved
        order += [i for i in range(1, body_end) if i not in moved]
        if end is not None:
            order.append(end)
        return [lines[k] for k in order]

    moved = []
    report = []
    for c in range(1, body_end):
        l = lines[c]
        if l.label and l.op == "WORD" and not movable(l):
            report.append(f"{l.label}: not moved, WORD operand is a label")
            continue
        if not movable(l):
            continue
        new = fmt3_status(build(moved + [c]))
        blocker = None
        for j in range(n):
            m = lines[j]
            if original.get(id(m)) is True and new.get(id(m)) is False:
                blocker = m
                break
        if blocker is None:
            in_place=moved==list(range(1,c))
            moved.append(c)
            report.append(f"{l.label}: already at top, nothing to move" if in_place 
                          else f"{l.label}: moved")
        else:
            report.append(f"{l.label}: not moved, blocked by line {blocker.number}: "
                          f"{blocker.text.strip()}")
    new_lines = []
    for k,x in enumerate(build(moved)):
        y=replace(x,number=k+1)
        y.orig=x.number
        new_lines.append(y)
    return new_lines, report


def write_rearranged(new_lines, path):
    with open(path, "w") as f:
        for l in new_lines:
            f.write(l.text + "\n")