#!/usr/bin/env python3
"""
EDAC Hamming SEC-DED (13,8) – transistor-level design database (gpdk090, VDD=1.2 V).
One source of truth for: Spectre netlists, switch-level verification, transistor counts,
and Virtuoso SKILL schematic generation.
"""
L = "100n"
WN, WP = 240, 480          # nm, unit INV

# ---------------------------------------------------------------- primitive cells
# mos: (name, type n/p, d, g, s, b, w_nm)
CELLS = {}


def cell(name, pins, mos, func=None, desc=""):
    CELLS[name] = dict(pins=pins, mos=mos, func=func, desc=desc)


cell("INV", ["A", "Y", "VDD", "GND"], [
    ("MP0", "p", "Y", "A", "VDD", "VDD", WP),
    ("MN0", "n", "Y", "A", "GND", "GND", WN)],
    lambda A: {"Y": 1 - A}, "CMOS inverter")

cell("NAND2", ["A", "B", "Y", "VDD", "GND"], [
    ("MP0", "p", "Y", "A", "VDD", "VDD", WP),
    ("MP1", "p", "Y", "B", "VDD", "VDD", WP),
    ("MN0", "n", "Y", "A", "n1", "GND", 2 * WN),
    ("MN1", "n", "n1", "B", "GND", "GND", 2 * WN)],
    lambda A, B: {"Y": 1 - (A & B)}, "2-input NAND")

cell("NAND3", ["A", "B", "C", "Y", "VDD", "GND"], [
    ("MP0", "p", "Y", "A", "VDD", "VDD", WP),
    ("MP1", "p", "Y", "B", "VDD", "VDD", WP),
    ("MP2", "p", "Y", "C", "VDD", "VDD", WP),
    ("MN0", "n", "Y", "A", "n1", "GND", 3 * WN),
    ("MN1", "n", "n1", "B", "n2", "GND", 3 * WN),
    ("MN2", "n", "n2", "C", "GND", "GND", 3 * WN)],
    lambda A, B, C: {"Y": 1 - (A & B & C)}, "3-input NAND")

cell("NOR2", ["A", "B", "Y", "VDD", "GND"], [
    ("MP0", "p", "n1", "A", "VDD", "VDD", 2 * WP),
    ("MP1", "p", "Y", "B", "n1", "VDD", 2 * WP),
    ("MN0", "n", "Y", "A", "GND", "GND", WN),
    ("MN1", "n", "Y", "B", "GND", "GND", WN)],
    lambda A, B: {"Y": 1 - (A | B)}, "2-input NOR")

cell("NOR3", ["A", "B", "C", "Y", "VDD", "GND"], [
    ("MP0", "p", "n1", "A", "VDD", "VDD", 3 * WP),
    ("MP1", "p", "n2", "B", "n1", "VDD", 3 * WP),
    ("MP2", "p", "Y", "C", "n2", "VDD", 3 * WP),
    ("MN0", "n", "Y", "A", "GND", "GND", WN),
    ("MN1", "n", "Y", "B", "GND", "GND", WN),
    ("MN2", "n", "Y", "C", "GND", "GND", WN)],
    lambda A, B, C: {"Y": 1 - (A | B | C)}, "3-input NOR")

# --- XOR style 1: complementary static CMOS (12T, inverters on A and B)
cell("XOR_CMOS", ["A", "B", "Y", "VDD", "GND"], [
    ("MPA", "p", "Ab", "A", "VDD", "VDD", WP), ("MNA", "n", "Ab", "A", "GND", "GND", WN),
    ("MPB", "p", "Bb", "B", "VDD", "VDD", WP), ("MNB", "n", "Bb", "B", "GND", "GND", WN),
    # PUN: Y=1 when A!=B : (Ab & B) | (A & Bb)  -> PMOS gates driven by complements
    ("MP0", "p", "p1", "A", "VDD", "VDD", 2 * WP), ("MP1", "p", "Y", "Bb", "p1", "VDD", 2 * WP),
    ("MP2", "p", "p2", "Ab", "VDD", "VDD", 2 * WP), ("MP3", "p", "Y", "B", "p2", "VDD", 2 * WP),
    # PDN: Y=0 when A==B : (A & B) | (Ab & Bb)
    ("MN0", "n", "Y", "A", "n1", "GND", 2 * WN), ("MN1", "n", "n1", "B", "GND", "GND", 2 * WN),
    ("MN2", "n", "Y", "Ab", "n2", "GND", 2 * WN), ("MN3", "n", "n2", "Bb", "GND", "GND", 2 * WN)],
    lambda A, B: {"Y": A ^ B}, "Static complementary CMOS XOR (12T)")

# --- XOR style 2: transmission-gate XOR (8T): Y = B ? Ab : A
cell("XOR_TG", ["A", "B", "Y", "VDD", "GND"], [
    ("MPA", "p", "Ab", "A", "VDD", "VDD", WP), ("MNA", "n", "Ab", "A", "GND", "GND", WN),
    ("MPB", "p", "Bb", "B", "VDD", "VDD", WP), ("MNB", "n", "Bb", "B", "GND", "GND", WN),
    ("MN0", "n", "Y", "Bb", "A", "GND", WN), ("MP0", "p", "Y", "B", "A", "VDD", WP),     # TG1: B=0 -> A
    ("MN1", "n", "Y", "B", "Ab", "GND", WN), ("MP1", "p", "Y", "Bb", "Ab", "VDD", WP)],  # TG2: B=1 -> Ab
    lambda A, B: {"Y": A ^ B}, "Transmission-gate XOR (8T)")

# --- XOR style 3: nMOS pass-transistor XOR (6T): Y = Bb·A + B·Ab
cell("XOR_PT", ["A", "B", "Y", "VDD", "GND"], [
    ("MPA", "p", "Ab", "A", "VDD", "VDD", WP), ("MNA", "n", "Ab", "A", "GND", "GND", WN),
    ("MPB", "p", "Bb", "B", "VDD", "VDD", WP), ("MNB", "n", "Bb", "B", "GND", "GND", WN),
    ("MN0", "n", "Y", "Bb", "A", "GND", WN),
    ("MN1", "n", "Y", "B", "Ab", "GND", WN)],
    lambda A, B: {"Y": A ^ B}, "nMOS pass-transistor XOR (6T)")

# --- 2:1 MUX, transmission-gate type with output buffer: Y = S ? I1 : I0
cell("MUX2", ["I0", "I1", "S", "Y", "VDD", "GND"], [
    ("MPS", "p", "Sb", "S", "VDD", "VDD", WP), ("MNS", "n", "Sb", "S", "GND", "GND", WN),
    ("MN0", "n", "m", "Sb", "I0", "GND", WN), ("MP0", "p", "m", "S", "I0", "VDD", WP),
    ("MN1", "n", "m", "S", "I1", "GND", WN), ("MP1", "p", "m", "Sb", "I1", "VDD", WP),
    ("MPO1", "p", "mb", "m", "VDD", "VDD", WP), ("MNO1", "n", "mb", "m", "GND", "GND", WN),
    ("MPO2", "p", "Y", "mb", "VDD", "VDD", WP), ("MNO2", "n", "Y", "mb", "GND", "GND", WN)],
    lambda I0, I1, S: {"Y": I1 if S else I0}, "TG 2:1 MUX with restoring buffer (10T)")

cell("BUF", ["A", "Y", "VDD", "GND"], [
    ("MP0", "p", "Ab", "A", "VDD", "VDD", WP), ("MN0", "n", "Ab", "A", "GND", "GND", WN),
    ("MP1", "p", "Y", "Ab", "VDD", "VDD", WP), ("MN1", "n", "Y", "Ab", "GND", "GND", WN)],
    lambda A: {"Y": A}, "Non-inverting buffer (2 INV)")

PRIMS = set(CELLS)

# ---------------------------------------------------------------- hierarchical blocks
BLOCKS = {}


def block(name, pins, inst, desc=""):
    BLOCKS[name] = dict(pins=pins, inst=inst, desc=desc)


def bus(p, n):            # MSB..LSB list helper -> names p<i>
    return ["%s<%d>" % (p, i) for i in range(n)]


class B:
    """tiny builder for blocks"""

    def __init__(s, xor="XOR_CMOS"):
        s.inst, s.k, s.xor = [], 0, xor

    def g(s, cellname, *nets):
        s.k += 1
        s.inst.append(("I%d" % s.k, cellname, list(nets) + ["VDD", "GND"]))
        return nets[-1]

    def net(s, base):
        s.k += 1
        return "%s_%d" % (base, s.k)

    def xor_tree(s, ins, out):
        """balanced XOR2 tree; final output named `out`"""
        lvl = list(ins)
        while len(lvl) > 1:
            nxt = []
            for i in range(0, len(lvl) - 1, 2):
                o = out if len(lvl) == 2 else s.net("x")
                s.g(s.xor, lvl[i], lvl[i + 1], o)
                nxt.append(o)
            if len(lvl) % 2:
                nxt.append(lvl[-1])
            lvl = nxt
        return out


D = ["d%d" % i for i in range(8)]
# parity equations (systematic {d7..d0, pov, p8, p4, p2, p1}), from the team golden model
P_EQ = {"p1": [0, 1, 3, 4, 6], "p2": [0, 2, 3, 5, 6], "p4": [1, 2, 3, 7], "p8": [4, 5, 6, 7],
        "pov": [0, 1, 2, 4, 5, 7]}
CW = ["p1", "p2", "p4", "p8", "pov"] + D          # cw[0..12]
DATA_SYN = {0: 3, 1: 5, 2: 6, 3: 7, 4: 9, 5: 10, 6: 11, 7: 12}


def make_blocks(xor="XOR_CMOS"):
    BLOCKS.clear()
    # ---------- Encoder: D[7:0] -> P[4:0] (cw[12:5]=D wired straight)
    b = B(xor)
    for k, p in enumerate(["p1", "p2", "p4", "p8", "pov"]):
        b.xor_tree(["D<%d>" % i for i in P_EQ[p]], "P<%d>" % k)
    block("HAM_ENC", bus("D", 8) + bus("P", 5) + ["VDD", "GND"], b.inst,
          "Hamming SEC-DED(13,8) encoder: 19 XOR2, depth 3")

    # ---------- Error injector: CWO[i] = CW[i] xor (ERR[i] & EN)
    b = B(xor)
    b.g("INV", "M<0>", "M0b")
    b.g("NAND2", "M<1>", "M0b", "EN")              # EN = !(M1 & !M0): injection disabled in CODEC
    for i in range(13):
        n = b.net("en")
        b.g("NAND2", "ERR<%d>" % i, "EN", n)
        e = b.net("e")
        b.g("INV", n, e)
        b.g(xor, "CW<%d>" % i, e, "CWO<%d>" % i)
    block("ERR_INJ", bus("CW", 13) + bus("ERR", 13) + bus("M", 2) + bus("CWO", 13) + ["VDD", "GND"],
          b.inst, "Programmable 1/2/3-bit error injector (mode-gated, 13 x NAND2+INV+XOR2)")

    # ---------- Syndrome generator
    b = B(xor)
    rows = {"S<0>": ["R<0>"] + ["R<%d>" % (5 + i) for i in P_EQ["p1"]],
            "S<1>": ["R<1>"] + ["R<%d>" % (5 + i) for i in P_EQ["p2"]],
            "S<2>": ["R<2>"] + ["R<%d>" % (5 + i) for i in P_EQ["p4"]],
            "S<3>": ["R<3>"] + ["R<%d>" % (5 + i) for i in P_EQ["p8"]]}
    for o, ins in rows.items():
        b.xor_tree(ins, o)
    b.xor_tree(["R<%d>" % i for i in range(13)], "SOV")
    block("SYN_GEN", bus("R", 13) + bus("S", 4) + ["SOV", "VDD", "GND"], b.inst,
          "Syndrome generator: 4 Hamming syndromes + overall parity (31 XOR2)")

    # ---------- Error locator: C[i] = SOV & (S == syn(d_i))  (NAND3+NAND2+NOR2 = AND5)
    b = B(xor)
    for j in range(4):
        b.g("INV", "S<%d>" % j, "Sb<%d>" % j)
    for i in range(8):
        sy = DATA_SYN[i]
        lit = [("S<%d>" % j) if (sy >> j) & 1 else ("Sb<%d>" % j) for j in range(4)]
        a = b.net("a"); c = b.net("c")
        b.g("NAND3", lit[0], lit[1], lit[2], a)
        b.g("NAND2", lit[3], "SOV", c)
        b.g("NOR2", a, c, "C<%d>" % i)
    block("ERR_LOC", bus("S", 4) + ["SOV"] + bus("C", 8) + ["VDD", "GND"], b.inst,
          "Error locator: 4 INV + 8 x AND5 (NAND3-NAND2-NOR2)")

    # ---------- Bit corrector
    b = B(xor)
    for i in range(8):
        b.g(xor, "R<%d>" % i, "C<%d>" % i, "Q<%d>" % i)
    block("BIT_COR", bus("R", 8) + bus("C", 8) + bus("Q", 8) + ["VDD", "GND"], b.inst,
          "Bit corrector: 8 XOR2")

    # ---------- Flag logic
    b = B(xor)
    b.g("INV", "SOV", "SOVb")
    b.g("NOR2", "S<3>", "S<2>", "n32")
    b.g("NOR2", "S<1>", "S<0>", "n10")
    b.g("NAND2", "n32", "n10", "SNZ")              # s3|s2|s1|s0
    b.g("INV", "S<3>", "s3b"); b.g("INV", "S<2>", "s2b")
    b.g("NOR3", "s3b", "s2b", "n10", "SOOR")       # s3 s2 (s1|s0)
    b.g("NOR2", "SOVb", "SOOR", "SEC")             # sov & !oor
    b.g("NAND2", "SOVb", "SNZ", "t1")
    b.g("NAND2", "SOV", "SOOR", "t2")
    b.g("NAND2", "t1", "t2", "DED")                # (!sov & nz) | (sov & oor)
    b.g("INV", "SNZ", "SNZb")
    b.g("NAND2", "SOVb", "SNZb", "ERRF")           # sov | nz
    block("FLAG_LOG", bus("S", 4) + ["SOV", "SEC", "DED", "ERRF", "VDD", "GND"], b.inst,
          "SEC/DED/ERR flag logic")

    # ---------- Decoder = SYN_GEN + ERR_LOC + BIT_COR + FLAG_LOG
    ins = [("XSYN", "SYN_GEN", bus("R", 13) + bus("S", 4) + ["SOV", "VDD", "GND"]),
           ("XLOC", "ERR_LOC", bus("S", 4) + ["SOV"] + bus("C", 8) + ["VDD", "GND"]),
           ("XCOR", "BIT_COR", ["R<%d>" % (5 + i) for i in range(8)] + bus("C", 8) + bus("Q", 8) + ["VDD", "GND"]),
           ("XFLG", "FLAG_LOG", bus("S", 4) + ["SOV", "SEC", "DED", "ERRF", "VDD", "GND"])]
    block("HAM_DEC", bus("R", 13) + bus("Q", 8) + ["SEC", "DED", "ERRF", "VDD", "GND"], ins,
          "Hamming SEC-DED(13,8) decoder")

    # ---------- Mode MUX: level-1 M0 selects D / RAW, level-2 M1 selects that / decoder; flags gated by M1
    b = B(xor)
    for i in range(8):
        t = b.net("t")
        b.g("MUX2", "D<%d>" % i, "RAW<%d>" % i, "M<0>", t)
        b.g("MUX2", t, "DEC<%d>" % i, "M<1>", "Y<%d>" % i)
    for f, o in (("SEC", "SECO"), ("DED", "DEDO"), ("ERRF", "ERRO")):
        n = b.net("g")
        b.g("NAND2", f, "M<1>", n)
        b.g("INV", n, o)
    block("MODE_MUX", bus("D", 8) + bus("RAW", 8) + bus("DEC", 8) + ["SEC", "DED", "ERRF"] + bus("M", 2) +
          bus("Y", 8) + ["SECO", "DEDO", "ERRO", "VDD", "GND"], b.inst,
          "4-mode output MUX (BYPASS/RAW/CODEC/PROTECTED) with flag gating")

    # ---------- TOP
    cw = ["P<%d>" % i for i in range(5)] + ["D<%d>" % i for i in range(8)]
    ins = [("XENC", "HAM_ENC", bus("D", 8) + bus("P", 5) + ["VDD", "GND"]),
           ("XINJ", "ERR_INJ", cw + bus("ERR", 13) + bus("M", 2) + bus("RX", 13) + ["VDD", "GND"]),
           ("XDEC", "HAM_DEC", bus("RX", 13) + bus("Q", 8) + ["SEC", "DED", "ERRF", "VDD", "GND"]),
           ("XMUX", "MODE_MUX", bus("D", 8) + ["RX<%d>" % (5 + i) for i in range(8)] + bus("Q", 8) +
            ["SEC", "DED", "ERRF"] + bus("M", 2) + bus("Y", 8) + ["SECO", "DEDO", "ERRO", "VDD", "GND"])]
    block("EDAC_TOP", bus("D", 8) + bus("ERR", 13) + bus("M", 2) + bus("Y", 8) +
          ["SECO", "DEDO", "ERRO", "VDD", "GND"], ins, "Top level EDAC system")

    # ---------- comparison configurations (Table A), all D[7:0] -> channel -> Y[7:0]
    # Baseline: 8 buffers
    b = B(xor)
    for i in range(8):
        b.g("BUF", "D<%d>" % i, "Y<%d>" % i)
    block("CFG_BASE", bus("D", 8) + bus("Y", 8) + ["VDD", "GND"], b.inst, "Baseline unprotected 8-bit datapath")
    # +Parity: encoder 7 XOR, checker 8 XOR -> PERR flag; data buffered
    b = B(xor)
    b.xor_tree(["D<%d>" % i for i in range(8)], "PAR")
    b.xor_tree(["D<%d>" % i for i in range(8)] + ["PAR"], "PERR")
    for i in range(8):
        b.g("BUF", "D<%d>" % i, "Y<%d>" % i)
    block("CFG_PARITY", bus("D", 8) + bus("Y", 8) + ["PERR", "VDD", "GND"], b.inst, "Even parity (detect only)")
    # +Hamming(12,8) SEC
    b = B(xor)
    for k, p in enumerate(["p1", "p2", "p4", "p8"]):
        b.xor_tree(["D<%d>" % i for i in P_EQ[p]], "HP%d" % k)
    syn = []
    for k, p in enumerate(["p1", "p2", "p4", "p8"]):
        syn.append(b.xor_tree(["HP%d" % k] + ["D<%d>" % i for i in P_EQ[p]], "HS%d" % k))
    for j in range(4):
        b.g("INV", "HS%d" % j, "HSb%d" % j)
    for i in range(8):
        sy = DATA_SYN[i]
        lit = [("HS%d" % j) if (sy >> j) & 1 else ("HSb%d" % j) for j in range(4)]
        a = b.net("a"); c = b.net("c"); cc = b.net("cc")
        b.g("NAND2", lit[0], lit[1], a)
        b.g("NAND2", lit[2], lit[3], c)
        b.g("NOR2", a, c, cc)
        b.g(xor, "D<%d>" % i, cc, "Y<%d>" % i)
    block("CFG_HAM12", bus("D", 8) + bus("Y", 8) + ["VDD", "GND"], b.inst, "Hamming(12,8) SEC")
    # +SEC-DED: encoder + decoder (no injector/mux)
    ins = [("XENC", "HAM_ENC", bus("D", 8) + bus("P", 5) + ["VDD", "GND"]),
           ("XDEC", "HAM_DEC", ["P<%d>" % i for i in range(5)] + bus("D", 8) + bus("Y", 8) +
            ["SEC", "DED", "ERRF", "VDD", "GND"])]
    block("CFG_SECDED", bus("D", 8) + bus("Y", 8) + ["SEC", "DED", "ERRF", "VDD", "GND"], ins,
          "Hamming SEC-DED(13,8) encoder+decoder")


make_blocks()


# ---------------------------------------------------------------- utilities
def tcount(name):
    if name in CELLS:
        return len(CELLS[name]["mos"])
    return sum(tcount(c) for _, c, _ in BLOCKS[name]["inst"])


def deps(name, acc=None):
    acc = [] if acc is None else acc
    if name in BLOCKS:
        for _, c, _ in BLOCKS[name]["inst"]:
            deps(c, acc)
    if name not in acc:
        acc.append(name)
    return acc


def spectre_subckts(top):
    out = []
    for n in deps(top):
        if n in CELLS:
            c = CELLS[n]
            out.append("subckt %s %s" % (n, " ".join(c["pins"])))
            for (mn, t, d, g, s, bb, w) in c["mos"]:
                out.append("  %s (%s %s %s %s) %s w=%dn l=%s" % (mn, d, g, s, bb, "nmos1v" if t == "n" else "pmos1v", w, L))
            out.append("ends %s" % n)
        else:
            bl = BLOCKS[n]
            out.append("subckt %s %s" % (n, " ".join(bl["pins"])))
            for (iname, c, nets) in bl["inst"]:
                out.append("  %s (%s) %s" % (iname, " ".join(nets), c))
            out.append("ends %s" % n)
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- functional (gate-level) evaluation
def eval_block(name, inputs):
    """inputs: dict pin->0/1 ; returns dict of all nets inside (top-level names)"""
    if name in CELLS:
        c = CELLS[name]
        args = [inputs[p] for p in c["pins"] if p not in ("VDD", "GND") and p in inputs]
        return c["func"](*args)
    bl = BLOCKS[name]
    val = dict(inputs)
    pending = list(bl["inst"])
    progress = True
    while pending and progress:
        progress = False
        for it in list(pending):
            iname, c, nets = it
            pins = CELLS[c]["pins"] if c in CELLS else BLOCKS[c]["pins"]
            m = dict(zip(pins, nets))
            ins = ins_of(c)
            if all(m[p] in val for p in ins):
                r = eval_block(c, {p: val[m[p]] for p in ins})
                for p, v in r.items():
                    if p in m:
                        val[m[p]] = v
                pending.remove(it)
                progress = True
    if pending:
        raise RuntimeError("unresolved instances in %s: %s" % (name, [p[0] for p in pending]))
    return val


_INS = {}


def ins_of(c):
    if c in _INS:
        return _INS[c]
    if c in CELLS:
        r = [p for p in CELLS[c]["pins"] if p not in ("VDD", "GND", "Y")]
    else:
        # inputs = pins that are not driven by any instance output inside
        driven = set()
        for _, cc, nets in BLOCKS[c]["inst"]:
            pins = CELLS[cc]["pins"] if cc in CELLS else BLOCKS[cc]["pins"]
            outs = outs_of(cc)
            for p, n in zip(pins, nets):
                if p in outs:
                    driven.add(n)
        r = [p for p in BLOCKS[c]["pins"] if p not in driven and p not in ("VDD", "GND")]
    _INS[c] = r
    return r


def outs_of(c):
    if c in CELLS:
        return ["Y"]
    return [p for p in BLOCKS[c]["pins"] if p not in ins_of(c) and p not in ("VDD", "GND")]
