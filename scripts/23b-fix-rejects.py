#!/usr/bin/env python3
"""Reaplica os 3 hunks que o script anterior pulou por falso 'ja aplicado'.
Agora cada edicao tem um marcador UNICO pra deteccao."""
import io, os, sys

K = "/root/kbuild/kernel"
rc = 0


def edit(rel, marker, old, new, label):
    global rc
    p = os.path.join(K, rel)
    with io.open(p, "r", encoding="utf-8", errors="surrogateescape") as f:
        s = f.read()
    if marker in s:
        print("[=] %-24s ja aplicado (marcador presente)" % label)
        return
    if old not in s:
        print("[!] %-24s ANCORA NAO ENCONTRADA" % label)
        rc = 1
        return
    s = s.replace(old, new, 1)
    with io.open(p, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(s)
    print("[+] %-24s aplicado" % label)


# namespace.c: include do susfs_def
edit(
    "fs/namespace.c",
    "susfs_def.h",
    "#include <linux/shmem_fs.h>\n",
    "#include <linux/shmem_fs.h>\n"
    "#if defined(CONFIG_KSU_SUSFS_SUS_MOUNT) || defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n",
    "namespace.c include",
)

# task_mmu.c: include
edit(
    "fs/proc/task_mmu.c",
    "susfs_def.h",
    "#include <linux/pkeys.h>\n",
    "#include <linux/pkeys.h>\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n",
    "task_mmu.c include",
)

# fd.c: seq_printf com 3 campos (formato da Motorola)
edit(
    "fs/proc/fd.c",
    "DEFAULT_SUS_MNT_ID",
    "\tseq_printf(m, \"pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\n\",\n"
    "\t\t   (long long)file->f_pos, f_flags,\n"
    "\t\t   real_mount(file->f_path.mnt)->mnt_id);\n",
    "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
    "\tmnt = real_mount(file->f_path.mnt);\n"
    "\tif (likely(current->susfs_task_state & TASK_STRUCT_NON_ROOT_USER_APP_PROC) &&\n"
    "\t\t\tmnt->mnt_id >= DEFAULT_SUS_MNT_ID) {\n"
    "\t\tfor (; mnt->mnt_id >= DEFAULT_SUS_MNT_ID; mnt = mnt->mnt_parent) { }\n"
    "\t}\n"
    "\tseq_printf(m, \"pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\n\",\n"
    "\t\t   (long long)file->f_pos, f_flags,\n"
    "\t\t   mnt->mnt_id);\n"
    "#else\n"
    "\tseq_printf(m, \"pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\n\",\n"
    "\t\t   (long long)file->f_pos, f_flags,\n"
    "\t\t   real_mount(file->f_path.mnt)->mnt_id);\n"
    "#endif\n",
    "fd.c seq_printf",
)

print("")
print("=== conferencia final ===")
checks = [
    ("include/linux/mount.h", "susfs_mnt_id_backup"),
    ("include/linux/sched.h", "susfs_task_state"),
    ("fs/namespace.c", "susfs_def.h"),
    ("fs/namespace.c", "extern bool susfs_is_current_ksu_domain"),
    ("fs/proc/task_mmu.c", "susfs_def.h"),
    ("fs/proc/fd.c", "DEFAULT_SUS_MNT_ID"),
    ("fs/susfs.c", "SUSFS"),
]
for rel, needle in checks:
    p = os.path.join(K, rel)
    ok = os.path.exists(p) and needle in io.open(p, encoding="utf-8", errors="surrogateescape").read()
    print("  %-24s %-42s %s" % (rel, needle, "OK" if ok else "FALTA"))
    if not ok:
        rc = 1

print("FIXREJ2-RC=%d" % rc)
sys.exit(rc)
