OPTAB = {
    #format1
    "FIX": (0xC4, 1), "FLOAT": (0xC0, 1), "NORM": (0xC8, 1),
    #format2
    "ADDR": (0x90, 2), "CLEAR": (0xB4, 2), "COMPR": (0xA0, 2), "DIVR": (0x9C, 2),
    "MULR": (0x98, 2), "RMO": (0xAC, 2), "SHIFTL": (0xA4, 2), "SHIFTR": (0xA8, 2),
    "SUBR": (0x94, 2), "SVC": (0xB0, 2), "TIXR": (0xB8, 2),
    #format3&4
    "ADD": (0x18, 3), "ADDF": (0x58, 3), "AND": (0x40, 3), "COMP": (0x28, 3),
    "COMPF": (0x88, 3), "DIV": (0x24, 3), "DIVF": (0x64, 3), "J": (0x3C, 3),
    "JEQ": (0x30, 3), "JGT": (0x34, 3), "JLT": (0x38, 3), "JSUB": (0x48, 3),
    "LDA": (0x00, 3), "LDB": (0x68, 3), "LDCH": (0x50, 3), "LDF": (0x70, 3),
    "LDL": (0x08, 3), "LDS": (0x6C, 3), "LDT": (0x74, 3), "LDX": (0x04, 3),
    "LPS": (0xD0, 3), "MUL": (0x20, 3), "MULF": (0x60, 3), "OR": (0x44, 3),
    "RD": (0xD8, 3), "RSUB": (0x4C, 3), "SSK": (0xEC, 3), "STA": (0x0C, 3),
    "STB": (0x78, 3), "STCH": (0x54, 3), "STF": (0x80, 3), "STI": (0xD4, 3),
    "STL": (0x14, 3), "STS": (0x7C, 3), "STSW": (0xE8, 3), "STT": (0x84, 3),
    "STX": (0x10, 3), "SUB": (0x1C, 3), "SUBF": (0x5C, 3), "TD": (0xE0, 3),
    "TIX": (0x2C, 3), "WD": (0xDC, 3),
    #format5
    "ADDK": (0xF8, 5), "SUBK": (0xF9, 5),
}

DIRECTIVES = {"START", "END", "LTORG", "RESW", "RESB", "WORD", "BYTE"}
UNSUPPORTED = {"BASE", "NOBASE", "EQU", "ORG", "USE", "CSECT"}

FORMAT_SIZE = {1: 1, 2: 2, 3: 3, 4: 4, 5: 3, 6: 3}


def instr_format(prefix, mnemonic):
    if mnemonic not in OPTAB:
        return None
    base = OPTAB[mnemonic][1]
    if base == 3:
        return {"": 3, "+": 4, "&": 6}.get(prefix, 3)
    return base


def byte_size(operand):
    op = (operand or "").strip()
    if len(op) >= 3 and op[1] == "'" and op[-1] == "'":
        body = op[2:-1]
        if op[0].upper() == "C":
            return len(body)
        if op[0].upper() == "X":
            return (len(body) + 1) // 2
    return 0


def _count(operand):
    try:
        return int((operand or "").strip())
    except ValueError:
        return 0          


def size_of(prefix, opcode, operand):
    opcode = (opcode or "").upper()
    if opcode in ("START", "END", "LTORG"):
        return 0
    if opcode == "WORD":
        return 3
    if opcode == "RESW":
        return 3 * _count(operand)
    if opcode == "RESB":
        return _count(operand)
    if opcode == "BYTE":
        return byte_size(operand)
    fmt = instr_format(prefix, opcode)
    return None if fmt is None else FORMAT_SIZE[fmt]


def size_of_line(line):
    return size_of(line.prefix, line.op, line.operand)