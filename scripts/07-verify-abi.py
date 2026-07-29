#!/usr/bin/env python3
"""Verifica se o kernel novo e ABI-compativel com os .ko do vendor do aparelho.

Reproduz exatamente o que o kernel checa em tempo de insmod:
  1) vermagic do .ko == UTS_RELEASE + flags do kernel novo
  2) todo simbolo em __versions do .ko que venha DO KERNEL existe no
     Module.symvers com o MESMO CRC
     (simbolos providos por outro .ko do vendor nao dependem do nosso kernel)

struct modversion_info { unsigned long crc; char name[MODULE_NAME_LEN]; }
com MODULE_NAME_LEN = 64 - sizeof(unsigned long) = 56  =>  entrada de 64 bytes.
"""
import os, struct, sys, glob

OUT = "/root/kbuild/out"
KODIR = "/mnt/c/MotoG34Root/device/vendor_modules/vmods"

NAME_LEN = 56
ENT = 8 + NAME_LEN


def elf_sections(data):
    if data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError("nao e ELF64")
    e_shoff, = struct.unpack_from("<Q", data, 0x28)
    e_shentsize, = struct.unpack_from("<H", data, 0x3A)
    e_shnum, = struct.unpack_from("<H", data, 0x3C)
    e_shstrndx, = struct.unpack_from("<H", data, 0x3E)

    raw = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = \
            struct.unpack_from("<IIQQQQIIQQ", data, off)
        raw.append(dict(name=name, type=typ, offset=offset, size=size,
                        link=link, entsize=entsize))

    strtab = data[raw[e_shstrndx]["offset"]:
                  raw[e_shstrndx]["offset"] + raw[e_shstrndx]["size"]]
    out = {}
    for i, s in enumerate(raw):
        end = strtab.find(b"\x00", s["name"])
        s["idx"] = i
        out[strtab[s["name"]:end].decode()] = s
    return out, raw


def ko_info(path):
    with open(path, "rb") as f:
        data = f.read()
    secs, raw = elf_sections(data)

    vermagic = None
    if ".modinfo" in secs:
        s = secs[".modinfo"]
        for item in data[s["offset"]:s["offset"] + s["size"]].split(b"\x00"):
            if item.startswith(b"vermagic="):
                vermagic = item[9:].decode()

    needs = []
    if "__versions" in secs:
        s = secs["__versions"]
        blob = data[s["offset"]:s["offset"] + s["size"]]
        for i in range(0, len(blob) - ENT + 1, ENT):
            crc, = struct.unpack_from("<Q", blob, i)
            nm = blob[i + 8:i + 8 + NAME_LEN].split(b"\x00")[0]
            try:
                nm = nm.decode("ascii")
            except UnicodeDecodeError:
                continue
            if nm:
                needs.append((nm, crc & 0xFFFFFFFF))

    # simbolos que ESTE modulo exporta (para outros modulos)
    exports = set()
    if ".symtab" in secs:
        st = secs[".symtab"]
        strt = raw[st["link"]]
        sdata = data[strt["offset"]:strt["offset"] + strt["size"]]
        n = st["size"] // 24
        for i in range(n):
            off = st["offset"] + i * 24
            nameoff, = struct.unpack_from("<I", data, off)
            end = sdata.find(b"\x00", nameoff)
            nm = sdata[nameoff:end].decode(errors="replace")
            if nm.startswith("__ksymtab_"):
                exports.add(nm[len("__ksymtab_"):])
    return vermagic, needs, exports


# ---------- kernel novo ----------
sv_path = os.path.join(OUT, "Module.symvers")
symvers = {}
with open(sv_path) as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2:
            try:
                symvers[p[1]] = int(p[0], 16) & 0xFFFFFFFF
            except ValueError:
                pass

kernel_release = open(os.path.join(OUT, "include/config/kernel.release")).read().strip()

print("kernel novo   : %s" % kernel_release)
print("Module.symvers: %d simbolos exportados" % len(symvers))
print("")

kos = sorted(glob.glob(os.path.join(KODIR, "*.ko")))
infos = {}
for p in kos:
    infos[os.path.basename(p)] = ko_info(p)

# tudo que os proprios modulos do vendor exportam entre si
mod_exports = set()
for vm, needs, exp in infos.values():
    mod_exports |= exp

bad_vermagic, missing, crcbad = [], {}, {}
inter_mod = 0
total = 0

for name, (vm, needs, exp) in sorted(infos.items()):
    if vm and not vm.startswith(kernel_release + " "):
        bad_vermagic.append((name, vm))
    for s, crc in needs:
        total += 1
        if s in symvers:
            if symvers[s] != crc:
                crcbad.setdefault(s, []).append((name, crc, symvers[s]))
        elif s in mod_exports:
            inter_mod += 1          # resolvido por outro .ko do vendor
        else:
            missing.setdefault(s, []).append(name)

print("modulos analisados        : %d" % len(infos))
print("referencias de simbolo    : %d" % total)
print("  resolvidas pelo kernel  : %d" % (total - inter_mod - sum(len(v) for v in missing.values())))
print("  entre modulos do vendor : %d" % inter_mod)
print("")
print("vermagic divergente       : %d" % len(bad_vermagic))
for n, vm in bad_vermagic[:5]:
    print("   %-28s %s" % (n, vm))
print("simbolos ausentes         : %d" % len(missing))
for s in list(missing)[:20]:
    print("   %-42s (ex: %s)" % (s, missing[s][0]))
print("simbolos com CRC diferente: %d" % len(crcbad))
for s in list(crcbad)[:20]:
    n, want, got = crcbad[s][0]
    print("   %-42s .ko quer 0x%08x, kernel tem 0x%08x  (%s)" % (s, want, got, n))

print("")
if not bad_vermagic and not missing and not crcbad:
    print("VEREDITO: OK - os %d modulos do vendor carregam neste kernel" % len(infos))
    sys.exit(0)
print("VEREDITO: INCOMPATIVEL - NAO FLASHAR")
sys.exit(1)
