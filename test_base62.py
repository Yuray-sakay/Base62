import unittest

from base62 import decode, decode_bytes, encode, encode_bytes


class Base62Tests(unittest.TestCase):
    def test_vectors(self):
        for number, value in [(0, "0"), (10, "A"), (36, "a"), (61, "z"),
                              (62, "10"), (3844, "100"), (2**300, encode(2**300))]:
            self.assertEqual(encode(number), value)
            self.assertEqual(decode(value), number)

    def test_bytes(self):
        self.assertEqual(encode_bytes(b"\0A"), "013")
        for data in [b"", b"\0\0", bytes(range(256)), "Žilina 🌍".encode()]:
            self.assertEqual(decode_bytes(encode_bytes(data)), data)

    def test_invalid(self):
        self.assertRaises(ValueError, encode, -1)
        for value in ["", "a!", " 1", "é"]:
            self.assertRaises(ValueError, decode, value)
