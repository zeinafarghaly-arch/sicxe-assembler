from src.reader import read_source

for l in read_source("test_source.asm"):
    print(l.number, l.label, l.prefix, l.op, l.operand)