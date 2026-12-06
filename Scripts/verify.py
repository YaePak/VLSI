#!/usr/bin/env python3
"""Verification of the transistor-level design database against the team's Python golden model."""
import sys, itertools, random, csv, importlib.util
sys.path.insert(0, "/home/claude/work/edac")
import design as Dz

spec = importlib.util.spec_from_file_location("gm", "/home/claude/vlsi/Golden_model/hamming_secded_13_8_golden_model.py")
gm = importlib.util.module_from_spec(spec); sys.modules["gm"] = gm; spec.loader.exec_module(gm)
log = []


def P(*a):
    s = " ".join(str(x) for x in a); print(s); log.append(s)


# ---------- 1. switch-level check of every primitive cell (truth table from transistors)
def switch_eval(c, ins):
    mos = Dz.CELLS[c]["mos"]
    val = {"VDD": 1, "GND": 0}; val.update(ins)
    for _ in range(12):
        parent = {}
        def f(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for (_, t, d, g, s, b, w) in mos:
            gv = val.get(g)
            on = (gv == 1) if t == "n" else (gv == 0)
            f(d); f(s)
            if on:
                parent[f(d)] = f(s)
        groups = {}
        for n in list(parent):
            groups.setdefault(f(n), []).append(n)
        new = {"VDD": 1, "GND": 0}; new.update(ins)
        for gnodes in groups.values():
            srcs = set(val[n] for n in gnodes if n in ("VDD", "GND") or n in ins)
            if len(srcs) == 1:
                v = srcs.pop()
                for n in gnodes:
                    new.setdefault(n, v)
            elif len(srcs) > 1:
                for n in gnodes:
                    if n not in new: new[n] = "X"
        if new == val:
            break
        val = new
    return val.get("Y")


ok_all = True
for c, d in Dz.CELLS.items():
    ins = [p for p in d["pins"] if p not in ("VDD", "GND", "Y")]
    bad = 0
    for vec in itertools.product([0, 1], repeat=len(ins)):
        iv = dict(zip(ins, vec))
        exp = d["func"](*vec)["Y"]
        got = switch_eval(c, iv)
        if got != exp:
            bad += 1
    ok_all &= bad == 0
    P("cell %-9s %2dT  truth-table (switch level) %s" % (c, len(d["mos"]), "PASS" if bad == 0 else "FAIL %d" % bad))

# ---------- 2. encoder exhaustive
bad = 0
for x in range(256):
    r = Dz.eval_block("HAM_ENC", {"D<%d>" % i: (x >> i) & 1 for i in range(8)})
    cw = x << 5 | sum(r["P<%d>" % k] << k for k in range(5))
    bad += cw != gm.encode(x)
P("HAM_ENC exhaustive 256 data words: %s" % ("PASS" if bad == 0 else "FAIL %d" % bad))

# ---------- 3. decoder exhaustive over all 8192 received words
bad = 0
for rx in range(8192):
    r = Dz.eval_block("HAM_DEC", {"R<%d>" % i: (rx >> i) & 1 for i in range(13)})
    g = gm.decode(rx)
    q = sum(r["Q<%d>" % i] << i for i in range(8))
    if (q, r["SEC"], r["DED"], r["ERRF"]) != (g.data_out, g.sec_flag, g.ded_flag, g.err_flag):
        bad += 1
P("HAM_DEC exhaustive 8192 received words (data_out, SEC, DED, ERR): %s" % ("PASS" if bad == 0 else "FAIL %d" % bad))


# ---------- 4. top-level vs golden run_system: 55 team vectors + 20000 random
def top(mode, data, err):
    inp = {"D<%d>" % i: (data >> i) & 1 for i in range(8)}
    inp.update({"ERR<%d>" % i: (err >> i) & 1 for i in range(13)})
    inp.update({"M<0>": mode & 1, "M<1>": mode >> 1})
    r = Dz.eval_block("EDAC_TOP", inp)
    return sum(r["Y<%d>" % i] << i for i in range(8)), r["SECO"], r["DEDO"], r["ERRO"]


def gold(mode, data, err):
    g = gm.run_system(data, gm.Mode(mode), err)
    return g.data_out, g.sec_flag, g.ded_flag, g.err_flag


rows = list(csv.DictReader(open("/home/claude/vlsi/Golden_model/w5_test_vectors_8_scenarios.csv")))
bad = 0
for row in rows:
    m = int(row["mode_bin"], 2); d = int(row["data_in_hex"], 16); e = int(row["err_mask_13b"], 2)
    exp = (int(row["data_out_hex"], 16), int(row["sec_flag"]), int(row["ded_flag"]), int(row["err_flag"]))
    bad += top(m, d, e) != exp
P("EDAC_TOP vs team CSV (8 scenarios, %d vectors): %s" % (len(rows), "PASS" if bad == 0 else "FAIL %d" % bad))
random.seed(1)
bad = 0
for _ in range(20000):
    m = random.randrange(4); d = random.randrange(256); e = random.randrange(8192) & random.choice([0, 0x1FFF])
    bad += top(m, d, e) != gold(m, d, e)
P("EDAC_TOP vs golden run_system, 20000 random (mode,data,err): %s" % ("PASS" if bad == 0 else "FAIL %d" % bad))

# ---------- 5. Table C coverage measured on the circuit model (all 256 data x all 1/2/3-bit masks, PROTECTED)
from itertools import combinations
stat = {1: [0, 0, 0], 2: [0, 0, 0], 3: [0, 0, 0, 0]}
for k in (1, 2, 3):
    for pos in combinations(range(13), k):
        e = sum(1 << p for p in pos)
        for d in range(256):
            y, sec, ded, er = top(3, d, e)
            if k == 1:
                stat[1][0] += (y == d and sec == 1 and ded == 0); stat[1][2] += 1
            elif k == 2:
                stat[2][0] += (ded == 1 and sec == 0); stat[2][2] += 1
            else:
                stat[3][3] += 1
                if ded == 1: stat[3][0] += 1          # detected (out-of-range syndrome)
                elif y != d: stat[3][1] += 1          # miscorrected
                else: stat[3][2] += 1                 # silently correct data
P("TableC 1-bit corrected: %d/%d" % (stat[1][0], stat[1][2]))
P("TableC 2-bit detected : %d/%d" % (stat[2][0], stat[2][2]))
P("TableC 3-bit detected(DED)=%d miscorrected=%d data-ok=%d of %d" % tuple(stat[3]))
# RAW vs PROTECTED on 1-bit data errors
rawok = protok = n = 0
for p in range(5, 13):
    for d in range(256):
        n += 1
        rawok += top(1, d, 1 << p)[0] == d
        protok += top(3, d, 1 << p)[0] == d
P("RAW vs PROTECTED (1-bit data errors, %d cases): RAW ok=%d PROT ok=%d" % (n, rawok, protok))

# ---------- 6. transistor counts
for b in ["INV", "NAND2", "NOR2", "MUX2", "XOR_CMOS", "XOR_TG", "XOR_PT", "HAM_ENC", "ERR_INJ", "SYN_GEN", "ERR_LOC",
          "BIT_COR", "FLAG_LOG", "HAM_DEC", "MODE_MUX", "EDAC_TOP", "CFG_BASE", "CFG_PARITY", "CFG_HAM12", "CFG_SECDED"]:
    P("TCOUNT %-10s %5d" % (b, Dz.tcount(b)))
open("/home/claude/work/edac/verify_log.txt", "w").write("\n".join(log) + "\n")
