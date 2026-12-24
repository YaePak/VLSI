#!/usr/bin/env python3
"""Hsiao SEC-DED (13,8) logic reference for Hamming Lab.

Bus (MSB first): D7..D0 P4..P0. Print syndrome with format(s, "05b")
to read S0..S4 from left to right. Only data bits are corrected.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import IntEnum
from typing import List, Sequence, Tuple


class Mode(IntEnum):
    BYPASS = 0b00
    RAW = 0b01
    CODEC = 0b10
    PROTECTED = 0b11


# Columns indexed by cw[0]..cw[12]. Each literal reads S0..S4.
CODEWORD_LABELS = tuple("P" + str(i) for i in range(5)) + tuple("D" + str(i) for i in range(8))
PARITY_POSITIONS = tuple(range(5))
DATA_POSITIONS = tuple(range(5, 13))
COLUMNS = (
    0b10000, 0b01000, 0b00100, 0b00010, 0b00001,
    0b11100, 0b11010, 0b10110, 0b01110,
    0b10101, 0b10011, 0b01101, 0b01011,
)
H_MATRIX = tuple(tuple((col >> shift) & 1 for col in COLUMNS) for shift in range(4, -1, -1))
SYNDROME_TO_CW_IDX = {s: i for i, s in enumerate(COLUMNS)}


@dataclass(frozen=True)
class DecodeResult:
    rx_codeword: int
    data_out: int
    syndrome: int
    any_err: int
    odd_err: int
    sec_flag: int
    ded_flag: int
    error_cw_idx: int
    correction_mask: int
    status: str

    @property
    def err_flag(self) -> int:
        return self.any_err


@dataclass(frozen=True)
class SystemResult:
    mode: Mode
    data_in: int
    err_mask_13b: int
    tx_codeword: int
    rx_codeword: int
    data_out: int
    syndrome: int
    odd_err: int
    sec_flag: int
    ded_flag: int
    err_flag: int
    status: str

    @property
    def any_err(self) -> int:
        return self.err_flag


def int_to_bits(val: int, width: int) -> List[int]:
    """Convert integer to LSB-first bit list [b0, b1, ..., b_{width-1}]."""
    return [(val >> i) & 1 for i in range(width)]


def bits_to_int(bits: Sequence[int]) -> int:
    """Convert LSB-first bit list [b0, b1, ...] to integer."""
    val = 0
    for i, b in enumerate(bits):
        val |= (b & 1) << i
    return val


def format_bits_msb_first(val: int, width: int) -> str:
    """Format integer as MSB-first binary string (e.g. cw[12]..cw[0] or d[7]..d[0])."""
    return format(val & ((1 << width) - 1), f"0{width}b")


def _shared(d):
    return d[0] ^ d[1], d[2] ^ d[3], d[4] ^ d[5], d[6] ^ d[7]


def encode_bits(data_byte: int) -> List[int]:
    """Return P0..P4, D0..D7 in LSB-first order. 15 XOR2, depth 3."""
    if not 0 <= data_byte <= 255:
        raise ValueError("Expected an unsigned byte")
    d = int_to_bits(data_byte, 8)
    t01, t23, t45, t67 = _shared(d)
    p0 = (t01 ^ t45) ^ d[2]
    p1 = (t01 ^ t67) ^ d[3]
    p2 = (t23 ^ d[0]) ^ (d[4] ^ d[6])
    p3 = (t23 ^ d[1]) ^ (d[5] ^ d[7])
    p4 = t45 ^ t67
    return [p0, p1, p2, p3, p4] + d


def encode(data_byte: int) -> int:
    """Encode 8-bit data into packed 13-bit integer {data[7:0], parity[4:0]}."""
    return bits_to_int(encode_bits(data_byte))


def extract_data(codeword: int) -> int:
    """Extract 8-bit data directly from cw[12:5] (simple right-shift by 5)."""
    return (codeword >> 5) & 0xFF


def inject_error(codeword: int, err_mask_13b: int) -> int:
    """Apply 13-bit XOR error mask to codeword."""
    return (codeword ^ err_mask_13b) & 0x1FFF


def make_error_mask(positions: Sequence[int]) -> int:
    """Build a 13-bit error mask from codeword bit indices in 0..12."""
    mask = 0
    for pos in positions:
        if not (0 <= pos <= 12):
            raise ValueError(f"Error bit position must be in 0..12, got {pos}")
        mask ^= (1 << pos)
    return mask


def parity_group(code: str) -> List[int]:
    """Find all bytes with the specified P4..P0 parity string."""
    if len(code) != 5 or set(code) - {"0", "1"}:
        raise ValueError("Expected five binary digits P4..P0")
    parity = int(code, 2)
    return [d for d in range(256) if encode(d) & 31 == parity]


def compute_syndrome_matrix(rx_codeword: int) -> int:
    """Compute H times the received vector over GF(2), S0 in bit 4."""
    bits = int_to_bits(rx_codeword, 13)
    value = 0
    for row in H_MATRIX:
        value = (value << 1) | (sum(a & b for a, b in zip(row, bits)) % 2)
    return value


def decode(rx_codeword: int) -> DecodeResult:
    """Evaluate the three decoder blocks without access to the transmitted byte."""
    rx = rx_codeword & 0x1FFF
    p = int_to_bits(rx, 5)
    d = int_to_bits(rx >> 5, 8)
    # 20 XOR2. Merge incoming parity at level two to keep three levels.
    t01, t23, t45, t67 = _shared(d)
    s0 = (t01 ^ t45) ^ (d[2] ^ p[0])
    s1 = (t01 ^ t67) ^ (d[3] ^ p[1])
    s2 = (t23 ^ d[0]) ^ ((d[4] ^ d[6]) ^ p[2])
    s3 = (t23 ^ d[1]) ^ ((d[5] ^ d[7]) ^ p[3])
    s4 = (t45 ^ p[4]) ^ t67
    syndrome = bits_to_int([s4, s3, s2, s1, s0])

    any_err = ((s0 | s1) | (s2 | s3)) | s4
    odd_err = ((s0 ^ s1) ^ (s2 ^ s3)) ^ s4
    sec = odd_err
    ded = any_err & (1 ^ odd_err)

    # Eight exact five-bit comparisons implement the AND5 minterms.
    correction = bits_to_int([int(syndrome == COLUMNS[i]) for i in DATA_POSITIONS])
    out = extract_data(rx) ^ correction
    location = SYNDROME_TO_CW_IDX.get(syndrome, -1)
    if not any_err:
        status = "NO_ERROR"
    elif ded:
        status = "DED"
    elif correction:
        status = "SEC_DATA"
    elif location >= 0:
        status = "SEC_PARITY"
    else:
        # Three unused odd syndromes raise SEC but select no bit.
        status = "SEC_UNMAPPED"
    return DecodeResult(rx, out, syndrome, any_err, odd_err, sec, ded,
                        location, correction, status)


def run_system(data_in: int, mode: Mode, err_mask_13b: int = 0) -> SystemResult:
    """
    Top-level system golden model: Encoder -> Error Injection -> Decoder -> Mode MUX.
    In RAW mode, err_mask_13b[12:5] directly flips data_in[7:0] without correction.
    """
    mode = Mode(mode)
    data_in &= 0xFF
    err_mask_13b &= 0x1FFF
    tx_cw = encode(data_in)

    if mode == Mode.BYPASS:
        return SystemResult(
            mode=mode,
            data_in=data_in,
            err_mask_13b=err_mask_13b,
            tx_codeword=tx_cw,
            rx_codeword=tx_cw,
            data_out=data_in,
            syndrome=0,
            odd_err=0,
            sec_flag=0,
            ded_flag=0,
            err_flag=0,
            status="BYPASS",
        )

    if mode == Mode.RAW:
        rx_cw = inject_error(tx_cw, err_mask_13b)
        raw_data_out = extract_data(rx_cw)
        return SystemResult(
            mode=mode,
            data_in=data_in,
            err_mask_13b=err_mask_13b,
            tx_codeword=tx_cw,
            rx_codeword=rx_cw,
            data_out=raw_data_out,
            syndrome=0,
            odd_err=0,
            sec_flag=0,
            ded_flag=0,
            err_flag=0,
            status="RAW_CORRUPTED" if raw_data_out != data_in else "RAW_CLEAN",
        )

    if mode == Mode.CODEC:
        dec = decode(tx_cw)
        return SystemResult(
            mode=mode,
            data_in=data_in,
            err_mask_13b=0,
            tx_codeword=tx_cw,
            rx_codeword=tx_cw,
            data_out=dec.data_out,
            syndrome=dec.syndrome,
            odd_err=dec.odd_err,
            sec_flag=dec.sec_flag,
            ded_flag=dec.ded_flag,
            err_flag=dec.err_flag,
            status="CODEC_OK" if dec.data_out == data_in else "CODEC_FAIL",
        )

    # Mode.PROTECTED
    rx_cw = inject_error(tx_cw, err_mask_13b)
    dec = decode(rx_cw)
    return SystemResult(
        mode=mode,
        data_in=data_in,
        err_mask_13b=err_mask_13b,
        tx_codeword=tx_cw,
        rx_codeword=rx_cw,
        data_out=dec.data_out,
        syndrome=dec.syndrome,
        odd_err=dec.odd_err,
        sec_flag=dec.sec_flag,
        ded_flag=dec.ded_flag,
        err_flag=dec.err_flag,
        status=dec.status,
    )


def verify_exhaustive_sec_ded() -> None:
    """
    Exhaustively verify:
    1. H * cw^T == 0 for all 256 possible 8-bit inputs.
    2. 100% correction for all 256 * 13 = 3,328 single-bit errors.
    3. 100% detection for all 256 * C(13,2) = 19,968 double-bit errors.
    """
    if not __debug__:
        raise RuntimeError("Run verification without -O")
    for data in range(256):
        res = run_system(data, Mode.PROTECTED, 0)
        assert compute_syndrome_matrix(res.tx_codeword) == 0
        assert res.data_out == data and res.syndrome == 0 and res.odd_err == 0
        assert res.sec_flag == 0 and res.ded_flag == 0

    for data in range(256):
        for pos in range(13):
            res = run_system(data, Mode.PROTECTED, 1 << pos)
            assert res.data_out == data, f"1-bit fail: data={data:#04x}, pos={pos}"
            assert decode(res.rx_codeword).error_cw_idx == pos
            assert res.sec_flag == 1 and res.ded_flag == 0

    for data in range(256):
        for i in range(13):
            for j in range(i + 1, 13):
                res = run_system(data, Mode.PROTECTED, (1 << i) | (1 << j))
                assert res.data_out == extract_data(res.rx_codeword)
                assert res.sec_flag == 0 and res.ded_flag == 1, (
                    f"2-bit fail: data={data:#04x}, pos=({i},{j})"
                )


if __name__ == "__main__":
    verify_exhaustive_sec_ded()
    print("PASS: 256 clean, 3328 single-bit and 19968 double-bit cases")
    print("P4..P0 = 00000:", " ".join(f"{d:08b}" for d in parity_group("00000")))
