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


def encode_format1(opcode: int) -> Result:
    raise NotImplementedError


def encode_format2(opcode: int, r1: int, r2: int = 0) -> Result:
    raise NotImplementedError


def encode_word(value: int) -> Result:
    raise NotImplementedError


def encode_byte(operand: str) -> Result:
    """operand like C'EOF' or X'F1'."""
    raise NotImplementedError


def encode_format3(opcode: int, flags: dict, disp: int) -> Result:
    """flags: {'n':0/1,'i':0/1,'x':0/1,'b':0/1,'p':0/1,'e':0}"""
    raise NotImplementedError


def encode_format4(opcode: int, flags: dict, address: int) -> Result:
    raise NotImplementedError


def encode_format5(*args) -> Result:
    raise NotImplementedError  # check course spec for layout


def encode_format6(*args) -> Result:
    raise NotImplementedError  # check course spec for layout and address rules


def encode_literal(literal: str) -> Result:
    """=C'..', =X'..', =W'..' - reuse encode_byte / encode_word."""
    raise NotImplementedError


def choose_displacement(target: int, pc: int, base: Optional[int]):
    """
    Pick PC-relative (-2048..2047) or base-relative (0..4095).
    Returns (disp, flag_b, flag_p) or raises/returns FORMAT3_RANGE error.
    Kept separate so it can be tested with fake numbers.
    """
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