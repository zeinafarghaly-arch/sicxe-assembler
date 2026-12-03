import sys
from reader import read_source
from rearrange import rearrange, write_rearranged

path = sys.argv[1] if len(sys.argv) > 1 else "TESTFW.txt"
out = path.rsplit(".", 1)[0] + "_student_rearranged.txt"

lines = read_source(path)
lines, report = rearrange(lines)
write_rearranged(lines, out)

print("\n".join(report))
print("written:", out)