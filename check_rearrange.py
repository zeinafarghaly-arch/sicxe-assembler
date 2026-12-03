from reader import read_source
from rearrange import rearrange, write_rearranged

lines = read_source("test_source.asm")
new_lines, report = rearrange(lines)
write_rearranged(new_lines, "test_rearranged.asm")
print("\n".join(report))