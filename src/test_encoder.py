"""
test_encoder.py - run with:  python -m unittest test_encoder -v
Tests that start as TODO fail on purpose; turn them green one by one.
"""

import unittest
import encoder as enc


class TestFormat1(unittest.TestCase):
    def test_fix(self):
        self.assertEqual(enc.encode_format1(0xC4), (b"\xC4", None))


class TestFormat2(unittest.TestCase):
    def test_clear_x(self):
        # CLEAR X -> B4 10
        self.assertEqual(enc.encode_format2(0xB4, 1, 0), (b"\xB4\x10", None))

    def test_bad_register(self):
        num, err = enc.register_number("Q")
        self.assertIsNone(num)
        self.assertEqual(err.code, enc.BAD_REGISTER)

    def test_register_lookup(self):
        self.assertEqual(enc.register_number("x"), (1, None))
    def test_bad_opcode(self):
        result, err = enc.encode_format1(0x1FF)
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.BAD_OPERAND)


class TestWord(unittest.TestCase):
    def test_small_value(self):
        self.assertEqual(enc.encode_word(5), (b"\x00\x00\x05", None))

    def test_out_of_range(self):
        result, err = enc.encode_word(16777216)
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.BAD_CONSTANT)

    def test_negative(self):
        self.assertEqual(enc.encode_word(-1), (b"\xFF\xFF\xFF", None))


class TestByte(unittest.TestCase):
    def test_char(self):
        self.assertEqual(enc.encode_byte("C'EOF'"), (b"EOF", None))

    def test_hex(self):
        self.assertEqual(enc.encode_byte("X'F1'"), (b"\xF1", None))

    def test_odd_hex_digits(self):
        result, err = enc.encode_byte("X'F'")
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.ODD_HEX_DIGITS)
    def test_bad_hex_digit(self):
        result, err = enc.encode_byte("X'ZZ'")
        self.assertEqual(err.code, enc.BAD_CONSTANT)

    def test_empty_char(self):
        result, err = enc.encode_byte("C''")
        self.assertEqual(err.code, enc.BAD_CONSTANT)

    def test_malformed(self):
        result, err = enc.encode_byte("EOF")
        self.assertEqual(err.code, enc.BAD_OPERAND)


class TestFormat3(unittest.TestCase):
    def test_lda_immediate(self):
        # LDA #3 -> 01 00 03  (n=0, i=1)
        flags = dict(n=0, i=1, x=0, b=0, p=0, e=0)
        self.assertEqual(enc.encode_format3(0x00, flags, 3), (b"\x01\x00\x03", None))

    def test_pc_relative_encoding(self):
        # STL RETADR at 0000, RETADR at 0030 -> 17202D
        flags = dict(n=1, i=1, x=0, b=0, p=1, e=0)
        self.assertEqual(enc.encode_format3(0x14, flags, 0x2D), (b"\x17\x20\x2D", None))

    def test_negative_displacement(self):
        # disp = -3 -> 0xFFD
        flags = dict(n=1, i=1, x=0, b=0, p=1, e=0)
        self.assertEqual(enc.encode_format3(0x0C, flags, -3), (b"\x0F\x2F\xFD", None))

    def test_range_error(self):
        flags = dict(n=1, i=1, x=0, b=0, p=1, e=0)
        result, err = enc.encode_format3(0x00, flags, 3000)
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.FORMAT3_RANGE)

class TestChooseDisplacement(unittest.TestCase):
    def test_pc_relative(self):
        self.assertEqual(enc.choose_displacement(0x30, 0x03, None), ((0x2D, 0, 1), None))

    def test_base_relative(self):
        # too far for PC-relative, within reach of base
        self.assertEqual(enc.choose_displacement(0x1000, 0x03, 0x0F00), ((0x100, 1, 0), None))

    def test_out_of_range(self):
        result, err = enc.choose_displacement(0x5000, 0x03, 0x0000)
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.FORMAT3_RANGE)

    def test_no_base_available(self):
        result, err = enc.choose_displacement(0x1000, 0x03, None)
        self.assertEqual(err.code, enc.FORMAT3_RANGE)


class TestFormat4(unittest.TestCase):
    def test_jsub(self):
        # +JSUB RDREC (RDREC = 1036) -> 4B101036
        flags = dict(n=1, i=1, x=0, b=0, p=0)
        self.assertEqual(enc.encode_format4(0x48, flags, 0x1036), (b"\x4B\x10\x10\x36", None))

    def test_immediate(self):
        # +LDT #4096 -> 75101000
        flags = dict(n=0, i=1, x=0, b=0, p=0)
        self.assertEqual(enc.encode_format4(0x74, flags, 0x1000), (b"\x75\x10\x10\x00", None))

    def test_indexed_high_address(self):
        # x=1 and address 0xFFFFF -> byte 2 = 0x80 | 0x10 | 0x0F = 0x9F
        flags = dict(n=1, i=1, x=1, b=0, p=0)
        self.assertEqual(enc.encode_format4(0x00, flags, 0xFFFFF), (b"\x03\x9F\xFF\xFF", None))

    def test_address_too_big(self):
        flags = dict(n=1, i=1, x=0, b=0, p=0)
        result, err = enc.encode_format4(0x00, flags, 0x100000)
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.BAD_OPERAND)

    def test_rejects_pc_relative_flag(self):
        flags = dict(n=1, i=1, x=0, b=0, p=1)
        result, err = enc.encode_format4(0x00, flags, 0x10)
        self.assertEqual(err.code, enc.BAD_OPERAND)


class TestFormat5And6(unittest.TestCase):
    def test_format5(self):
        self.fail("TODO: needs course spec")

    def test_format6(self):
        self.fail("TODO: needs course spec (incl. FORMAT6_ADDRESS error)")


class TestLiteral(unittest.TestCase):
    def test_literal_char(self):
        # =C'EOF' -> same bytes as BYTE C'EOF'
        self.assertEqual(enc.encode_literal("=C'EOF'"), (b"EOF", None))
    def test_literal_hex(self):
        self.assertEqual(enc.encode_literal("=X'05'"), (b"\x05", None))

    def test_literal_word(self):
        self.assertEqual(enc.encode_literal("=W'5'"), (b"\x00\x00\x05", None))

    def test_literal_no_equals(self):
        result, err = enc.encode_literal("C'EOF'")
        self.assertEqual(err.code, enc.BAD_OPERAND)

class TestEncodeEntryPoint(unittest.TestCase):
    def test_error_has_line_number(self):
        # TODO: bad line should come back with the right line number filled in
        self.fail("TODO")


if __name__ == "__main__":
    unittest.main()