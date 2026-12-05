import sys
from  gui_model import Session

def main(path):
    base=path.rsplit(".",1)[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    s= Session()
    s.open(path)
    s.rearrange()
    s.run_end()

    s.save_rearranged(f"{base}_student_rearranged.txt")
    s.save_all(f"{base}_student")


    print("Rearrangement Report:")
    print("\n".join(str(r) for r in s.report))
    print("\nObject Code:")
    print(s.object_text())
    errs=s.current()[1]["errors"]
    print(f"{len(errs)} error(s)")
    for no,msg in errs:
        print(f" line {no}: {msg}")
    print(f"\nWrote {base}_student_rearranged.txt,{base}_student_obj.text,{base}_student_trace.txt")

if __name__=="__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python main.py <source_file>")
    main(sys.argv[1])
