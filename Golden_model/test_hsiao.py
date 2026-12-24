"""Regression tests for the Hsiao model. Run with unittest discovery."""
import unittest
from itertools import combinations

import hsiao_secded_13_8_golden_model as gm


class TestHsiao(unittest.TestCase):
    def test_all_received_words(self):
        for rx in range(8192):
            r = gm.decode(rx)
            s = gm.compute_syndrome_matrix(rx)
            self.assertEqual(r.syndrome, s)
            self.assertEqual(r.sec_flag, bin(s).count("1") % 2)
            self.assertEqual(r.ded_flag, int(bool(s) and not r.sec_flag))
            self.assertEqual(r.err_flag, int(s != 0))
            self.assertEqual(r.data_out, (rx >> 5) ^ r.correction_mask)
            if s in (0b00111, 0b11001, 0b11111):
                self.assertEqual((r.status, r.error_cw_idx, r.correction_mask),
                                 ("SEC_UNMAPPED", -1, 0))

    def test_groups(self):
        self.assertEqual(gm.parity_group("00000"), [0, 51, 92, 111, 159, 172, 195, 240])
        seen = []
        for p in range(32):
            group = gm.parity_group(f"{p:05b}")
            self.assertEqual(len(group), 8)
            for d in group:
                self.assertEqual(gm.encode(d), (d << 5) | p)
            seen.extend(group)
        self.assertEqual(sorted(seen), list(range(256)))

    def test_modes_and_bit_order(self):
        self.assertEqual(gm.encode(0xB5), 0b1011010111100)
        mask = 1 << 7  # D2
        for mode, expected in zip(gm.Mode, [0xB5, 0xB1, 0xB5, 0xB5]):
            r = gm.run_system(0xB5, mode, mask)
            self.assertEqual(r.data_out, expected)
            self.assertEqual(r.syndrome, 0b10110 if mode == gm.Mode.PROTECTED else 0)

    def test_beyond_guarantee(self):
        def errors(n):
            for positions in combinations(range(13), n):
                yield gm.decode(gm.encode(0) ^ gm.make_error_mask(positions))
        triples = list(errors(3))
        self.assertEqual(sum(r.sec_flag for r in triples), 286)
        self.assertEqual(sum(r.data_out != 0 for r in triples), 284)
        self.assertEqual(sum(not r.err_flag and r.data_out != 0 for r in errors(4)), 55)


if __name__ == "__main__":
    unittest.main()
