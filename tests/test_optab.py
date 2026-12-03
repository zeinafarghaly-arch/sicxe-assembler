from src.optab import *

assert size_of("", "LDA", "X") == 3
assert size_of("+", "LDA", "X") == 4
assert size_of("&", "LDA", "X") == 3
assert size_of("", "CLEAR", "A") == 2
assert size_of("", "ADDK", "X,5") == 3
assert size_of("", "RESW", "10") == 30
assert size_of("", "BYTE", "C'EOF'") == 3
assert size_of("", "BYTE", "X'F1'") == 1
assert size_of("", "TIO", "") is None
assert OPTAB["ADDK"][0] == 0xF8
assert size_of("", "RSUB", None) == 3
assert size_of("", "LTORG", None) == 0
print("all tests passed")