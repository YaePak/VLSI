#!/usr/bin/env python3
"""Measurements from Spectre PSF-ASCII results -> results/*.json + csv."""
import os, sys, json, glob, re, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psf import read_psfascii, crossings
import design as Dz

R = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/res/out"
VDD = 1.2
TH = VDD / 2
res = {}


def tranfile(tag):
    d = os.path.join(R, tag + ".raw")
    f = glob.glob(os.path.join(d, "tran*.tran")) + glob.glob(os.path.join(d, "*.tran"))
    return f[0] if f else None


def supply_power(d, t, src="VVDD:p", t0=None, t1=None, vdd=VDD):
    i = d[src]
    m = np.ones_like(t, bool)
    if t0 is not None: m &= t >= t0
    if t1 is not None: m &= t <= t1
    tt, ii = t[m], i[m]
    return -np.trapezoid(ii, tt) / (tt[-1] - tt[0]) * vdd


def edges(d, t, names):
    ev = []
    for n in names:
        for tc, dr in crossings(t, d[n], TH):
            ev.append((tc, n, dr))
    return sorted(ev)


# ------------------------------------------------------------- cells
def cell(c, tag):
    f = tranfile(tag)
    if not f: return None
    d = read_psfascii(f); t = d["time"]
    meta = json.load(open(os.path.join(R, "cell_%s.json" % c)))
    ins = meta["ins"]
    ein = edges(d, t, ins)
    lh, hl = [], []
    for tc, dr in crossings(t, d["Y"], TH):
        prev = [e for e in ein if e[0] <= tc]
        if not prev: continue
        dl = tc - prev[-1][0]
        if dl > 1.5e-9: continue
        (lh if dr > 0 else hl).append(dl)
    # rise/fall 10-90
    y = d["Y"]
    tr = []; tf = []
    for tc, dr in crossings(t, y, 0.1 * VDD):
        c9 = [x for x, r in crossings(t, y, 0.9 * VDD) if r == dr and abs(x - tc) < 1e-9]
        if c9:
            (tr if dr > 0 else tf).append(abs(c9[0] - tc))
    T = meta["T"]; n = len(meta["seq"])
    # leakage: average over last 300 ps of each state window
    leak = []
    for k in range(n):
        t1 = (k + 1) * T + meta["delay"] - 20e-12; t0 = t1 - 300e-12
        if t1 > t[-1]: break
        m = (t >= t0) & (t <= t1)
        if m.sum() > 2:
            leak.append(-np.mean(d["VVDD:p"][m]) * VDD)
    pav = supply_power(d, t)
    # voltage levels
    voh = float(np.max(y)); vol = float(np.min(y))
    r = dict(cell=c, T=Dz.tcount(c), tpLH=np.mean(lh) if lh else None, tpHL=np.mean(hl) if hl else None,
             tpLH_max=max(lh) if lh else None, tpHL_max=max(hl) if hl else None,
             tr=np.mean(tr) if tr else None, tf=np.mean(tf) if tf else None,
             Pavg=pav, Pleak=float(np.mean(leak)) if leak else None, VOH=voh, VOL=vol,
             f_toggle=1 / (2 * T))
    r["tp"] = (r["tpLH"] + r["tpHL"]) / 2
    r["PDP"] = r["Pavg"] * r["tp"]
    return r


def chain(c, tag, pre="x"):
    f = tranfile(tag)
    if not f: return None
    d = read_psfascii(f); t = d["time"]
    out = dict(cell=c, stage=[])
    for k in range(1, 7):
        n0, n1 = "%s0" % pre, "%s%d" % (pre, k)
        e0 = crossings(t, d[n0], TH); e1 = crossings(t, d[n1], TH)
        dl = []
        for tc, dr in e1:
            p = [x for x, _ in e0 if x <= tc]
            if p: dl.append(tc - p[-1])
        y = d[n1][t > 2e-9]
        out["stage"].append(dict(k=k, delay=float(np.mean(dl)) if dl else None, delay_max=max(dl) if dl else None,
                                 VOH=float(np.percentile(y, 99.5)), VOL=float(np.percentile(y, 0.5))))
    out["Pavg"] = supply_power(d, t)
    return out


def bits_of(d, names, ts):
    return [int(np.interp(ts, d["time"], d[n]) > TH) for n in names]


def system(tag, jsonname, outs, check=True):
    f = tranfile(tag)
    if not f: return None
    d = read_psfascii(f); t = d["time"]
    meta = json.load(open(os.path.join(R, jsonname)))
    vec, T, dly = meta["vec"], meta["T"], meta["delay"]
    import importlib.util
    spec = importlib.util.spec_from_file_location("gm", "/home/claude/vlsi/Golden_model/hamming_secded_13_8_golden_model.py")
    gm = importlib.util.module_from_spec(spec); sys.modules["gm"] = gm; spec.loader.exec_module(gm)
    ynames = ["Y_%d" % i for i in range(8)]
    innames = [k for k in d if re.match(r"^(D|ERR|M)_\d+$", k)]
    rows = []; npass = 0
    for k, (m, dat, e) in enumerate(vec):
        ts = min((k + 1) * T + dly - 50e-12, t[-1] - 1e-12)
        if k * T + dly > t[-1]: break
        y = bits_of(d, ynames, ts); yv = sum(b << i for i, b in enumerate(y))
        fl = bits_of(d, [o for o in ["SECO", "DEDO", "ERRO"] if o in d], ts)
        row = dict(k=k, mode=m, data=dat, err=e, y=yv, flags=fl)
        if check:
            g = gm.run_system(dat, gm.Mode(m), e)
            exp = (g.data_out, [g.sec_flag, g.ded_flag, g.err_flag])
            row["exp"] = exp[0]; row["exp_flags"] = exp[1]
            row["pass"] = (yv == exp[0] and fl == exp[1]); npass += row["pass"]
        # settle delay: last output crossing within window after the input edge
        t0 = k * T + dly
        if k > 0:
            lastout = None
            for o in ynames + ["SECO", "DEDO", "ERRO"]:
                if o not in d: continue
                for tc, dr in crossings(t, d[o], TH):
                    if t0 < tc < t0 + T:
                        lastout = tc if lastout is None else max(lastout, tc)
            row["delay"] = (lastout - t0 - 25e-12) if lastout else None      # from input 50% point
        rows.append(row)
    pav = supply_power(d, t, t0=dly)
    dl = [r["delay"] for r in rows if r.get("delay")]
    return dict(tag=tag, n=len(rows), npass=npass, rows=rows, Pavg=pav, dmax=max(dl) if dl else None,
                dmean=float(np.mean(dl)) if dl else None)


def cfg(name, tag):
    f = tranfile(tag)
    if not f: return None
    d = read_psfascii(f); t = d["time"]
    meta = json.load(open(os.path.join(R, "cfg.json")))
    T, dly = meta["T"], meta["delay"]
    outs = [k for k in d if re.match(r"^(Y_\d+|PERR|SEC|DED|ERRF)$", k)]
    worst = []
    for k in range(1, len(meta["vec"])):
        t0 = k * T + dly
        last = None
        for o in outs:
            for tc, dr in crossings(t, d[o], TH):
                if t0 < tc < t0 + T:
                    last = tc if last is None else max(last, tc)
        if last: worst.append(last - t0 - 25e-12)
    # functional check: Y == D at end of each period
    ok = 0
    for k, (_, dat, _) in enumerate(meta["vec"]):
        ts = min((k + 1) * T + dly - 50e-12, t[-1] - 1e-12)
        y = bits_of(d, ["Y_%d" % i for i in range(8)], ts)
        ok += sum(b << i for i, b in enumerate(y)) == dat
    leak = None
    dcf = glob.glob(os.path.join(R, tag + ".raw", "dcleak*"))
    if dcf:
        try:
            dd = read_psfascii(dcf[0]); leak = -float(dd["VVDD:p"][0]) * VDD
        except Exception:
            pass
    return dict(cfg=name, T=Dz.tcount(name), dmax=max(worst), dmean=float(np.mean(worst)),
                Pavg=supply_power(d, t, t0=dly), Pleak=leak, func_ok=ok, n=len(meta["vec"]))


def blk(name, tag):
    f = tranfile(tag)
    if not f: return None
    d = read_psfascii(f); t = d["time"]
    meta = json.load(open(os.path.join(R, "blkv.json")))
    T, dly = meta["T"], meta["delay"]
    outs = [Dz_sn(o) for o in Dz.outs_of(name)]
    worst = []
    for k in range(1, len(meta["vec"])):
        t0 = k * T + dly; last = None
        for o in outs:
            if o not in d: continue
            for tc, dr in crossings(t, d[o], TH):
                if t0 < tc < t0 + T: last = tc if last is None else max(last, tc)
        if last: worst.append(last - t0 - 25e-12)
    return dict(blk=name, T=Dz.tcount(name), dmax=max(worst) if worst else None,
                dmean=float(np.mean(worst)) if worst else None, Pavg=supply_power(d, t, t0=dly))


def Dz_sn(n):
    return n.replace("<", "_").replace(">", "")


def mc(tag="mc_cp_TT"):
    dd = os.path.join(R, tag + ".raw")
    fs = sorted(glob.glob(os.path.join(dd, "mc1-*_tranmc.tran"))) or sorted(glob.glob(os.path.join(dd, "*tranmc*.tran")))
    fs = sorted(set(fs))
    meta = json.load(open(os.path.join(R, "mc_cp.json")))
    T, dly = meta["T"], meta["delay"]
    res = []
    for f in fs:
        try:
            d = read_psfascii(f); t = d["time"]
        except Exception:
            continue
        ds = []
        for k in range(1, len(meta["vec"])):
            t0 = k * T + dly; last = None
            for o in ["Y_%d" % i for i in range(8)] + ["SECO", "DEDO", "ERRO"]:
                if o not in d: continue
                for tc, dr in crossings(t, d[o], TH):
                    if t0 < tc < t0 + T: last = tc if last is None else max(last, tc)
            if last: ds.append(last - t0 - 25e-12)
        # functional check at end of each vector
        ok = True
        for k, (m, dat, e) in enumerate(meta["vec"]):
            ts = (k + 1) * T + dly - 50e-12
            y = bits_of(d, ["Y_%d" % i for i in range(8)], ts)
            ok &= sum(b << i for i, b in enumerate(y)) == dat
        res.append(dict(file=os.path.basename(f), dmax=max(ds) if ds else None, P=supply_power(d, t, t0=dly), ok=ok))
    dl = np.array([r["dmax"] for r in res if r["dmax"]]); P = np.array([r["P"] for r in res])
    return dict(n=len(res), runs=res, d_mu=float(dl.mean()), d_sd=float(dl.std(ddof=1)), d_min=float(dl.min()), d_max=float(dl.max()),
                P_mu=float(P.mean()), P_sd=float(P.std(ddof=1)), nok=sum(r["ok"] for r in res))


if __name__ == "__main__":
    out = {"cells": {}, "chains": {}, "chainsB": {}, "cfg": {}, "pvt": {}}
    for c in ["INV", "BUF", "NAND2", "NAND3", "NOR2", "NOR3", "MUX2", "XOR_CMOS", "XOR_TG", "XOR_PT"]:
        try:
            out["cells"][c] = cell(c, "cell_%s_TT" % c)
        except Exception as ex:
            print("cell", c, ex)
    for c in ["XOR_CMOS", "XOR_TG", "XOR_PT"]:
        try:
            out["chains"][c] = chain(c, "chain_%s_TT" % c, "x")
            out["chainsB"][c] = chain(c, "chainB_%s_TT" % c, "y")
        except Exception as ex:
            print("chain", c, ex)
    TO = ["Y<%d>" % i for i in range(8)] + ["SECO", "DEDO", "ERRO"]
    for tag, js in [("sys_vectors_TT", "sys_vectors.json"), ("sys_cp_TT", "sys_cp.json"), ("sys_rand_TT", "sys_rand.json")]:
        try:
            out[tag] = system(tag, js, TO)
        except Exception as ex:
            print("sys", tag, ex)
    for cfgn in ["CFG_BASE", "CFG_PARITY", "CFG_HAM12", "CFG_SECDED"]:
        try:
            out["cfg"][cfgn] = cfg(cfgn, "cfg_%s_TT" % cfgn)
        except Exception as ex:
            print("cfg", cfgn, ex)
    out["blk"] = {}
    for b in ["HAM_ENC", "ERR_INJ", "HAM_DEC", "MODE_MUX"]:
        try:
            out["blk"][b] = blk(b, "blk_%s_TT" % b)
        except Exception as ex:
            print("blk", b, ex)
    try:
        out["mc"] = mc()
        print("MC n=%d mu=%.1fps sd=%.2fps P=%.1f+-%.2fuW ok=%d" % (out["mc"]["n"], out["mc"]["d_mu"] * 1e12, out["mc"]["d_sd"] * 1e12, out["mc"]["P_mu"] * 1e6, out["mc"]["P_sd"] * 1e6, out["mc"]["nok"]))
    except Exception as ex:
        print("mc", ex)
    for b, r in out["blk"].items():
        if r: print("BLK", b, r["T"], "dmax=%.1fps P=%.1fuW" % (r["dmax"] * 1e12, r["Pavg"] * 1e6))
    for d in sorted(glob.glob(os.path.join(R, "sys_cp_*_*_*.raw"))):
        tag = os.path.basename(d)[:-4]
        try:
            out["pvt"][tag] = system(tag, "sys_cp.json", TO)
            out["pvt"][tag].pop("rows")
        except Exception as ex:
            print("pvt", tag, ex)
    json.dump(out, open(os.path.join(os.path.dirname(R), "results.json"), "w"), indent=1, default=float)
    # summary print
    for c, r in out["cells"].items():
        if r: print("%-9s %3dT tpLH=%6.1fps tpHL=%6.1fps Pavg=%7.2fuW Pleak=%8.3fnW PDP=%6.2ffJ VOH=%.3f VOL=%.3f" % (
            c, r["T"], r["tpLH"] * 1e12, r["tpHL"] * 1e12, r["Pavg"] * 1e6, (r["Pleak"] or 0) * 1e9, r["PDP"] * 1e15, r["VOH"], r["VOL"]))
    for key in ["chains", "chainsB"]:
        for c, r in out[key].items():
            if r: print(key, c, " ".join("%d:%.0fps/%.2fV" % (s["k"], (s["delay"] or 0) * 1e12, s["VOH"]) for s in r["stage"]))
    for tag in ["sys_vectors_TT", "sys_cp_TT", "sys_rand_TT"]:
        r = out.get(tag)
        if r: print(tag, "pass %d/%d" % (r["npass"], r["n"]), "dmax=%.1fps dmean=%.1fps P=%.1fuW" % (r["dmax"] * 1e12, r["dmean"] * 1e12, r["Pavg"] * 1e6))
    for c, r in out["cfg"].items():
        if r: print(c, r["T"], "dmax=%.1fps P=%.1fuW leak=%s ok=%d/%d" % (r["dmax"] * 1e12, r["Pavg"] * 1e6, r["Pleak"], r["func_ok"], r["n"]))
    for tag, r in out["pvt"].items():
        print(tag, "pass %d/%d dmax=%.1fps P=%.1fuW" % (r["npass"], r["n"], r["dmax"] * 1e12, r["Pavg"] * 1e6))
