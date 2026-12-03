import sys
from src.reader import read_source
from src.rearrange import rearrange, write_rearranged
from src.assembler import Assembler

def main(path):
    prefix=path.rsplit(".",1)[0]
    lines= read_source(path)
    new_lines, report = rearrange(lines)
    write_rearranged(new_lines, prefix+"_rearranged.txt")
    a=Assembler()
    a.assemble(new_lines)

    print("Rearrangement Report:")
    print("\n".join(str(r) for r in report))
    print("\nObject Code:")
    print(a.out.object_program(a.name, a.start, a.length, a.entry))

if __name__=="__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python main.py <source_file>")
    main(sys.argv[1])
