from src.reader import parse_line

l = parse_line(1, "COPY     START   1000")
assert (l.label, l.op, l.operand, l.prefix) == ("COPY", "START", "1000", "")

l = parse_line(2, "FIRST    +JSUB   RDREC      read record")
assert (l.label, l.op, l.operand, l.prefix) == ("FIRST", "JSUB", "RDREC", "+")

l = parse_line(3, "         &LDA    RESULT")
assert (l.label, l.op, l.operand, l.prefix) == (None, "LDA", "RESULT", "&")

l = parse_line(4, "         RSUB               return")
assert (l.op, l.operand) == ("RSUB", None)

l = parse_line(5, "EOF      BYTE    C'EOF A'")
assert l.operand == "C'EOF A'"

l = parse_line(6, "         ADDK    X,5")
assert l.operand == "X,5"

assert parse_line(7, ". a comment") is None
assert parse_line(8, "") is None
print("reader tests passed")