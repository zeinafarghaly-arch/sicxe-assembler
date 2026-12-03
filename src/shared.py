from dataclasses import dataclass, field
from typing import Optional

MASK_NONE="000"
MASK_FM4="01F"
MASK_FMT6="00F"
MASK_WORD="03F"

def reloc_mask(fmt:int, is_word:bool =False) -> str:
    if is_word:
        return MASK_WORD
    return {4:MASK_FM4, 6:MASK_FMT6}.get(fmt, MASK_NONE)

@dataclass
class Line:
    number: int
    label: Optional[str]
    op: str
    operand: Optional[str]
    prefix: str=""
    text: str=""

@dataclass
class Ref:
    address:int
    fmt:int
    opcode: int=0
    n: int=0
    i: int=0
    x: int=0
    is_word: bool = False
    line_no: int=0

@dataclass
class Item:
    address: int
    bytes_hex: str
    size: int
    reloc: bool=False
    mask: str=MASK_NONE
    fmt: int=0
    pending: Optional[str]=None


@dataclass
class TRecord:
    start:int
    items: list=field(default_factory=list)
    is_open: bool=True
    
    @property
    def length(self)->int:
        return sum(it.size for it in self.items)
    
    @property
    def mask(self)->str:
        if self.items and self.items[-1].reloc:
            return self.items[-1].mask
        return MASK_NONE

    @property
    def code(self)->str:
        return "".join(it.bytes_hex for it in self.items)

    def to_string(self)->str:
        return f"T{self.start:06X}{self.length:02X}{self.mask}{self.code}"

@dataclass
class Event:
    kind:str
    item: Optional[Item]=None
    info: dict=field(default_factory=dict)

@dataclass
class Symbol:
    name:str
    address: Optional[int]=None
    defined: bool=False
    refs: list=field(default_factory=list)

@dataclass
class Literal:
    text:str
    length: int
    address: Optional[int]=None
    placed: bool=False
    refs: list=field(default_factory=list)

errors: list=[]
def error(line_no: int,msg: str):
    errors.append((line_no,msg))
    print(f"error (line{line_no}):{msg}")

def reset_errors():
    errors.clear()