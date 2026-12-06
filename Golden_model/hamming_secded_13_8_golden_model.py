#!/usr/bin/env python3
"""
Hamming SEC-DED (13,8) Golden Model — Systematic Form {data[7:0], parity[4:0]}
Project: VLSI Design Course — EDAC (90 nm CMOS, Cadence Virtuoso)
Member : Phan Anh Khoa (M1 — Architecture, Integration, Verification)

Systematic Codeword Bus Layout cw[12:0] = {data[7:0], parity[4:0]}:
    Bit idx : 12  11  10   9   8   7   6   5  |   4    3   2   1   0
    Signal  : d7  d6  d5  d4  d3  d2  d1  d0  | p_ov  p8  p4  p2  p1
    Syndrome: 12  11  10   9   7   6   5   3  |   0    8   4   2   1

Why this layout is optimal for CMOS schematic routing:
- Data bus cw[12:5] passes straight through Encoder with 0 logic gates (clean bus routing).
- RAW mode slices cw[12:5] directly without bit-shuffling.
- Decoder only needs 8 bit-corrector XOR2 gates on data[7:0] (parity bits are not output).
- Overall parity p_ov uses parallel data-only XOR tree (depth 3 XOR2, no cascade after p1..p8).

Operating Modes (mode[1:0]):
    0b00 (0) : BYPASS    — Direct data_in -> data_out (unprotected baseline, no error injection)
    0b01 (1) : RAW       — Unprotected data_in passes through Error Injection (cw[12:5])
    0b10 (2) : CODEC     — Full Encoder -> Decoder path with Error Injection disabled
    0b11 (3) : PROTECTED — Full Encoder -> Error Injection -> Decoder -> Corrected Output + Flags
"""

from __future__ import annotations
from dataclasses import dataclass
from enum import IntEnum
from typing import Dict, List, Sequence, Tuple


class Mode(IntEnum):
    BYPASS = 0b00
    RAW = 0b01
    CODEC = 0b10
    PROTECTED = 0b11


# Systematic codeword bit labels indexed from LSB cw[0] to MSB cw[12]
CODEWORD_LABELS: Tuple[str, ...] = (
    "p1", "p2", "p4", "p8", "p_ov",
    "d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7",
)
PARITY_POSITIONS: Tuple[int, ...] = (0, 1, 2, 3, 4)          # cw[4:0]  = {p_ov, p8, p4, p2, p1}
DATA_POSITIONS: Tuple[int, ...] = (5, 6, 7, 8, 9, 10, 11, 12)  # cw[12:5] = data[7:0]

# Mapping from 4-bit Hamming syndrome S (s8,s4,s2,s1) to codeword bit index 0..12
SYNDROME_TO_CW_IDX: Dict[int, int] = {
    0: 4,   # p_ov (when s_ov == 1)
    1: 0,   # p1
    2: 1,   # p2
    4: 2,   # p4
    8: 3,   # p8
    3: 5,   # d0
    5: 6,   # d1
    6: 7,   # d2
    7: 8,   # d3
    9: 9,   # d4
    10: 10, # d5
    11: 11, # d6
    12: 12, # d7
}

# Mapping from 4-bit Hamming syndrome S to data bit index 0..7 (for hardware Error Locator)
SYNDROME_TO_DATA_BIT: Dict[int, int] = {
    3: 0,   # 4'b0011 -> d0
    5: 1,   # 4'b0101 -> d1
    6: 2,   # 4'b0110 -> d2
    7: 3,   # 4'b0111 -> d3
    9: 4,   # 4'b1001 -> d4
    10: 5,  # 4'b1010 -> d5
    11: 6,  # 4'b1011 -> d6
    12: 7,  # 4'b1100 -> d7
}

# 5 x 13 Systematic Parity-Check Matrix H over GF(2)
# Columns ordered from cw[0] (p1) to cw[12] (d7):
#   idx:  0   1   2   3   4   5   6   7   8   9  10  11  12
#   bit: p1  p2  p4  p8 p_ov d0  d1  d2  d3  d4  d5  d6  d7
H_MATRIX: Tuple[Tuple[int, ...], ...] = (
    # p1 p2 p4 p8 p_ov | d0 d1 d2 d3 d4 d5 d6 d7
    ( 1, 0, 0, 0,  0,    1, 1, 0, 1, 1, 0, 1, 0),  # s0 (s1): p1 ^ d0^d1^d3^d4^d6
    ( 0, 1, 0, 0,  0,    1, 0, 1, 1, 0, 1, 1, 0),  # s1 (s2): p2 ^ d0^d2^d3^d5^d6
    ( 0, 0, 1, 0,  0,    0, 1, 1, 1, 0, 0, 0, 1),  # s2 (s4): p4 ^ d1^d2^d3^d7
    ( 0, 0, 0, 1,  0,    0, 0, 0, 0, 1, 1, 1, 1),  # s3 (s8): p8 ^ d4^d5^d6^d7
    ( 1, 1, 1, 1,  1,    1, 1, 1, 1, 1, 1, 1, 1),  # s_ov   : XOR of all 13 bits
)


@dataclass(frozen=True)
class DecodeResult:
    rx_codeword: int
    data_out: int
    syndrome: int          # 4-bit Hamming syndrome S = (s3 << 3) | (s2 << 2) | (s1 << 1) | s0
    s_ov: int              # 1-bit overall parity syndrome
    sec_flag: int          # 1 if single-bit error corrected
    ded_flag: int          # 1 if double-bit or out-of-range uncorrectable error detected
    err_flag: int          # 1 if any error detected (sec_flag | ded_flag)
    error_cw_idx: int      # Codeword bit index 0..12 if sec_flag==1, else -1
    status: str            # NO_ERROR, SEC_DATA, SEC_PARITY, SEC_POV, DED, MULTI_BIT_OOR


@dataclass(frozen=True)
class SystemResult:
    mode: Mode
    data_in: int
    err_mask_13b: int
    tx_codeword: int
    rx_codeword: int
    data_out: int
    syndrome: int
    s_ov: int
    sec_flag: int
    ded_flag: int
    err_flag: int
    status: str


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


def encode_bits(data_byte: int) -> List[int]:
    """
    Encode an 8-bit integer (0..255) into a 13-bit systematic codeword:
    cw[12:0] = {d7, d6, d5, d4, d3, d2, d1, d0, p_ov, p8, p4, p2, p1}.
    Returns LSB-first list [p1, p2, p4, p8, p_ov, d0, d1, d2, d3, d4, d5, d6, d7].
    """
    if not (0 <= data_byte <= 0xFF):
        raise ValueError(f"data_byte must be in 0..255, got {data_byte}")

    d0, d1, d2, d3, d4, d5, d6, d7 = int_to_bits(data_byte, 8)

    # Parallel hardware XOR trees (max depth = 3 XOR2 stages)
    p1 = d0 ^ d1 ^ d3 ^ d4 ^ d6
    p2 = d0 ^ d2 ^ d3 ^ d5 ^ d6
    p4 = d1 ^ d2 ^ d3 ^ d7
    p8 = d4 ^ d5 ^ d6 ^ d7
    p_ov = d0 ^ d1 ^ d2 ^ d4 ^ d5 ^ d7  # Parallel simplified form == XOR(p1,p2,p4,p8,d0..d7)

    return [p1, p2, p4, p8, p_ov, d0, d1, d2, d3, d4, d5, d6, d7]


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


def compute_syndrome_matrix(rx_codeword: int) -> Tuple[int, int]:
    """Compute (syndrome_4b, s_ov) via H_MATRIX * rx_codeword^T (mod 2)."""
    cw = int_to_bits(rx_codeword, 13)
    rows = []
    for row in H_MATRIX:
        acc = 0
        for h_val, c_val in zip(row, cw):
            acc ^= (h_val & c_val)
        rows.append(acc)
    s0, s1, s2, s3, s_ov = rows
    syndrome = (s3 << 3) | (s2 << 2) | (s1 << 1) | s0
    return syndrome, s_ov


def decode(rx_codeword: int) -> DecodeResult:
    """
    Decode a 13-bit systematic codeword cw[12:0] = {data[7:0], parity[4:0]}
    using gate-accurate CMOS hardware equations.
    """
    rx_codeword &= 0x1FFF
    cw = int_to_bits(rx_codeword, 13)
    p1, p2, p4, p8, p_ov, d0, d1, d2, d3, d4, d5, d6, d7 = cw

    # 1. Syndrome Generator (balanced XOR2 trees)
    s0 = p1 ^ d0 ^ d1 ^ d3 ^ d4 ^ d6
    s1 = p2 ^ d0 ^ d2 ^ d3 ^ d5 ^ d6
    s2 = p4 ^ d1 ^ d2 ^ d3 ^ d7
    s3 = p8 ^ d4 ^ d5 ^ d6 ^ d7
    s_ov = p1 ^ p2 ^ p4 ^ p8 ^ p_ov ^ d0 ^ d1 ^ d2 ^ d3 ^ d4 ^ d5 ^ d6 ^ d7

    syndrome = (s3 << 3) | (s2 << 2) | (s1 << 1) | s0

    # Cross-check against matrix multiplication H * r^T
    mat_s, mat_ov = compute_syndrome_matrix(rx_codeword)
    assert (syndrome, s_ov) == (mat_s, mat_ov), "Syndrome mismatch with H matrix!"

    # 2. Compact CMOS Flag Logic
    s_nz = int(syndrome != 0)                            # s3 | s2 | s1 | s0
    s_oor = int((s3 & s2 & (s1 | s0)) == 1)              # S in {13, 14, 15}
    sec_flag = int(s_ov == 1 and s_oor == 0)             # s_ov & ~s_oor
    ded_flag = int((s_ov == 0 and s_nz == 1) or (s_ov == 1 and s_oor == 1))
    err_flag = int(s_ov == 1 or s_nz == 1)               # s_ov | s_nz

    # 3. Error Locator & Data Bit Corrector (8 XOR2 gates on data[7:0] only)
    rx_data_bits = [d0, d1, d2, d3, d4, d5, d6, d7]
    corr_data_bits = list(rx_data_bits)
    error_cw_idx = -1

    if sec_flag == 1:
        error_cw_idx = SYNDROME_TO_CW_IDX[syndrome]
        if syndrome in SYNDROME_TO_DATA_BIT:
            d_bit = SYNDROME_TO_DATA_BIT[syndrome]
            corr_data_bits[d_bit] ^= 1
            status = "SEC_DATA"
        elif syndrome == 0:
            status = "SEC_POV"
        else:
            status = "SEC_PARITY"
    elif ded_flag == 1:
        status = "MULTI_BIT_OOR" if s_oor == 1 else "DED"
    else:
        status = "NO_ERROR"

    data_out = bits_to_int(corr_data_bits)

    return DecodeResult(
        rx_codeword=rx_codeword,
        data_out=data_out,
        syndrome=syndrome,
        s_ov=s_ov,
        sec_flag=sec_flag,
        ded_flag=ded_flag,
        err_flag=err_flag,
        error_cw_idx=error_cw_idx,
        status=status,
    )


def run_system(data_in: int, mode: Mode, err_mask_13b: int = 0) -> SystemResult:
    """
    Top-level system golden model: Encoder -> Error Injection -> Decoder -> Mode MUX.
    In RAW mode, err_mask_13b[12:5] directly flips data_in[7:0] without correction.
    """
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
            s_ov=0,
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
            s_ov=0,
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
            s_ov=dec.s_ov,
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
        s_ov=dec.s_ov,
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
    for data in range(256):
        res = run_system(data, Mode.PROTECTED, 0)
        assert res.data_out == data and res.syndrome == 0 and res.s_ov == 0
        assert res.sec_flag == 0 and res.ded_flag == 0

    for data in range(256):
        for pos in range(13):
            res = run_system(data, Mode.PROTECTED, 1 << pos)
            assert res.data_out == data, f"1-bit fail: data={data:#04x}, pos={pos}"
            assert res.sec_flag == 1 and res.ded_flag == 0

    for data in range(256):
        for i in range(13):
            for j in range(i + 1, 13):
                res = run_system(data, Mode.PROTECTED, (1 << i) | (1 << j))
                assert res.sec_flag == 0 and res.ded_flag == 1, (
                    f"2-bit fail: data={data:#04x}, pos=({i},{j})"
                )


if __name__ == "__main__":
    verify_exhaustive_sec_ded()
    print("[PASS] Exhaustive verification passed (Systematic {data[7:0], parity[4:0]}):")
    print("  - 256/256 zero-error codewords satisfy H * cw^T = 0 (mod 2)")
    print("  - 3,328/3,328 single-bit errors corrected (100.00%)")
    print("  - 19,968/19,968 double-bit errors detected (100.00%)")