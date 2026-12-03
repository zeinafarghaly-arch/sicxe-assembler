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

    def test_range_error(self):
        # TODO: assert FORMAT3_RANGE when neither PC nor base relative fits
        self.fail("TODO")


class TestChooseDisplacement(unittest.TestCase):
    def test_pc_relative(self):
        # TODO: target close to pc -> PC-relative
        self.fail("TODO")

    def test_base_relative(self):
        # TODO: target out of PC range but within base range -> base-relative
        self.fail("TODO")


class TestFormat4(unittest.TestCase):
    def test_extended(self):
        # TODO: +LDA with address -> 4 bytes, e=1
        self.fail("TODO")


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