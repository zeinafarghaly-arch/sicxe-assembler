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

class TestChooseDisplacement(unittest.TestCase):
    def test_pc_relative(self):
        self.assertEqual(enc.choose_displacement(0x30, 0x03), ((0x2D, 0, 1), None))

    def test_negative(self):
        self.assertEqual(enc.choose_displacement(0x00, 0x03), ((-3, 0, 1), None))

    def test_out_of_range(self):
        result, err = enc.choose_displacement(0x1000, 0x03)
        self.assertIsNone(result)
        self.assertEqual(err.code, enc.FORMAT3_RANGE)


class TestFormat5And6(unittest.TestCase):
    def test_addk(self):
        self.assertEqual(enc.encode_format5(0xF8, 1, 5), (b"\xF8\x10\x05", None))

    def test_format5_bad_register(self):
        result, err = enc.encode_format5(0xF8, 6, 5)  # F is not allowed
        self.assertEqual(err.code, enc.BAD_REGISTER)

    def test_format5_bad_constant(self):
        result, err = enc.encode_format5(0xF9, 1, 256)
        self.assertEqual(err.code, enc.BAD_CONSTANT)

    def test_format6(self):
        self.assertEqual(enc.encode_format6(0x00, 0x1000), (b"\x00\x10\x00", None))

    def test_format6_address_too_big(self):
        result, err = enc.encode_format6(0x00, 0x10000)
        self.assertEqual(err.code, enc.FORMAT6_ADDRESS)


class TestEncodeEntryPoint(unittest.TestCase):
    def setUp(self):
        self.ctx = enc.SimpleContext(symbols={
            "RETADR": 0x30, "RDREC": 0x1036, "BUFFER": 0x36, "FAR": 0x1000,
            "RESULT": 0x1000, "HIGH": 0x10000, "=C'EOF'": 0x20})

    def line(self, op, operand="", prefix="", number=1):
        return enc.Line(number=number, operation=op, operand=operand, prefix=prefix)

    def enc(self, op, operand="", prefix="", locctr=0, number=1):
        return enc.encode(self.line(op, operand, prefix, number), locctr, self.ctx)

    def test_immediate(self):
        item, err = self.enc("LDA", "#3")
        self.assertEqual(item.bytes, bytes.fromhex("010003"))
        self.assertFalse(item.relocatable)

    def test_clear_x(self):
        item, err = self.enc("CLEAR", "X")
        self.assertEqual(item.bytes, bytes.fromhex("B410"))

    def test_addr(self):
        item, err = self.enc("ADDR", "S,A")
        self.assertEqual(item.bytes, bytes.fromhex("9040"))

    def test_pc_relative(self):
        item, err = self.enc("STL", "RETADR")
        self.assertEqual(item.bytes, bytes.fromhex("17202D"))
        self.assertFalse(item.relocatable)

    def test_indexed(self):
        item, err = self.enc("STCH", "BUFFER,X")
        self.assertEqual(item.bytes, bytes.fromhex("57A033"))

    def test_format3_out_of_range(self):
        item, err = self.enc("LDA", "FAR")
        self.assertIsNone(item)
        self.assertEqual(err.code, enc.FORMAT3_RANGE)

    def test_format4_defined(self):
        item, err = self.enc("JSUB", "RDREC", prefix="+")
        self.assertEqual(item.bytes, bytes.fromhex("4B101036"))
        self.assertTrue(item.relocatable)
        self.assertEqual(item.mask, 0x01F)

    def test_format4_forward_reference(self):
        item, err = self.enc("JSUB", "LATER", prefix="+")
        self.assertEqual(item.bytes, bytes.fromhex("4B100000"))
        self.assertTrue(item.needs_correction)
        self.assertFalse(item.relocatable)

    def test_format4_immediate_constant(self):
        item, err = self.enc("LDT", "#1000", prefix="+")
        self.assertFalse(item.relocatable)

    def test_format5(self):
        item, err = self.enc("ADDK", "X,5")
        self.assertEqual(item.bytes, bytes.fromhex("F81005"))
        item, err = self.enc("SUBK", "T,255")
        self.assertEqual(item.bytes, bytes.fromhex("F950FF"))

    def test_format5_errors(self):
        item, err = self.enc("ADDK", "F,5")
        self.assertEqual(err.code, enc.BAD_REGISTER)
        item, err = self.enc("ADDK", "X,256")
        self.assertEqual(err.code, enc.BAD_CONSTANT)
        item, err = self.enc("ADDK", "X,5", prefix="+")
        self.assertEqual(err.code, enc.BAD_PREFIX)

    def test_format6(self):
        item, err = self.enc("LDA", "RESULT", prefix="&")
        self.assertEqual(item.bytes, bytes.fromhex("001000"))
        self.assertTrue(item.relocatable)
        self.assertEqual(item.mask, 0x00F)

    def test_format6_forward_reference(self):
        item, err = self.enc("LDA", "LATER", prefix="&")
        self.assertEqual(item.bytes, bytes.fromhex("000000"))
        self.assertTrue(item.needs_correction)

    def test_format6_errors(self):
        item, err = self.enc("LDA", "HIGH", prefix="&")
        self.assertEqual(err.code, enc.FORMAT6_ADDRESS)
        for operand in ("RESULT,X", "#RESULT", "@RESULT"):
            item, err = self.enc("LDA", operand, prefix="&")
            self.assertEqual(err.code, enc.BAD_OPERAND)

    def test_rsub(self):
        item, err = self.enc("RSUB")
        self.assertEqual(item.bytes, bytes.fromhex("4F0000"))

    def test_forward_reference_format3(self):
        item, err = self.enc("STA", "LATER")
        self.assertEqual(item.bytes, bytes.fromhex("0F2000"))
        self.assertTrue(item.needs_correction)
        self.assertFalse(item.relocatable)

    def test_literal_first_use_and_after_pool(self):
        self.ctx.symbols.pop("=C'EOF'")
        item, err = self.enc("LDA", "=C'EOF'")
        self.assertEqual(item.bytes, bytes.fromhex("032000"))
        self.assertTrue(item.needs_correction)
        self.ctx.symbols["=C'EOF'"] = 0x20  # pool placed
        item, err = self.enc("LDA", "=C'EOF'")
        self.assertEqual(item.bytes, bytes.fromhex("03201D"))

    def test_word(self):
        item, err = self.enc("WORD", "5")
        self.assertEqual(item.bytes, bytes.fromhex("000005"))
        self.assertFalse(item.relocatable)

    def test_word_label(self):
        item, err = self.enc("WORD", "RETADR")
        self.assertEqual(item.bytes, bytes.fromhex("000030"))
        self.assertEqual(item.mask, 0x03F)
        item, err = self.enc("WORD", "LATER")
        self.assertEqual(item.bytes, bytes.fromhex("000000"))
        self.assertTrue(item.needs_correction)

    def test_byte(self):
        item, err = self.enc("BYTE", "X'F1'")
        self.assertEqual(item.bytes, bytes.fromhex("F1"))

    def test_error_has_line_number(self):
        item, err = self.enc("CLEAR", "Q", number=42)
        self.assertIsNone(item)
        self.assertEqual(err.code, enc.BAD_REGISTER)
        self.assertEqual(err.line_number, 42)

    def test_unknown_instruction(self):
        item, err = self.enc("FOO", "X")
        self.assertEqual(err.code, enc.UNKNOWN_INSTRUCTION)

    def test_bad_prefix(self):
        item, err = self.enc("LDA", "#3", prefix="$")
        self.assertEqual(err.code, enc.BAD_PREFIX)

    def test_plus_on_format2(self):
        item, err = self.enc("CLEAR", "X", prefix="+")
        self.assertEqual(err.code, enc.BAD_PREFIX)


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




if __name__ == "__main__":
    unittest.main()