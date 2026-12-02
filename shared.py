from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Line:
    number: int
    label: Optional[str]
    op: str
    operand: Optional[str]
    prefix: str=""
    text: str=""

@dataclass
class Item:
    address: int
    bytes_hex: str
    size: int
    reloc: bool=False
    mask: str="000"
    fmt: int=0
    pending: Optional[str]=None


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