#!/usr/bin/env python3
"""Emit SKILL that builds library EDAC_HAMMING in Virtuoso (schematic + symbol for every cell/block)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as Dz

LIB = "EDAC_HAMMING"
ORDER = [c for c in ["INV", "BUF", "NAND2", "NAND3", "NOR2", "NOR3", "XOR_CMOS", "XOR_TG", "XOR_PT", "MUX2"]] + \
        ["HAM_ENC", "ERR_INJ", "SYN_GEN", "ERR_LOC", "BIT_COR", "FLAG_LOG", "HAM_DEC", "MODE_MUX", "EDAC_TOP",
         "CFG_BASE", "CFG_PARITY", "CFG_HAM12", "CFG_SECDED"]


def q(s):
    return '"%s"' % s


def pin_dir(cellname, p):
    if p in ("VDD", "GND"):
        return "inputOutput"
    return "input" if p in Dz.ins_of(cellname) else "output"


def emit_cell(name):
    c = Dz.CELLS[name]
    L = []
    # layout: PMOS row y=+3 (sorted), NMOS row y=0; columns pitch 2.5
    ps = [m for m in c["mos"] if m[1] == "p"]
    ns = [m for m in c["mos"] if m[1] == "n"]
    rows = []
    for k, m in enumerate(ps):
        rows.append((m, 2.5 * k, 3.0))
    for k, m in enumerate(ns):
        rows.append((m, 2.5 * k, 0.0))
    items = " ".join("list(%s %s %s %s %s %s %s %s %g %g)" % (q(mn), q(t), q(d), q(g), q(s), q(b), q("%dn" % w), q(Dz.L), x, y)
                     for (mn, t, d, g, s, b, w), x, y in rows)
    pins = " ".join("list(%s %s)" % (q(p), q(pin_dir(name, p))) for p in c["pins"])
    L.append('edacMosCell(%s list(%s) list(%s) %s)' % (q(name), items, pins, q(c["desc"])))
    return L


def emit_block(name):
    b = Dz.BLOCKS[name]
    n = len(b["inst"])
    ncol = max(1, int(round((n * 1.6) ** 0.5)))
    maxp = max(len(Dz.CELLS[c]["pins"] if c in Dz.CELLS else Dz.BLOCKS[c]["pins"]) for _, c, _ in b["inst"])
    rowh = 0.25 * maxp + 1.5
    if name == "EDAC_TOP": ncol = 4
    items = []
    for k, (iname, cell, nets) in enumerate(b["inst"]):
        pins = Dz.CELLS[cell]["pins"] if cell in Dz.CELLS else Dz.BLOCKS[cell]["pins"]
        conn = " ".join("list(%s %s)" % (q(p), q(nt)) for p, nt in zip(pins, nets))
        items.append("list(%s %s %g %g list(%s))" % (q(iname), q(cell), 4.5 * (k % ncol), -rowh * (k // ncol), conn))
    pins = " ".join("list(%s %s)" % (q(p), q(pin_dir(name, p))) for p in b["pins"])
    return ['edacBlock(%s list(%s) list(%s) %s)' % (q(name), " ".join(items), pins, q(b["desc"]))]


SKILL_LIB = r'''
; ---------------------------------------------------------------- EDAC_HAMMING generator (generated)
edacLib = "EDAC_HAMMING"
unless(ddGetObj(edacLib)
  ddCreateLib(edacLib "/home/buet/EDAC_HAMMING")
  techBindTechFile(ddGetObj(edacLib) "gpdk090"))
procedure(edacPt(p) list(xCoord(p) yCoord(p)))
procedure(edacTermCenter(inst tname)
  let((tm fig bb)
    tm = car(setof(x inst~>master~>terminals x~>name == tname))
    fig = car(tm~>pins)~>fig
    unless(fig fig = car(car(tm~>pins)~>figs))
    bb = dbTransformBBox(fig~>bBox inst~>transform)
    list((xCoord(car(bb)) + xCoord(cadr(bb)))/2.0 (yCoord(car(bb)) + yCoord(cadr(bb)))/2.0)))
procedure(edacStub(cv inst tname net len)
  ; short wire leaving the terminal away from the instance centre, label at the far end
  let((c bb cx cy dx dy e w)
    c = edacTermCenter(inst tname)
    bb = inst~>bBox
    cx = (xCoord(car(bb)) + xCoord(cadr(bb)))/2.0  cy = (yCoord(car(bb)) + yCoord(cadr(bb)))/2.0
    dx = xCoord(c) - cx  dy = yCoord(c) - cy
    if(abs(dx) >= abs(dy) then
      e = list(xCoord(c) + if(dx >= 0 len -len) yCoord(c))
    else
      e = list(xCoord(c) yCoord(c) + if(dy >= 0 len -len)))
    w = car(schCreateWire(cv "draw" "full" list(c e) 0.0625 0.0625 0.0))
    errset(schCreateWireLabel(cv w e net "lowerCenter" "R0" "stick" 0.0625 nil))
    e))
procedure(edacPins(cv pins x0 y0 dy)
  let((y m e w)
    y = y0
    foreach(p pins
      m = case(cadr(p) ("input" "ipin") ("output" "opin") (t "iopin"))
      schCreatePin(cv dbOpenCellViewByType("basic" m "symbol") car(p) cadr(p) nil list(x0 y) "R0")
      e = list(x0 + 0.5 y)
      w = car(schCreateWire(cv "draw" "full" list(list(x0 + 0.0625 y) e) 0.0625 0.0625 0.0))
      errset(schCreateWireLabel(cv w e car(p) "lowerCenter" "R0" "stick" 0.0625 nil))
      y = y - dy)))
procedure(edacTitle(cv txt x y h)
  dbCreateLabel(cv list("text" "drawing") list(x y) txt "lowerLeft" "R0" "roman" h))
procedure(edacSymbol(name pins)
  ; simple box symbol: inputs left, outputs right, VDD top, GND bottom
  let((cv ins outs n h y)
    cv = dbOpenCellViewByType(edacLib name "symbol" "schematicSymbol" "w")
    ins = setof(p pins cadr(p) == "input")  outs = setof(p pins cadr(p) == "output")
    n = max(length(ins) length(outs) 1)
    h = 0.25 * n + 0.25
    dbCreateRect(cv list("device" "drawing") list(list(0 -h) list(1.5 0)))
    dbCreateRect(cv list("instance" "drawing") list(list(-0.25 -h-0.125) list(1.75 0.125)))
    dbCreateLabel(cv list("device" "label") list(0.75 -h/2) name "centerCenter" "R0" "stick" 0.09)
    dbCreateLabel(cv list("instance" "label") list(0 0.2) "[@instanceName]" "lowerLeft" "R0" "stick" 0.0625)
    y = -0.25
    foreach(p ins
      edacSymPin(cv car(p) "input" list(-0.25 y) list(0 y) "lowerLeft" list(0.05 y)) y = y - 0.25)
    y = -0.25
    foreach(p outs
      edacSymPin(cv car(p) "output" list(1.5 y) list(1.75 y) "lowerRight" list(1.45 y)) y = y - 0.25)
    foreach(p setof(p pins cadr(p) == "inputOutput")
      if(car(p) == "VDD" then edacSymPin(cv "VDD" "inputOutput" list(0.75 0) list(0.75 0.25) "upperCenter" list(0.75 -0.05))
      else edacSymPin(cv car(p) "inputOutput" list(0.75 -h) list(0.75 -h-0.25) "lowerCenter" list(0.75 -h+0.05))))
    dbSave(cv) dbClose(cv)))
procedure(edacSymPin(cv nm dir p1 p2 just lp)
  let((r net trm pin)
    dbCreateLine(cv list("pin" "drawing") list(p1 p2))
    r = dbCreateRect(cv list("pin" "drawing") list(list(xCoord(p2)-0.03 yCoord(p2)-0.03) list(xCoord(p2)+0.03 yCoord(p2)+0.03)))
    net = dbMakeNet(cv nm)
    trm = dbCreateTerm(net nm dir)
    pin = dbCreatePin(net r)
    dbCreateLabel(cv list("pin" "label") lp nm just "R0" "stick" 0.05)))
procedure(edacMosCell(name mos pins desc)
  let((cv m inst mast)
    cv = dbOpenCellViewByType(edacLib name "schematic" "schematic" "w")
    foreach(m mos
      mast = dbOpenCellViewByType("gpdk090" if(nth(1 m) == "n" "nmos1v" "pmos1v") "symbol")
      inst = dbCreateParamInst(cv mast nth(0 m) list(1.5 + nth(8 m) nth(9 m)) "R0" 1
               list(list("w" "string" nth(6 m)) list("l" "string" nth(7 m)) list("m" "string" "1")))
      edacStub(cv inst "D" nth(2 m) 0.375)
      edacStub(cv inst "G" nth(3 m) 0.375)
      edacStub(cv inst "S" nth(4 m) 0.375)
      edacStub(cv inst "B" nth(5 m) 0.375))
    edacPins(cv pins -1.5 3.5 0.5)
    edacTitle(cv strcat(name " - " desc) -1.5 5.0 0.15)
    edacTitle(cv "EDAC Hamming SEC-DED(13,8) - gpdk090 90nm - L=100n" -1.5 4.6 0.1)
    schCheck(cv) dbSave(cv) dbClose(cv)
    edacSymbol(name pins)
    printf("EDAC cell %s done\n" name)))
procedure(edacBlock(name insts pins desc)
  let((cv mast inst x y)
    cv = dbOpenCellViewByType(edacLib name "schematic" "schematic" "w")
    foreach(i insts
      mast = dbOpenCellViewByType(edacLib nth(1 i) "symbol")
      x = nth(2 i)  y = nth(3 i)
      inst = dbCreateInst(cv mast nth(0 i) list(x y) "R0")
      foreach(c nth(4 i) errset(edacStub(cv inst car(c) cadr(c) 0.5))))
    edacPins(cv pins -3.0 2.0 0.375)
    edacTitle(cv strcat(name " - " desc) -3.0 3.5 0.2)
    schCheck(cv) dbSave(cv) dbClose(cv)
    edacSymbol(name pins)
    printf("EDAC block %s done\n" name)))
procedure(edacShow(name)
  let((w)
    w = geOpen(?lib edacLib ?cell name ?view "schematic" ?mode "r")
    hiFit(w)))
'''


def main(out):
    L = [SKILL_LIB]
    for n in ORDER:
        L += emit_cell(n) if n in Dz.CELLS else emit_block(n)
    L.append('printf("EDAC_GEN_ALL_DONE\\n")')
    L.append('when(isFile("~/edac/show.il") load("~/edac/show.il"))')
    open(out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/edac/gen_edac.il")
    print("ok")
