#!/usr/bin/env python3
"""Tira o 'u64 mnt_id' que o susfs adiciona na struct kstat.

Por que da pra tirar sem perder nada: esse campo existe para o statx()
reportar STATX_MNT_ID, recurso que so entrou no Linux 5.8. Este kernel e 5.4:
nao ha STATX_MNT_ID no uapi nem no cp_statx(), e o patch do susfs nao adiciona
esse plumbing. Ou seja, o campo e escrito em vfs_statx() e NUNCA lido.

Por que precisa sair: kstat nao tem reserva ANDROID_KABI, entao o campo cresce
a struct de verdade e o genksyms recalcula CRC em cascata - o que faria os 64
.ko pre-compilados do vendor serem recusados no boot.

Tambem restaura o path_put(&path) que o patch deixa de fora no ramo
CONFIG_KSU_SUSFS_SUS_MOUNT (vazamento de refcount do mount no upstream).
"""
import io, sys

K = "/root/kbuild/kernel"
rc = 0

# ---- 1. remover o campo da struct kstat ----
P = K + "/include/linux/stat.h"
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
if "\tu64\t\tmnt_id;\n" in s:
    s = s.replace("\tu64\t\tmnt_id;\n", "", 1)
    io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] kstat: campo mnt_id removido")
elif "mnt_id" in s:
    print("[!] kstat tem mnt_id com formatacao inesperada")
    rc = 1
else:
    print("[=] kstat ja sem mnt_id")

# ---- 2. remover o unico uso, e devolver o path_put ----
P = K + "/fs/stat.c"
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()

OLD = """#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
	mnt = real_mount(path.mnt);
	if (likely(susfs_is_current_non_root_user_app_proc())) {
		for (; mnt->mnt_id >= DEFAULT_SUS_MNT_ID; mnt = mnt->mnt_parent) {}
	}
	stat->mnt_id = mnt->mnt_id;
#else
	path_put(&path);
#endif
"""
NEW = """	/* susfs upstream escreve stat->mnt_id aqui para o statx() reportar
	 * STATX_MNT_ID; isso so existe em 5.8+. Neste 5.4 o campo seria escrito
	 * e nunca lido, e adiciona-lo a kstat quebraria o CRC dos modulos
	 * pre-compilados do vendor. O path_put e mantido - o ramo SUS_MOUNT do
	 * upstream o omite, o que vaza a referencia do mount. */
	path_put(&path);
"""

if OLD in s:
    s = s.replace(OLD, NEW, 1)
    io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] fs/stat.c: uso removido e path_put restaurado")
elif "stat->mnt_id" in s:
    print("[!] fs/stat.c tem stat->mnt_id com contexto diferente do esperado")
    rc = 1
else:
    print("[=] fs/stat.c ja ajustado")

# a declaracao 'struct mount *mnt;' em vfs_statx fica sem uso -> remover
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
DECL = "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n\tstruct mount *mnt;\n#endif\n"
if DECL in s and "stat->mnt_id" not in s:
    # so remove se de fato nao ha mais uso de 'mnt' nessa funcao
    i = s.find("int vfs_statx(")
    j = s.find("\n}\n", i)
    corpo = s[i:j]
    if corpo.count("mnt") <= corpo.count("mnt_id") + 2 and "mnt =" not in corpo:
        s = s.replace(DECL, "", 1)
        io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
        print("[+] fs/stat.c: declaracao orfa removida")
    else:
        print("[=] declaracao 'mnt' ainda usada, mantida")

print("")
print("conferencia:")
t = io.open(K + "/include/linux/stat.h", encoding="utf-8", errors="surrogateescape").read()
print("  kstat com mnt_id :", "mnt_id" in t)
t = io.open(K + "/fs/stat.c", encoding="utf-8", errors="surrogateescape").read()
print("  stat->mnt_id     :", "stat->mnt_id" in t)
print("  path_put presente:", t.count("path_put(&path);"))
print("DROP-RC=%d" % rc)
sys.exit(rc)
