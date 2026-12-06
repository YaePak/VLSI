#!/usr/bin/env python3
"""Figures for the report, all from Spectre PSF results."""
import os, sys, json, glob, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psf import read_psfascii

R = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/res/out"
F = sys.argv[2] if len(sys.argv) > 2 else "/home/claude/work/figs"
os.makedirs(F, exist_ok=True)
RES = json.load(open(os.path.join(os.path.dirname(R), "results.json")))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.grid": True, "grid.alpha": .3,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200})
C = ["#1f5fa8", "#d9822b", "#2e8b57", "#b03a2e", "#6c4f9c", "#5f6b7a"]


def tr(tag):
    f = glob.glob(os.path.join(R, tag + ".raw", "*.tran"))
    return read_psfascii(f[0]) if f else None


def save(name):
    plt.tight_layout(); plt.savefig(os.path.join(F, name)); plt.close()
    print("fig", name)


# ---- cell waveforms
for c in ["INV", "NAND2", "NOR2", "MUX2", "XOR_CMOS", "XOR_TG", "XOR_PT", "NAND3", "NOR3", "BUF"]:
    d = tr("cell_%s_TT" % c)
    if d is None: continue
    meta = json.load(open(os.path.join(R, "cell_%s.json" % c)))
    sig = meta["ins"] + ["Y"]
    fig, ax = plt.subplots(len(sig), 1, figsize=(7, 1.0 * len(sig) + .6), sharex=True)
    for k, s in enumerate(sig):
        ax[k].plot(d["time"] * 1e9, d[s], color=C[k % 6], lw=1.2)
        ax[k].set_ylabel(s, rotation=0, labelpad=14); ax[k].set_ylim(-0.15, 1.35); ax[k].set_yticks([0, 0.6, 1.2])
    ax[-1].set_xlabel("Thời gian (ns)")
    ax[0].set_title("%s – mô phỏng quá độ Spectre (gpdk090, TT, 1.2 V, 27 °C, CL = 10 fF)" % c, fontsize=9)
    save("sim_%s_waveform.png" % c)

# ---- XOR chain: VOH per stage + delay per stage
for key, ttl, fn in [("chains", "tín hiệu đi qua chân A (B = 0)", "xor_chain_A"), ("chainsB", "tín hiệu đi qua chân B (A = 0)", "xor_chain_B")]:
    fig, ax = plt.subplots(1, 2, figsize=(8, 3))
    for k, c in enumerate(["XOR_CMOS", "XOR_TG", "XOR_PT"]):
        r = RES[key].get(c)
        if not r: continue
        st = r["stage"]
        ax[0].plot([s["k"] for s in st], [s["VOH"] for s in st], "o-", color=C[k], label=c)
        dl = [(s["k"], s["delay"] * 1e12) for s in st if s["delay"] and s["VOH"] > 0.7]
        ax[1].plot([a for a, _ in dl], [b for _, b in dl], "s-", color=C[k], label=c)
    ax[0].set_xlabel("Số tầng XOR"); ax[0].set_ylabel("V_OH (V)"); ax[0].set_ylim(0, 1.3); ax[0].legend()
    ax[1].set_xlabel("Số tầng XOR"); ax[1].set_ylabel("Độ trễ tích luỹ (ps)"); ax[1].legend()
    fig.suptitle("Chuỗi 6 tầng XOR – %s" % ttl, fontsize=9)
    save("sim_%s.png" % fn)
    for c in ["XOR_CMOS", "XOR_TG", "XOR_PT"]:
        d = tr(("chain_" if key == "chains" else "chainB_") + c + "_TT")
        if d is None: continue
        pre = "x" if key == "chains" else "y"
        fig, ax = plt.subplots(figsize=(7, 2.6))
        for k in range(7):
            ax.plot(d["time"] * 1e9, d["%s%d" % (pre, k)], lw=1, label="%s%d" % (pre, k), color=plt.cm.viridis(k / 7))
        ax.set_xlim(0, 12); ax.set_xlabel("Thời gian (ns)"); ax.set_ylabel("V"); ax.legend(ncol=7, fontsize=7)
        ax.set_title("%s – điện áp ngõ ra từng tầng (%s)" % (c, ttl), fontsize=9)
        save("sim_%s_%s_waveform.png" % (fn, c))

# ---- XOR comparison bars (Table B)
cells = RES["cells"]
xs = ["XOR_CMOS", "XOR_TG", "XOR_PT"]
fig, ax = plt.subplots(1, 4, figsize=(9, 2.6))
for a, (key, lab, sc) in zip(ax, [("T", "Số transistor", 1), ("tp", "t_p TB (ps)", 1e12), ("Pavg", "P_avg (µW)", 1e6), ("PDP", "PDP (fJ)", 1e15)]):
    a.bar(xs, [cells[x][key] * sc for x in xs], color=C[:3]); a.set_title(lab, fontsize=9); a.tick_params(axis="x", labelsize=7)
save("xor_compare_bars.png")

# ---- PVT bar
pvt = RES["pvt"]
order = [("FF_-40_1.32", "FF/-40°C/1.32V"), ("NN_-40_1.2", "TT/-40°C"), ("NN_27_1.32", "TT/1.32V"), ("TT", "TT/27°C/1.2V"),
         ("FS_27_1.2", "FS"), ("SF_27_1.2", "SF"), ("NN_27_1.08", "TT/1.08V"), ("NN_125_1.2", "TT/125°C"), ("SS_125_1.08", "SS/125°C/1.08V")]
lab, dl, pw = [], [], []
for k, l in order:
    r = RES["sys_cp_TT"] if k == "TT" else pvt.get("sys_cp_" + k)
    if r: lab.append(l); dl.append(r["dmax"] * 1e12); pw.append(r["Pavg"] * 1e6)
fig, ax = plt.subplots(1, 2, figsize=(9, 3))
ax[0].barh(lab, dl, color=C[0]); ax[0].set_xlabel("Độ trễ đường găng (ps)")
for i, v in enumerate(dl): ax[0].text(v, i, " %.0f" % v, va="center", fontsize=7)
ax[1].barh(lab, pw, color=C[1]); ax[1].set_xlabel("Công suất TB (µW) @ chu kỳ 4 ns")
ax[1].set_yticklabels([])
save("pvt_corners.png")

# ---- system waveform (critical path sequence)
d = tr("sys_cp_TT")
if d is not None:
    sig = ["D_0", "D_3", "ERR_5", "ERR_12", "Y_0", "Y_3", "Y_7", "SECO", "DEDO"]
    fig, ax = plt.subplots(len(sig), 1, figsize=(8, 6), sharex=True)
    for k, s in enumerate(sig):
        if s in d: ax[k].plot(d["time"] * 1e9, d[s], lw=1, color=C[k % 6])
        ax[k].set_ylabel(s, rotation=0, labelpad=18, fontsize=7); ax[k].set_ylim(-.15, 1.35); ax[k].set_yticks([])
    ax[-1].set_xlabel("Thời gian (ns)")
    ax[0].set_title("EDAC_TOP – chuỗi vector đường găng (PROTECTED), TT 27 °C 1.2 V", fontsize=9)
    save("sim_EDAC_TOP_critical_path.png")

# ---- Table A bars
cfg = RES.get("cfg", {})
if cfg and all(cfg.get(k) for k in ["CFG_BASE", "CFG_PARITY", "CFG_HAM12", "CFG_SECDED"]):
    ks = ["CFG_BASE", "CFG_PARITY", "CFG_HAM12", "CFG_SECDED"]; lb = ["Baseline", "+Parity", "+Hamming(12,8)", "+SEC-DED(13,8)"]
    fig, ax = plt.subplots(1, 3, figsize=(9.5, 2.8))
    for a, (key, t, sc) in zip(ax, [("T", "Số transistor", 1), ("dmax", "Độ trễ max (ps)", 1e12), ("Pavg", "P_avg (µW)", 1e6)]):
        v = [cfg[k][key] * sc for k in ks]; a.bar(lb, v, color=C[:4]); a.set_title(t, fontsize=9); a.tick_params(axis="x", labelsize=7, rotation=20)
        for i, x in enumerate(v): a.text(i, x, "%.0f" % x, ha="center", va="bottom", fontsize=7)
    save("tableA_bars.png")
# ---- MC histogram
mc = RES.get("mc")
if mc:
    dl = [r["dmax"] * 1e12 for r in mc["runs"] if r["dmax"]]; P = [r["P"] * 1e6 for r in mc["runs"]]
    fig, ax = plt.subplots(1, 2, figsize=(9, 3))
    ax[0].hist(dl, bins=15, color=C[0], edgecolor="white"); ax[0].set_xlabel("Độ trễ đường găng (ps)"); ax[0].set_ylabel("Số lần")
    ax[0].axvline(mc["d_mu"] * 1e12, color="k", ls="--", lw=1); ax[0].set_title("μ = %.1f ps, σ = %.2f ps" % (mc["d_mu"] * 1e12, mc["d_sd"] * 1e12), fontsize=9)
    ax[1].hist(P, bins=15, color=C[1], edgecolor="white"); ax[1].set_xlabel("Công suất TB (µW)")
    ax[1].set_title("μ = %.1f µW, σ = %.2f µW" % (mc["P_mu"] * 1e6, mc["P_sd"] * 1e6), fontsize=9)
    save("mc_hist.png")
# ---- 8 scenarios waveform
d = tr("sys_vectors_TT")
if d is not None:
    sig = ["M_1", "M_0", "D_0", "D_7", "ERR_5", "ERR_6", "Y_0", "Y_1", "Y_7", "SECO", "DEDO", "ERRO"]
    fig, ax = plt.subplots(len(sig), 1, figsize=(10, 7.5), sharex=True)
    bounds = [0, 6, 14, 22, 27, 35, 41, 49, 55]; names = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]
    for k, s in enumerate(sig):
        if s in d: ax[k].plot(d["time"] * 1e9, d[s], lw=0.8, color=C[k % 6])
        ax[k].set_ylabel(s, rotation=0, labelpad=16, fontsize=7); ax[k].set_ylim(-.15, 1.35); ax[k].set_yticks([])
        for b in bounds: ax[k].axvline(b * 5 + 0.2, color="grey", lw=0.5, ls=":")
    for i, n in enumerate(names):
        ax[0].text((bounds[i] + bounds[i + 1]) / 2 * 5, 1.45, n, ha="center", fontsize=8, fontweight="bold")
    ax[-1].set_xlabel("Thời gian (ns)")
    fig.suptitle("EDAC_TOP – 55 vector của 8 kịch bản kiểm chứng (Spectre, TT 27 °C 1,2 V)", fontsize=9)
    save("sim_EDAC_TOP_8scen.png")
# ---- block waveforms
for b, sig in [("HAM_ENC", ["D_0", "D_3", "D_7", "P_0", "P_1", "P_4"]), ("ERR_INJ", ["CW_5", "ERR_5", "M_1", "CWO_5", "CWO_12"]),
               ("HAM_DEC", ["R_5", "R_12", "Q_0", "Q_7", "SEC", "DED", "ERRF"]), ("MODE_MUX", ["M_0", "M_1", "D_0", "RAW_0", "DEC_0", "Y_0", "SECO"])]:
    d = tr("blk_%s_TT" % b)
    if d is None: continue
    fig, ax = plt.subplots(len(sig), 1, figsize=(8, 0.8 * len(sig) + .8), sharex=True)
    for k, s in enumerate(sig):
        if s in d: ax[k].plot(d["time"] * 1e9, d[s], lw=0.9, color=C[k % 6])
        ax[k].set_ylabel(s, rotation=0, labelpad=16, fontsize=7); ax[k].set_ylim(-.15, 1.35); ax[k].set_yticks([])
    ax[-1].set_xlabel("Thời gian (ns)"); ax[0].set_title("%s – mô phỏng Spectre độc lập (24 vector ngẫu nhiên, TT)" % b, fontsize=9)
    save("sim_%s_waveform.png" % b)
