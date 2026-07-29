#!/usr/bin/env python3
"""Remove de fs/stat.c os includes internos que o patch do susfs adiciona
INCONDICIONALMENTE:

    #include "internal.h"
    #include "mount.h"

Eles nao estao sob nenhum #ifdef, entao entram sempre - e mudam o que o
genksyms registra para os tipos alcancaveis a partir de struct inode, o que
alterou o CRC de generic_fillattr (usado pelo exfat.ko).

Ficaram sem uso depois que removemos o kstat.mnt_id: o unico consumidor era o
'struct mount *mnt' do vfs_statx, que tambem sai aqui.
"""
import io, sys

P = "/root/kbuild/kernel/fs/stat.c"
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
orig = s

for inc in ('\n#include "internal.h"\n#include "mount.h"\n',
            '#include "internal.h"\n#include "mount.h"\n'):
    if inc in s:
        s = s.replace(inc, "\n", 1)
        print("[+] includes internal.h/mount.h removidos")
        break
else:
    print("[=] includes ja removidos")

DECL = "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n\tstruct mount *mnt;\n#endif\n"
if DECL in s:
    s = s.replace(DECL, "", 1)
    print("[+] declaracao orfa 'struct mount *mnt' removida")
else:
    print("[=] declaracao orfa ja removida")

if s != orig:
    io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("")
print("conferencia:")
print('  include "mount.h"   :', '#include "mount.h"' in t)
print('  include "internal.h":', '#include "internal.h"' in t)
print("  struct mount usado  :", "struct mount" in t)
print("  susfs_def.h (mantido, usado por INODE_STATE_SUS_KSTAT):", "susfs_def.h" in t)
