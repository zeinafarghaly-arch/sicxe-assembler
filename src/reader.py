from src.shared import Line, error
from src.optab import OPTAB, DIRECTIVES, UNSUPPORTED

NO_OPERAND = {"RSUB", "LTORG", "FIX", "FLOAT", "NORM"}


def tokenize(s):
    tokens = []
    cur = ""
    in_quote = False
    for ch in s:
        if ch == "'":
            in_quote = not in_quote
            cur += ch
        elif ch.isspace() and not in_quote:
            if cur:
                tokens.append(cur)
                cur = ""
        else:
            cur += ch
    if cur:
        tokens.append(cur)
    return tokens


def parse_line(number, text):
    s = text.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith("."):
        return None
    tokens = tokenize(s)
    label = None
    if not s[0].isspace():
        label = tokens.pop(0)
    if not tokens:
        error(number, "missing opcode")
        return None
    op = tokens.pop(0)
    prefix = ""
    if op[0] in "+&":
        prefix = op[0]
        op = op[1:]
    if not op:
        error(number, "missing opcode")
        return None
    if op.upper() in UNSUPPORTED:
        error(number, f"unsupported directive {op.upper()}")
    elif op.upper() not in OPTAB and op.upper() not in DIRECTIVES:
        error(number, f"unknown instruction {op.upper()}")
    operand = None
    if op.upper() not in NO_OPERAND and tokens:
        operand = tokens[0]
    return Line(number, label, op.upper(), operand, prefix, s)


def read_source(path):
    lines = []
    with open(path) as f:
        for number, text in enumerate(f, start=1):
            line = parse_line(number, text)
            if line is not None:
                lines.append(line)
    return lines