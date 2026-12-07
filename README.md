# One-Pass SIC/XE Assembler

Python 3, no external libraries.

## Run
python3 main.py samples/TESTFW.txt

Run it from the project root. Do not run the files in src/ directly.

## Output files
- TESTFW_student_rearranged.txt: rearranged source (R1)
- TESTFW_student_obj.txt: object program (H, T, E records)
- TESTFW_student_trace.txt: trace, with the rearrangement report at the top

The rearrangement report and any errors are also printed on the console.

## Files
- main.py: entry point
- src/reader.py: source reader
- src/optab.py: opcode table and size function
- src/rearrange.py: source rearrangement (R1)
- src/encoder.py: encoding of all six formats
- src/output.py: H, T and E records
- src/assembler.py: assembler pass
- src/shared.py: shared data classes and error reporting
- samples/: test programs, including TESTFW.txt
- tests/: test scripts
## GUI
python3 gui.py

Run it from the project root, then open samples/TESTFW.txt in the window.
The GUI shows the rearrangement report and the object code for the program.