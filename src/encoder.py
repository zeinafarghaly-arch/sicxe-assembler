from dataclasses import dataclass
import re
from typing import Optional, Tuple


BAD_OPERAND = "BAD_OPERAND"
BAD_REGISTER = "BAD_REGISTER"
BAD_CONSTANT = "BAD_CONSTANT"
BAD_PREFIX = "BAD_PREFIX"
FORMAT3_RANGE = "FORMAT3_RANGE"
FORMAT6_ADDRESS = "FORMAT6_ADDRESS"
ODD_HEX_DIGITS = "ODD_HEX_DIGITS"
UNKNOWN_INSTRUCTION = "UNKNOWN_INSTRUCTION"

ERROR_CODES = (
    BAD_OPERAND,
    BAD_REGISTER,
    BAD_CONSTANT,
    BAD_PREFIX,
    FORMAT3_RANGE,
    FORMAT6_ADDRESS,
    ODD_HEX_DIGITS,
    UNKNOWN_INSTRUCTION
)


@dataclass
class EncodeError:
    code: str
    message: str
    line_number: int = 0 

def make_error(code: str, message: str, line_number: int = 0) -> EncodeError:
    assert code in ERROR_CODES, f"unknown error code {code}"
    return EncodeError(code=code, message=message, line_number=line_number)


Result = Tuple[Optional[bytes], Optional[EncodeError]]

try:
    from src.shared import Line, Item, MASK_NONE
except ImportError:
    from shared import Line, Item, MASK_NONE

REGISTERS = {"A": 0, "X": 1, "L": 2, "B": 3, "S": 4, "T": 5, "F": 6, "PC": 8, "SW": 9}


TEMP_OPCODES = {
    # format 1
    "FIX": (0xC4, 1), "FLOAT": (0xC0, 1), "NORM": (0xC8, 1),
    # format 2
    "ADDR": (0x90, 2), "SUBR": (0x94, 2), "MULR": (0x98, 2), "DIVR": (0x9C, 2),
    "COMPR": (0xA0, 2), "SHIFTL": (0xA4, 2), "SHIFTR": (0xA8, 2), "RMO": (0xAC, 2),
    "SVC": (0xB0, 2), "CLEAR": (0xB4, 2), "TIXR": (0xB8, 2),
    # format 5
    "ADDK": (0xF8, 5), "SUBK": (0xF9, 5),
    # format 3 (also written +  for format 4 and &  for format 6)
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
}


def register_number(name: str):
    """Turn a register name like 'X' into its number. Returns (number, None) or (None, error)."""
    key = name.strip().upper()
    if key not in REGISTERS:
        return None, make_error(BAD_REGISTER, f"Unknown register '{name}'")
    return REGISTERS[key], None


def encode_format1(opcode: int) -> Result:
    """Format 1: 1 byte, just the opcode (e.g. FIX = C4)."""
    if not isinstance(opcode, int) or not 0 <= opcode <= 0xFF:
        return None, make_error(BAD_OPERAND, f"Invalid opcode {opcode!r} for format 1")
    return bytes([opcode]), None


def encode_format2(opcode: int, r1: int, r2: int = 0) -> Result:
    """Format 2: 2 bytes = opcode, then r1 in the high 4 bits and r2 in the low 4 bits.
    CLEAR X -> B4 10.  Instructions with one register use r2 = 0."""
    if not isinstance(opcode, int) or not 0 <= opcode <= 0xFF:
        return None, make_error(BAD_OPERAND, f"Invalid opcode {opcode!r} for format 2")
    valid = set(REGISTERS.values())
    for r in (r1, r2):
        if r not in valid and r != 0:
            return None, make_error(BAD_REGISTER, f"Invalid register number {r!r}")
    return bytes([opcode, (r1 << 4) | r2]), None


def encode_word(value: int) -> Result:
    """WORD: 3 bytes. Accepts -8388608..16777215 (signed or unsigned 24-bit)."""
    if not isinstance(value, int) or isinstance(value, bool):
        return None, make_error(BAD_CONSTANT, f"WORD value {value!r} is not an integer")
    if not -(1 << 23) <= value <= (1 << 24) - 1:
        return None, make_error(BAD_CONSTANT, f"WORD value {value} does not fit in 3 bytes")
    return (value & 0xFFFFFF).to_bytes(3, "big"), None


def encode_byte(operand: str) -> Result:
    """BYTE operand: C'EOF' -> 45 4F 46, X'F1' -> F1."""
    text = operand.strip()
    if len(text) < 3 or text[1] != "'" or text[-1] != "'":
        return None, make_error(BAD_OPERAND, f"Bad BYTE operand '{operand}'")

    kind = text[0].upper()
    body = text[2:-1]

    if kind == "C":
        if body == "":
            return None, make_error(BAD_CONSTANT, "Empty character constant")
        try:
            return body.encode("ascii"), None
        except UnicodeEncodeError:
            return None, make_error(BAD_CONSTANT, f"Non-ASCII character in '{operand}'")

    if kind == "X":
        if body == "":
            return None, make_error(BAD_CONSTANT, "Empty hex constant")
        if any(ch not in "0123456789abcdefABCDEF" for ch in body):
            return None, make_error(BAD_CONSTANT, f"Invalid hex digit in '{operand}'")
        if len(body) % 2 != 0:
            return None, make_error(ODD_HEX_DIGITS, f"Odd number of hex digits in '{operand}'")
        return bytes.fromhex(body), None

    return None, make_error(BAD_OPERAND, f"BYTE operand must start with C or X: '{operand}'")


def encode_literal(literal: str) -> Result:
    """Literals: =C'..' and =X'..' reuse encode_byte, =W'..' reuses encode_word."""
    text = literal.strip()
    if not text.startswith("="):
        return None, make_error(BAD_OPERAND, f"Literal must start with '=': '{literal}'")
    body = text[1:]

    if body[:1].upper() == "W":
        if len(body) < 3 or body[1] != "'" or body[-1] != "'":
            return None, make_error(BAD_OPERAND, f"Bad word literal '{literal}'")
        try:
            value = int(body[2:-1])
        except ValueError:
            return None, make_error(BAD_CONSTANT, f"Invalid number in '{literal}'")
        return encode_word(value)

    return encode_byte(body)


def choose_displacement(target: int, pc: int):
    """PC-relative only (no BASE in this project). pc = address of the next instruction.
    Returns ((disp, flag_b, flag_p), None) or (None, FORMAT3_RANGE error)."""
    disp = target - pc
    if -2048 <= disp <= 2047:
        return (disp, 0, 1), None
    return None, make_error(FORMAT3_RANGE, f"Displacement {disp} is outside -2048..2047")


def encode_format3(opcode: int, flags: dict, disp: int) -> Result:
    """
    Format 3: 3 bytes.
      byte 1: opcode (top 6 bits) + n + i
      byte 2: x b p e (high nibble) + disp bits 11..8 (low nibble)
      byte 3: disp bits 7..0
    PC-relative disp may be negative (-2048..2047), stored as 12-bit two's complement.
    """
    if not isinstance(opcode, int) or not 0 <= opcode <= 0xFF:
        return None, make_error(BAD_OPERAND, f"Invalid opcode {opcode!r}")

    for name in ("n", "i", "x", "b", "p", "e"):
        if flags.get(name, 0) not in (0, 1):
            return None, make_error(BAD_OPERAND, f"Flag '{name}' must be 0 or 1")
    n, i, x = flags.get("n", 0), flags.get("i", 0), flags.get("x", 0)
    b, p, e = flags.get("b", 0), flags.get("p", 0), flags.get("e", 0)

    if e != 0:
        return None, make_error(BAD_OPERAND, "Format 3 must have e = 0 (use format 4 for +)")
    if b and p:
        return None, make_error(BAD_OPERAND, "b and p cannot both be set")

    low, high = (-2048, 2047) if p else (0, 4095)
    if not isinstance(disp, int) or not low <= disp <= high:
        return None, make_error(FORMAT3_RANGE, f"Displacement {disp} is out of range {low}..{high}")

    disp &= 0xFFF  # 12-bit two's complement
    byte1 = (opcode & 0xFC) | (n << 1) | i
    byte2 = (x << 7) | (b << 6) | (p << 5) | (e << 4) | (disp >> 8)
    byte3 = disp & 0xFF
    return bytes([byte1, byte2, byte3]), None


def encode_format4(opcode: int, flags: dict, address: int) -> Result:
    """
    Format 4 (+ prefix): 4 bytes, e = 1, 20-bit address.
      byte 1: opcode (top 6 bits) + n + i
      byte 2: x b p e (high nibble) + address bits 19..16 (low nibble)
      byte 3: address bits 15..8
      byte 4: address bits 7..0
    b and p are normally 0 because the address is absolute.
    """
    if not isinstance(opcode, int) or not 0 <= opcode <= 0xFF:
        return None, make_error(BAD_OPERAND, f"Invalid opcode {opcode!r}")

    for name in ("n", "i", "x", "b", "p"):
        if flags.get(name, 0) not in (0, 1):
            return None, make_error(BAD_OPERAND, f"Flag '{name}' must be 0 or 1")
    n, i, x = flags.get("n", 0), flags.get("i", 0), flags.get("x", 0)
    b, p = flags.get("b", 0), flags.get("p", 0)

    if b or p:
        return None, make_error(BAD_OPERAND, "Format 4 uses an absolute address: b and p must be 0")

    if not isinstance(address, int) or not 0 <= address <= 0xFFFFF:
        return None, make_error(BAD_OPERAND, f"Address {address!r} does not fit in 20 bits")

    byte1 = (opcode & 0xFC) | (n << 1) | i
    byte2 = (x << 7) | (b << 6) | (p << 5) | (1 << 4) | (address >> 16)
    byte3 = (address >> 8) & 0xFF
    byte4 = address & 0xFF
    return bytes([byte1, byte2, byte3, byte4]), None


def encode_format5(opcode: int, reg: int, constant: int) -> Result:
    """Format 5 (ADDK/SUBK): opcode, register<<4, constant 0..255. ADDK X,5 -> F8 10 05."""
    if opcode not in (0xF8, 0xF9):
        return None, make_error(BAD_OPERAND, f"Invalid opcode {opcode!r} for format 5")
    if reg not in range(0, 6):  # A X L B S T
        return None, make_error(BAD_REGISTER, "Format 5 allows only A, X, L, B, S, T")
    if not isinstance(constant, int) or not 0 <= constant <= 255:
        return None, make_error(BAD_CONSTANT, f"Format 5 constant {constant!r} must be 0..255")
    return bytes([opcode, reg << 4, constant]), None


def encode_format6(opcode: int, address: int) -> Result:
    """Format 6 (&): 3 bytes = opcode with n=i=0, then a 16-bit address. &LDA at 1000 -> 00 10 00."""
    if not isinstance(opcode, int) or not 0 <= opcode <= 0xFF:
        return None, make_error(BAD_OPERAND, f"Invalid opcode {opcode!r} for format 6")
    if not isinstance(address, int) or not 0 <= address <= 0xFFFF:
        return None, make_error(FORMAT6_ADDRESS, f"Format 6 address {address!r} is above FFFF")
    return bytes([opcode & 0xFC, address >> 8, address & 0xFF]), None


class SimpleContext:
    """Test stand-in. Person 3's real context needs: lookup(name) -> address or None."""

    def __init__(self, symbols=None):
        self.symbols = symbols or {}

    def lookup(self, name):
        return self.symbols.get(name)

# ---------------------------------------------------------------------------
# Single entry point called by Person 3's main program
# ---------------------------------------------------------------------------

_SYMBOL = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_INDEXED = re.compile(r",\s*X\s*$", re.IGNORECASE)
_ONE_REGISTER = {"CLEAR", "TIXR"}


def _fail(err: EncodeError, line_number: int):
    err.line_number = line_number
    return None, err


def _to_int(text: str):
    try:
        return int(text)
    except ValueError:
        return None


def _is_name(text: str) -> bool:
    return bool(_SYMBOL.match(text)) or text.startswith("=")


def encode(line: Line, locctr: int, context) -> Tuple[Optional[Item], Optional[EncodeError]]:
    """Encode one line. Returns (Item, None) or (None, EncodeError with line number).
    Forward references (context.lookup -> None) give dummy zeros, relocatable=False,
    needs_correction=True. To correct, call encode() again with the same line and the
    instruction's original locctr once the symbol or literal has an address."""

    op = (line.op or "").strip().upper()
    operand = (line.operand or "").strip()
    prefix = (line.prefix or "").strip()
    num = line.number

    def fail(code, message):
        return _fail(make_error(code, message), num)

    def done(pair, relocatable=False, needs_correction=False, mask=0, symbol=""):
        data, err = pair
        if err:
            return _fail(err, num)
        fmt = TEMP_OPCODES[op][1] if op in TEMP_OPCODES else 0
        if prefix == "+":
            fmt = 4
        elif prefix == "&":
            fmt = 6
        item = Item(
            address=locctr,
            bytes_hex=data.hex().upper(),
            size=len(data),
            reloc=relocatable,
            mask=f"{mask:03X}" if relocatable else MASK_NONE,
            fmt=fmt,
            pending=symbol if needs_correction else None,
        )
        item.needs_correction = needs_correction   # for assembler.py and the tests
        item.symbol = symbol
        return item, None

    # ---- data directives ----
    if op in ("WORD", "BYTE"):
        if prefix:
            return fail(BAD_PREFIX, f"Prefix '{prefix}' not allowed on {op}")
        if op == "BYTE":
            return done(encode_byte(operand))
        value = _to_int(operand)
        if value is not None:
            return done(encode_word(value))
        if not _SYMBOL.match(operand):
            return fail(BAD_OPERAND, f"WORD operand '{operand}' is not a number or a label")
        target = context.lookup(operand)
        if target is None:
            return done((bytes(3), None), needs_correction=True ,symbol=operand)
        return done(encode_word(target), relocatable=True, mask=0x03F)

    # ---- instructions ----
    if op not in TEMP_OPCODES:
        return fail(UNKNOWN_INSTRUCTION, f"Unknown instruction '{op}'")
    opcode, fmt = TEMP_OPCODES[op]

    if prefix not in ("", "+", "&"):
        return fail(BAD_PREFIX, f"Unknown prefix '{prefix}'")
    if prefix and fmt != 3:
        return fail(BAD_PREFIX, f"Prefix '{prefix}' is not allowed on {op} (format {fmt})")

    # ---- format 1 ----
    if fmt == 1:
        if operand:
            return fail(BAD_OPERAND, f"{op} takes no operand")
        return done(encode_format1(opcode))

    # ---- format 2 ----
    if fmt == 2:
        parts = [p.strip() for p in operand.split(",")] if operand else []
        if op == "SVC":
            if len(parts) != 1 or _to_int(parts[0]) is None or not 0 <= _to_int(parts[0]) <= 15:
                return fail(BAD_OPERAND, "SVC needs one number 0..15")
            r1, r2 = _to_int(parts[0]), 0
        elif op in ("SHIFTL", "SHIFTR"):
            if len(parts) != 2:
                return fail(BAD_OPERAND, f"{op} needs a register and a count")
            r1, error = register_number(parts[0])
            if error:
                return _fail(error, num)
            count = _to_int(parts[1])
            if count is None or not 1 <= count <= 16:
                return fail(BAD_CONSTANT, f"{op} count must be 1..16")
            r2 = count - 1
        else:
            wanted = 1 if op in _ONE_REGISTER else 2
            if len(parts) != wanted:
                return fail(BAD_OPERAND, f"{op} needs {wanted} register(s)")
            r1, error = register_number(parts[0])
            if error:
                return _fail(error, num)
            r2 = 0
            if wanted == 2:
                r2, error = register_number(parts[1])
                if error:
                    return _fail(error, num)
        return done(encode_format2(opcode, r1, r2))

    # ---- format 5 ----
    if fmt == 5:
        parts = [p.strip() for p in operand.split(",")] if operand else []
        if len(parts) != 2:
            return fail(BAD_OPERAND, f"{op} needs a register and a constant")
        reg, error = register_number(parts[0])
        if error:
            return _fail(error, num)
        constant = _to_int(parts[1])
        if constant is None:
            return fail(BAD_CONSTANT, f"'{parts[1]}' is not a number")
        return done(encode_format5(opcode, reg, constant))

    # ---- formats 3 / 4 / 6 ----
    if op == "RSUB":
        if operand:
            return fail(BAD_OPERAND, "RSUB takes no operand")
        if prefix == "&":
            return done(encode_format6(opcode, 0))
        flags = dict(n=1, i=1, x=0, b=0, p=0, e=0)
        if prefix == "+":
            return done(encode_format4(opcode, flags, 0))
        return done(encode_format3(opcode, flags, 0))

    if not operand:
        return fail(BAD_OPERAND, f"{op} needs an operand")

    x = 0
    m = _INDEXED.search(operand)
    if m:
        x, operand = 1, operand[:m.start()].strip()
    elif "," in operand and not operand.startswith("="):
        return fail(BAD_OPERAND, f"Only ',X' is allowed after the operand: '{operand}'")

    # ---- format 6 ----
    if prefix == "&":
        if x or operand[:1] in ("#", "@"):
            return fail(BAD_OPERAND, "Format 6 does not allow ,X, # or @")
        if not _is_name(operand):
            return fail(BAD_OPERAND, f"Bad format 6 operand '{operand}'")
        if operand.startswith("="):
            _, lit_err = encode_literal(operand)
            if lit_err:
                return _fail(lit_err, num)
        target = context.lookup(operand)
        if target is None:
            return done(encode_format6(opcode, 0), needs_correction=True, symbol=operand)
        return done(encode_format6(opcode, target), relocatable=True, mask=0x00F)

    # ---- formats 3 / 4 ----
    extended = prefix == "+"
    if operand.startswith("#"):
        n_bit, i_bit, operand = 0, 1, operand[1:].strip()
    elif operand.startswith("@"):
        n_bit, i_bit, operand = 1, 0, operand[1:].strip()
    else:
        n_bit, i_bit = 1, 1
    if x and n_bit != i_bit:
        return fail(BAD_OPERAND, "Indexing cannot be combined with # or @")
    if not operand:
        return fail(BAD_OPERAND, "Missing operand after prefix character")

    flags = dict(n=n_bit, i=i_bit, x=x, b=0, p=0, e=1 if extended else 0)

    constant = _to_int(operand)
    if constant is not None:  # #number: never relocatable
        if (n_bit, i_bit) != (0, 1):
            return fail(BAD_OPERAND, "A bare number needs '#' (immediate)")
        if extended:
            return done(encode_format4(opcode, flags, constant))
        return done(encode_format3(opcode, flags, constant))

    if not _is_name(operand):
        return fail(BAD_OPERAND, f"Bad operand '{operand}'")
    if operand.startswith("="):
        _, lit_err = encode_literal(operand)
        if lit_err:
            return _fail(lit_err, num)

    target = context.lookup(operand)
    if target is None:  # forward reference: dummy zeros, relocation bit 0
        if extended:
            return done(encode_format4(opcode, flags, 0), needs_correction=True, symbol=operand)
        flags["p"] = 1
        return done(encode_format3(opcode, flags, 0), needs_correction=True, symbol=operand)

    if extended:
        return done(encode_format4(opcode, flags, target), relocatable=True, mask=0x01F)

    choice, err = choose_displacement(target, locctr + 3)
    if err:
        return _fail(err, num)
    disp, flags["b"], flags["p"] = choice
    return done(encode_format3(opcode, flags, disp))