#!/usr/bin/env python3
import io, sys

P = "/root/kbuild/kernel/fs/namespace.c"
MARKER = "extern bool susfs_is_current_ksu_domain"
ANCHOR = "/* Maximum number of mounts in a mount namespace */\n"

BLOCK = """#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
extern bool susfs_is_current_ksu_domain(void);
extern bool susfs_is_current_zygote_domain(void);

static DEFINE_IDA(susfs_mnt_id_ida);
static DEFINE_IDA(susfs_mnt_group_ida);

#define CL_ZYGOTE_COPY_MNT_NS BIT(24) /* used by copy_mnt_ns() */
#define CL_COPY_MNT_NS BIT(25) /* used by copy_mnt_ns() */
#endif

#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_KSU_DEFAULT_MOUNT
extern void susfs_auto_add_sus_ksu_default_mount(const char __user *to_pathname);
bool susfs_is_auto_add_sus_ksu_default_mount_enabled = true;
#endif
#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_BIND_MOUNT
extern int susfs_auto_add_sus_bind_mount(const char *pathname, struct path *path_target);
bool susfs_is_auto_add_sus_bind_mount_enabled = true;
#endif
#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_TRY_UMOUNT_FOR_BIND_MOUNT
extern void susfs_auto_add_try_umount_for_bind_mount(struct path *path);
bool susfs_is_auto_add_try_umount_for_bind_mount_enabled = true;
#endif

"""

s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
if MARKER in s:
    print("[=] ja aplicado")
    sys.exit(0)
if ANCHOR not in s:
    print("[!] ancora nao encontrada")
    sys.exit(1)

s = s.replace(ANCHOR, BLOCK + ANCHOR, 1)
io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
print("[+] externs inseridos")
print("conferencia:", MARKER in io.open(P, encoding="utf-8", errors="surrogateescape").read())
