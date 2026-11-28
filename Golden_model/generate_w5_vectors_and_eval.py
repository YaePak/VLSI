#!/usr/bin/env python3
"""
W5 Verification Suite: 8-Scenario Test Vector Generator & Theoretical Table C Evaluator
Systematic Layout: cw[12:0] = {data[7:0], parity[4:0]} = {d7..d0, p_ov, p8, p4, p2, p1}
Member: Phan Anh Khoa (M1 — Architecture, Integration, Verification)

Generates:
1. w5_test_vectors_8_scenarios.csv  — Complete golden reference table for all 8 scenarios.
2. w5_cadence_stimuli.vec           — Cadence Spectre digital vector file (valid Spectre radix/io).
3. Console summary of exhaustive Table C error coverage (0/1/2/3-bit + RAW vs. PROTECTED).
"""

from __future__ import annotations
import csv
from itertools import combinations
from pathlib import Path
from typing import Dict, List, Tuple

from Golden_model.hamming_secded_13_8_golden_model import (
    CODEWORD_LABELS,
    DATA_POSITIONS,
    PARITY_POSITIONS,
    Mode,
    format_bits_msb_first,
    make_error_mask,
    run_system,
)


def build_8_scenarios() -> List[Tuple[str, Mode, int, Tuple[int, ...], str]]:
    """
    Build the 8 functional verification scenarios for systematic cw[12:0] = {d7..d0, p_ov, p8, p4, p2, p1}.
    Bit indices: p1=0, p2=1, p4=2, p8=3, p_ov=4, d0=5, d1=6, d2=7, d3=8, d4=9, d5=10, d6=11, d7=12.
    """
    vectors: List[Tuple[str, Mode, int, Tuple[int, ...], str]] = []

    # Scenario 1: BYPASS mode (baseline pass-through, error mask ignored)
    for data, err_pos in [
        (0x00, ()),
        (0xFF, ()),
        (0xAA, (5,)),
        (0x55, (6, 9)),
        (0x0F, (4, 7, 12)),
        (0xF0, ()),
    ]:
        vectors.append(("S1_BYPASS", Mode.BYPASS, data, err_pos, "Direct bypass baseline"))

    # Scenario 2: CODEC mode (Encoder -> Decoder with Error Injection disabled)
    for data in [0x00, 0xFF, 0xAA, 0x55, 0x3C, 0xC3, 0x96, 0x69]:
        vectors.append(("S2_CODEC", Mode.CODEC, data, (), "Clean encode-decode round-trip"))

    # Scenario 3: PROTECTED mode — 1-bit Error Injection on all 8 data bits (d0..d7 = cw[5..12])
    sample_data_s3 = [0xA5, 0x5A, 0x3C, 0xC3, 0xF0, 0x0F, 0x99, 0x66]
    for idx, pos in enumerate(DATA_POSITIONS):
        vectors.append((
            "S3_SEC_DATA",
            Mode.PROTECTED,
            sample_data_s3[idx],
            (pos,),
            f"1-bit error on {CODEWORD_LABELS[pos]} (cw[{pos}])",
        ))

    # Scenario 4: PROTECTED mode — 1-bit Error Injection on all 5 parity bits (p1..p_ov = cw[0..4])
    sample_data_s4 = [0xA5, 0x5A, 0x3C, 0xF0, 0x69]
    for idx, pos in enumerate(PARITY_POSITIONS):
        vectors.append((
            "S4_SEC_PARITY",
            Mode.PROTECTED,
            sample_data_s4[idx],
            (pos,),
            f"1-bit error on {CODEWORD_LABELS[pos]} (cw[{pos}])",
        ))

    # Scenario 5: PROTECTED mode — 2-bit Error Injection (DED across data/parity mixes)
    for data, pair, note in [
        (0xA5, (5, 6), "2-bit data+data (d0, d1)"),
        (0x5A, (7, 12), "2-bit data+data (d2, d7)"),
        (0x3C, (5, 0), "2-bit data+parity (d0, p1)"),
        (0xC3, (10, 3), "2-bit data+parity (d5, p8)"),
        (0xF0, (4, 8), "2-bit p_ov+data (p_ov, d3)"),
        (0x0F, (4, 2), "2-bit p_ov+parity (p_ov, p4)"),
        (0x99, (0, 1), "2-bit parity+parity (p1, p2)"),
        (0x66, (2, 3), "2-bit parity+parity (p4, p8)"),
    ]:
        vectors.append(("S5_DED_2BIT", Mode.PROTECTED, data, pair, note))

    # Scenario 6: PROTECTED mode — 3-bit Error Injection (limitation characterization)
    # Syndromes of individual bits: d0=3, d1=5, d2=6, d3=7, d4=9, d7=12, p1=1, p2=2, p4=4, p8=8
    for data, triple, note in [
        (0xA5, (5, 6, 7), "3-bit (d0,d1,d2) -> S=3^5^6=0 (aliases p_ov, data wrong)"),
        (0x5A, (5, 6, 8), "3-bit (d0,d1,d3) -> S=3^5^7=1 (aliases p1, data wrong)"),
        (0x3C, (5, 7, 9), "3-bit (d0,d2,d4) -> S=3^6^9=12 (miscorrects d7, 4 bits wrong)"),
        (0xC3, (0, 2, 3), "3-bit (p1,p4,p8) -> S=1^4^8=13 (OOR syndrome 13, detected)"),
        (0xF0, (1, 2, 3), "3-bit (p2,p4,p8) -> S=2^4^8=14 (OOR syndrome 14, detected)"),
        (0x0F, (5, 2, 3), "3-bit (d0,p4,p8) -> S=3^4^8=15 (OOR syndrome 15, detected)"),
    ]:
        vectors.append(("S6_ERR_3BIT", Mode.PROTECTED, data, triple, note))

    # Scenario 7: RAW vs. PROTECTED comparison under identical 1-bit data errors
    for data, pos in [(0xA5, 5), (0x5A, 8), (0x3C, 9), (0xC3, 12)]:
        vectors.append((
            "S7_RAW_VS_PROT",
            Mode.RAW,
            data,
            (pos,),
            f"RAW with 1-bit error on {CODEWORD_LABELS[pos]} (cw[{pos}])",
        ))
        vectors.append((
            "S7_RAW_VS_PROT",
            Mode.PROTECTED,
            data,
            (pos,),
            f"PROTECTED with 1-bit error on {CODEWORD_LABELS[pos]} (cw[{pos}])",
        ))

    # Scenario 8: Dynamic mode switching & worst-case switching activity transitions
    for mode, data, err_pos, note in [
        (Mode.BYPASS, 0x00, (), "Transition start: all-0 BYPASS"),
        (Mode.PROTECTED, 0xFF, (12,), "All-0 -> All-1 + 1-bit error d7"),
        (Mode.PROTECTED, 0x00, (5, 12), "All-1 -> All-0 + 2-bit error (d0, d7)"),
        (Mode.RAW, 0xAA, (6,), "Switch to RAW 0xAA + 1-bit error d1"),
        (Mode.CODEC, 0x55, (), "Switch to CODEC 0x55 clean"),
        (Mode.PROTECTED, 0xAA, (4,), "Switch to PROTECTED 0xAA + p_ov error"),
    ]:
        vectors.append(("S8_TRANSITIONS", mode, data, err_pos, note))

    return vectors


def export_csv(
    vectors: List[Tuple[str, Mode, int, Tuple[int, ...], str]],
    csv_path: Path,
) -> List[Dict[str, object]]:
    """Run Golden Model on all 8 scenarios and export to CSV."""
    rows: List[Dict[str, object]] = []
    fieldnames = [
        "vec_id",
        "scenario",
        "mode_name",
        "mode_bin",
        "data_in_hex",
        "data_in_bin",
        "err_bits",
        "err_mask_13b",
        "tx_cw_13b",
        "rx_cw_13b",
        "syndrome_4b",
        "s_ov",
        "data_out_hex",
        "data_out_bin",
        "sec_flag",
        "ded_flag",
        "err_flag",
        "data_match",
        "status",
        "note",
    ]

    for idx, (scenario, mode, data_in, err_pos, note) in enumerate(vectors, start=1):
        mask = make_error_mask(err_pos)
        res = run_system(data_in, mode, mask)
        err_label = ",".join(f"cw[{p}]({CODEWORD_LABELS[p]})" for p in err_pos) if err_pos else "none"
        row = {
            "vec_id": idx,
            "scenario": scenario,
            "mode_name": mode.name,
            "mode_bin": format_bits_msb_first(int(mode), 2),
            "data_in_hex": f"0x{res.data_in:02X}",
            "data_in_bin": format_bits_msb_first(res.data_in, 8),
            "err_bits": err_label,
            "err_mask_13b": format_bits_msb_first(res.err_mask_13b, 13),
            "tx_cw_13b": format_bits_msb_first(res.tx_codeword, 13),
            "rx_cw_13b": format_bits_msb_first(res.rx_codeword, 13),
            "syndrome_4b": format_bits_msb_first(res.syndrome, 4),
            "s_ov": res.s_ov,
            "data_out_hex": f"0x{res.data_out:02X}",
            "data_out_bin": format_bits_msb_first(res.data_out, 8),
            "sec_flag": res.sec_flag,
            "ded_flag": res.ded_flag,
            "err_flag": res.err_flag,
            "data_match": int(res.data_out == res.data_in),
            "status": res.status,
            "note": note,
        }
        rows.append(row)

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return rows


def export_cadence_vec(
    rows: List[Dict[str, object]],
    vec_path: Path,
    period_ns: float = 10.0,
    vdd_v: float = 1.0,
) -> None:
    """
    Export Cadence Spectre Digital Vector (.vec) stimulus & expected output check file.
    Bus order: err_mask<[12:0]> = {err_data[7:0], err_parity[4:0]}.
    """
    lines = [
        "; ===========================================================================",
        "; Cadence Spectre Digital Vector File — Hamming SEC-DED (13,8) Systematic",
        "; Codeword Bus: cw<[12:0]> = {data<[7:0]>, p_ov, p8, p4, p2, p1}",
        "; Generated by Python Golden Model (W5 Deliverable — Khoa M1)",
        f"; Supply assumptions: VDD = {vdd_v:.2f} V (90 nm CMOS), Period = {period_ns:.1f} ns",
        "; Inputs : mode<[1:0]>, data_in<[7:0]>, err_mask<[12:0]>",
        "; Outputs: data_out<[7:0]>, sec_flag, ded_flag, err_flag",
        "; ===========================================================================",
        "radix 11 11111111 1111111111111 11111111 1 1 1",
        "io    ii iiiiiiii iiiiiiiiiiiii oooooooo o o o",
        "vname mode<[1:0]> data_in<[7:0]> err_mask<[12:0]> data_out<[7:0]> sec_flag ded_flag err_flag",
        "tunit ns",
        f"period {period_ns:.1f}",
        f"vih {vdd_v:.2f}",
        "vil 0.00",
        "trise 0.05",
        "tfall 0.05",
        f"voh {0.7 * vdd_v:.2f}",
        f"vol {0.3 * vdd_v:.2f}",
        "",
        "; mode data_in  err_mask(d7..d0,p) | exp_out  sec ded err  ; scenario & note",
    ]

    for r in rows:
        lines.append(
            f"{r['mode_bin']} {r['data_in_bin']} {r['err_mask_13b']} "
            f"{r['data_out_bin']} {r['sec_flag']} {r['ded_flag']} {r['err_flag']}  "
            f"; V{int(r['vec_id']):02d} {r['scenario']} ({r['status']})"
        )

    vec_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def evaluate_table_c_exhaustive() -> Dict[str, Dict[str, float]]:
    """
    Compute exact theoretical Table C error coverage statistics over all 256 data bytes
    for 1-bit, 2-bit, and 3-bit errors, plus RAW vs. PROTECTED on 1-bit data errors.
    """
    stats: Dict[str, Dict[str, float]] = {}

    total_1b = 256 * 13
    corr_1b = 0
    for d in range(256):
        for pos in range(13):
            res = run_system(d, Mode.PROTECTED, 1 << pos)
            if res.data_out == d and res.sec_flag == 1 and res.ded_flag == 0:
                corr_1b += 1
    stats["1_bit"] = {"total": total_1b, "corrected": corr_1b, "rate_pct": 100.0 * corr_1b / total_1b}

    total_2b = 256 * 78
    det_2b = 0
    for d in range(256):
        for i, j in combinations(range(13), 2):
            res = run_system(d, Mode.PROTECTED, (1 << i) | (1 << j))
            if res.ded_flag == 1 and res.sec_flag == 0:
                det_2b += 1
    stats["2_bit"] = {"total": total_2b, "detected": det_2b, "rate_pct": 100.0 * det_2b / total_2b}

    total_3b = 256 * 286
    oor_detected_3b = 0
    miscorr_data_wrong_3b = 0
    miscorr_parity_only_3b = 0
    silent_miss_3b = 0

    for d in range(256):
        for i, j, k in combinations(range(13), 3):
            mask = (1 << i) | (1 << j) | (1 << k)
            res = run_system(d, Mode.PROTECTED, mask)
            if res.status == "MULTI_BIT_OOR":
                oor_detected_3b += 1
            elif res.sec_flag == 1:
                if res.data_out != d:
                    miscorr_data_wrong_3b += 1
                else:
                    miscorr_parity_only_3b += 1
            else:
                silent_miss_3b += 1

    stats["3_bit"] = {
        "total": total_3b,
        "oor_detected": oor_detected_3b,
        "oor_detected_pct": 100.0 * oor_detected_3b / total_3b,
        "miscorr_data_wrong": miscorr_data_wrong_3b,
        "miscorr_data_wrong_pct": 100.0 * miscorr_data_wrong_3b / total_3b,
        "miscorr_parity_only": miscorr_parity_only_3b,
        "miscorr_parity_only_pct": 100.0 * miscorr_parity_only_3b / total_3b,
        "silent_miss": silent_miss_3b,
    }

    total_raw_cmp = 256 * len(DATA_POSITIONS)
    raw_ok = 0
    prot_ok = 0
    for d in range(256):
        for pos in DATA_POSITIONS:
            mask = 1 << pos
            if run_system(d, Mode.RAW, mask).data_out == d:
                raw_ok += 1
            if run_system(d, Mode.PROTECTED, mask).data_out == d:
                prot_ok += 1
    stats["raw_vs_protected_1b_data"] = {
        "total": total_raw_cmp,
        "raw_correct": raw_ok,
        "raw_correct_pct": 100.0 * raw_ok / total_raw_cmp,
        "protected_correct": prot_ok,
        "protected_correct_pct": 100.0 * prot_ok / total_raw_cmp,
    }

    return stats


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    csv_path = out_dir / "w5_test_vectors_8_scenarios.csv"
    vec_path = out_dir / "w5_cadence_stimuli.vec"

    vectors = build_8_scenarios()
    rows = export_csv(vectors, csv_path)
    export_cadence_vec(rows, vec_path, period_ns=10.0, vdd_v=1.0)
    stats = evaluate_table_c_exhaustive()

    print(f"[OK] Exported {len(rows)} systematic test vectors across 8 scenarios:")
    print(f"     - CSV     : {csv_path.name}")
    print(f"     - Cadence : {vec_path.name}")
    print("\n=== Exhaustive Theoretical Table C Summary (Systematic {data[7:0], parity[4:0]}) ===")
    print(
        f"1-bit error : {int(stats['1_bit']['corrected']):,}/{int(stats['1_bit']['total']):,} "
        f"corrected ({stats['1_bit']['rate_pct']:.2f}%)"
    )
    print(
        f"2-bit error : {int(stats['2_bit']['detected']):,}/{int(stats['2_bit']['total']):,} "
        f"detected ({stats['2_bit']['rate_pct']:.2f}%)"
    )
    print(
        f"3-bit error : {int(stats['3_bit']['total']):,} total -> "
        f"Miscorrected (data wrong): {int(stats['3_bit']['miscorr_data_wrong']):,} "
        f"({stats['3_bit']['miscorr_data_wrong_pct']:.2f}%), "
        f"OOR detected (S=13..15): {int(stats['3_bit']['oor_detected']):,} "
        f"({stats['3_bit']['oor_detected_pct']:.2f}%), "
        f"Parity-only alias: {int(stats['3_bit']['miscorr_parity_only']):,} "
        f"({stats['3_bit']['miscorr_parity_only_pct']:.2f}%), "
        f"Silent miss: {int(stats['3_bit']['silent_miss']):,}"
    )
    print(
        f"RAW vs PROT (1-bit data error): RAW {stats['raw_vs_protected_1b_data']['raw_correct_pct']:.2f}% "
        f"vs. PROTECTED {stats['raw_vs_protected_1b_data']['protected_correct_pct']:.2f}% "
        f"({int(stats['raw_vs_protected_1b_data']['total']):,} cases)"
    )


if __name__ == "__main__":
    main()