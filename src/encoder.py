"""
encoder.py - Person 2 (Encoding) module for the One-Pass SIC/XE Assembler.

Owns: formats 1-6, WORD, BYTE, literal bytes, and all encoding errors.

Result convention (used by EVERY encode function):
    returns (bytes_or_Item, None)   on success
    returns (None, EncodeError)     on failure
Never both, never an exception for normal bad input.
"""

from dataclasses import dataclass
from typing import Optional, Tuple

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

BAD_OPERAND = "BAD_OPERAND"
BAD_REGISTER = "BAD_REGISTER"
BAD_CONSTANT = "BAD_CONSTANT"
BAD_PREFIX = "BAD_PREFIX"
FORMAT3_RANGE = "FORMAT3_RANGE"
FORMAT6_ADDRESS = "FORMAT6_ADDRESS"
ODD_HEX_DIGITS = "ODD_HEX_DIGITS"

ERROR_CODES = (
    BAD_OPERAND,
    BAD_REGISTER,
    BAD_CONSTANT,
    BAD_PREFIX,
    FORMAT3_RANGE,
    FORMAT6_ADDRESS,
    ODD_HEX_DIGITS,
)


@dataclass
class EncodeError:
    code: str
    message: str
    line_number: int = 0  # low-level functions don't know it; encode() fills it in


def make_error(code: str, message: str, line_number: int = 0) -> EncodeError:
    assert code in ERROR_CODES, f"unknown error code {code}"
    return EncodeError(code=code, message=message, line_number=line_number)


# Result of every encode function
Result = Tuple[Optional[bytes], Optional[EncodeError]]

# ---------------------------------------------------------------------------
# Shared structures (replace with the team's agreed versions when ready)
# ---------------------------------------------------------------------------


@dataclass
class Line:
    number: int
    label: str = ""
    operation: str = ""
    operand: str = ""
    prefix: str = ""  # "+", "&", "$", ... whatever the team agrees on


@dataclass
class Item:
    address: int
    bytes: bytes
    relocatable: bool = False   # relocation bit for Person 4
    mask: int = 0               # mask info for Person 4
    needs_correction: bool = False  # forward reference, Person 3 patches later


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REGISTERS = {"A": 0, "X": 1, "L": 2, "B": 3, "S": 4, "T": 5, "F": 6, "PC": 8, "SW": 9}

# Temporary opcode table (mnemonic -> (opcode, format)). Person 1 replaces this.
TEMP_OPCODES = {
    "LDA": (0x00, 3),
    "STA": (0x0C, 3),
    "ADD": (0x18, 3),
    "CLEAR": (0xB4, 2),
    "FIX": (0xC4, 1),
}

# ---------------------------------------------------------------------------
# Encoders (stubs - fill in one at a time, in this order)
# ---------------------------------------------------------------------------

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


def choose_displacement(target: int, pc: int, base: Optional[int]):
    """
    Decide how to reach `target` from a format 3 instruction.
    pc = address of the NEXT instruction (locctr + 3).
    Returns ((disp, flag_b, flag_p), None) or (None, FORMAT3_RANGE error).
    """
    # 1. PC-relative: -2048..2047
    disp = target - pc
    if -2048 <= disp <= 2047:
        return (disp, 0, 1), None

    # 2. Base-relative: 0..4095 (only if a base register value is known)
    if base is not None:
        disp = target - base
        if 0 <= disp <= 4095:
            return (disp, 1, 0), None

    return None, make_error(
        FORMAT3_RANGE,
        f"Address {target:X} is out of range for PC-relative and base-relative addressing",
    )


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


def encode_format5(*args) -> Result:
    raise NotImplementedError  # check course spec for layout


def encode_format6(*args) -> Result:
    raise NotImplementedError  # check course spec for layout and address rules


def encode_literal(literal: str) -> Result:
    """=C'..', =X'..', =W'..' - reuse encode_byte / encode_word."""
    raise NotImplementedError



# ---------------------------------------------------------------------------
# Single entry point called by Person 3's main program
# ---------------------------------------------------------------------------


def encode(line: Line, locctr: int, context) -> Tuple[Optional[Item], Optional[EncodeError]]:
    """
    context should provide: symbol lookup, base register value, PC value.
    Picks the right encoder from the opcode table and prefix, fills in the
    line number on any error, and returns an Item.
    """
    raise NotImplementedError