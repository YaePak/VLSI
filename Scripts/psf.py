"""Minimal PSF-ASCII reader for Spectre transient/dc results."""
import re, numpy as np


def read_psfascii(path):
    txt = open(path, errors="replace").read()
    if "TRACE" not in txt:
        val = txt.split("VALUE", 1)[1]
        return {n: np.array([float(v)]) for n, v in re.findall(r'"([^"]+)"\s+"[^"]*"\s+([-+0-9.eE]+)', val)}
    # TRACE section: names in order
    tr = txt.split("TRACE", 1)[1].split("VALUE", 1)[0]
    names = re.findall(r'"([^"]+)"\s+"[^"]*"', tr)
    names = [n for n in names if not n.startswith("group")]
    val = txt.split("VALUE", 1)[1]
    toks = re.findall(r'"([^"]+)"\s+([-+0-9.eE]+|\([^)]*\))', val)
    data = {}
    sweep = []
    for n, v in toks:
        if v.startswith("("):
            v = v.strip("()").split()[0]
        x = float(v)
        if n == "time" or n == "dc":
            sweep.append(x)
        data.setdefault(n, []).append(x)
    out = {k: np.array(v) for k, v in data.items()}
    return out


def crossings(t, y, th, direction=0):
    s = y - th
    idx = np.where((s[:-1] < 0) & (s[1:] >= 0))[0] if direction >= 0 else np.array([], int)
    idx2 = np.where((s[:-1] > 0) & (s[1:] <= 0))[0] if direction <= 0 else np.array([], int)
    res = []
    for i in idx:
        res.append((t[i] + (th - y[i]) * (t[i + 1] - t[i]) / (y[i + 1] - y[i]), +1))
    for i in idx2:
        res.append((t[i] + (th - y[i]) * (t[i + 1] - t[i]) / (y[i + 1] - y[i]), -1))
    return sorted(res)
