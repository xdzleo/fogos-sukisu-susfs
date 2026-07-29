#!/usr/bin/env python3
"""Aplica a mao os 4 hunks que o patch do susfs nao conseguiu encaixar na
arvore da Motorola. Nenhum deles e conflito real - so contexto diferente."""
import io, os, sys

K = "/root/kbuild/kernel"
rc = 0


def edit(rel, old, new, label):
    global rc
    p = os.path.join(K, rel)
    with io.open(p, "r", encoding="utf-8", errors="surrogateescape") as f:
        s = f.read()
    if new.strip().split("\n")[0] in s:
        print("[=] %-22s ja aplicado" % label)
        return
    if old not in s:
        print("[!] %-22s ANCORA NAO ENCONTRADA" % label)
        rc = 1
        return
    s = s.replace(old, new, 1)
    with io.open(p, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(s)
    print("[+] %-22s ok" % label)


# 1) include/linux/mount.h - struct vfsmount tem 'void *data' depois do RESERVE(4)
edit(
    "include/linux/mount.h",
    "\tANDROID_KABI_RESERVE(4);\n\tvoid *data;\n",
    "#ifdef CONFIG_KSU_SUSFS\n"
    "\tANDROID_KABI_USE(4, u64 susfs_mnt_id_backup);\n"
    "#else\n"
    "\tANDROID_KABI_RESERVE(4);\n"
    "#endif\n"
    "\tvoid *data;\n",
    "mount.h vfsmount",
)

# 2a) fs/namespace.c - include do susfs_def
edit(
    "fs/namespace.c",
    "#include <linux/shmem_fs.h>\n",
    "#include <linux/shmem_fs.h>\n"
    "#if defined(CONFIG_KSU_SUSFS_SUS_MOUNT) || defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n",
    "namespace.c include",
)

# 2b) fs/namespace.c - externs e IDAs
edit(
    "fs/namespace.c",
    "/* Maximum number of mounts in a mount namespace */\n",
    "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
    "extern bool susfs_is_current_ksu_domain(void);\n"
    "extern bool susfs_is_current_zygote_domain(void);\n"
    "\n"
    "static DEFINE_IDA(susfs_mnt_id_ida);\n"
    "static DEFINE_IDA(susfs_mnt_group_ida);\n"
    "\n"
    "#define CL_ZYGOTE_COPY_MNT_NS BIT(24) /* used by copy_mnt_ns() */\n"
    "#define CL_COPY_MNT_NS BIT(25) /* used by copy_mnt_ns() */\n"
    "#endif\n"
    "\n"
    "#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_KSU_DEFAULT_MOUNT\n"
    "extern void susfs_auto_add_sus_ksu_default_mount(const char __user *to_pathname);\n"
    "bool susfs_is_auto_add_sus_ksu_default_mount_enabled = true;\n"
    "#endif\n"
    "#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_BIND_MOUNT\n"
    "extern int susfs_auto_add_sus_bind_mount(const char *pathname, struct path *path_target);\n"
    "bool susfs_is_auto_add_sus_bind_mount_enabled = true;\n"
    "#endif\n"
    "#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_TRY_UMOUNT_FOR_BIND_MOUNT\n"
    "extern void susfs_auto_add_try_umount_for_bind_mount(struct path *path);\n"
    "bool susfs_is_auto_add_try_umount_for_bind_mount_enabled = true;\n"
    "#endif\n"
    "\n"
    "/* Maximum number of mounts in a mount namespace */\n",
    "namespace.c externs",
)

# 3) fs/proc/task_mmu.c - include
edit(
    "fs/proc/task_mmu.c",
    "#include <linux/pkeys.h>\n",
    "#include <linux/pkeys.h>\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n",
    "task_mmu.c include",
)

# 4) fs/proc/fd.c - a versao da Motorola imprime 3 campos (sem ino),
#    entao a variante do susfs foi reescrita pra esse formato.
edit(
    "fs/proc/fd.c",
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

# sanidade: ANDROID_KABI_USE existe nesta arvore?
kabi = os.path.join(K, "include/linux/android_kabi.h")
if os.path.exists(kabi):
    txt = io.open(kabi, encoding="utf-8", errors="surrogateescape").read()
    print("ANDROID_KABI_USE definido: %s" % ("sim" if "define ANDROID_KABI_USE" in txt else "NAO"))
else:
    print("[!] include/linux/android_kabi.h nao existe")
    rc = 1

print("FIXREJ-RC=%d" % rc)
sys.exit(rc)
