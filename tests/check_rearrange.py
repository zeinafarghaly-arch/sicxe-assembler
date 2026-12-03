from src.reader import read_source
from src.rearrange import rearrange, write_rearranged

lines = read_source("test_edge.asm")
new_lines, report = rearrange(lines)
write_rearranged(new_lines, "test_rearranged.asm")
print("\n".join(report))