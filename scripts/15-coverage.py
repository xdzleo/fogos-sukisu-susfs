#!/usr/bin/env python3
"""Compara os simbolos EXPORTADOS pelo vmlinux de fabrica (via /proc/kallsyms do
aparelho) com os do kernel que compilamos. Pega subsistema faltando inteiro,
que a checagem de modulos nao pega."""
import re, sys, collections

STOCK = "/mnt/c/MotoG34Root/device/ksymtab.txt"
SYMVERS = "/root/kbuild/out/Module.symvers"

stock_vmlinux = set()
stock_module = collections.defaultdict(set)

for line in open(STOCK, errors="replace"):
    line = line.rstrip("\n")
    m = re.match(r"^\S+\s+\S+\s+__ksymtab_(\S+?)(?:\s+\[(\S+)\])?$", line)
    if not m:
        continue
    name, mod = m.group(1), m.group(2)
    if mod:
        stock_module[mod].add(name)
    else:
        stock_vmlinux.add(name)

ours = set()
for line in open(SYMVERS):
    p = line.rstrip("\n").split("\t")
    if len(p) >= 2:
        ours.add(p[1])

print("exportados pelo vmlinux de fabrica : %d" % len(stock_vmlinux))
print("exportados por modulos carregados  : %d (em %d modulos)"
      % (sum(len(v) for v in stock_module.values()), len(stock_module)))
print("exportados pelo kernel novo        : %d" % len(ours))
print("")

missing = sorted(stock_vmlinux - ours)
extra = sorted(ours - stock_vmlinux)

print("no stock e NAO no novo : %d" % len(missing))
print("no novo e NAO no stock : %d" % len(extra))
print("")

# agrupa os faltantes por prefixo, pra ver se sumiu subsistema inteiro
if missing:
    groups = collections.Counter()
    for s in missing:
        groups[re.split(r"[_]", s)[0][:14]] += 1
    print("--- faltantes por prefixo (top 25) ---")
    for pref, n in groups.most_common(25):
        print("   %-18s %d" % (pref, n))
    print("")
    print("--- amostra de 40 ---")
    for s in missing[:40]:
        print("   %s" % s)

print("")
CRIT = ["dsi_panel", "dsi_display", "sde_", "msm_drm", "dsi_ctrl", "msm_vidc",
        "touch_set_state", "ts_mmi", "kgsl", "mdss"]
print("--- subsistemas criticos ---")
for c in CRIT:
    a = len([s for s in stock_vmlinux if c in s])
    b = len([s for s in ours if c in s])
    flag = "OK " if b >= a else "!! "
    print("   %s%-18s stock=%-5d novo=%d" % (flag, c, a, b))
