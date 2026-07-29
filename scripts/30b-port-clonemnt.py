#!/usr/bin/env python3
"""Parte B do port: clone_mnt. (o guard anterior deu falso positivo porque
'is_current_ksu_domain' e substring do extern 'susfs_is_current_ksu_domain')"""
import io, re, sys

P = "/root/kbuild/kernel/fs/namespace.c"
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
rc = 0

MARKER = "\tbool is_current_ksu_domain = susfs_is_current_ksu_domain();"
if MARKER in s:
    print("[=] clone_mnt ja portado")
    sys.exit(0)

ZYG = """		mnt_ns = current->nsproxy->mnt_ns;
		if (mnt_ns) {
			get_mnt_ns(mnt_ns);
			rcu_read_lock();
			mnt_id = list_first_entry(&mnt_ns->list, struct mount, mnt_list)->mnt_id;
			list_for_each_entry_rcu(m, &mnt_ns->list, mnt_list) {
				if (m->mnt_id < DEFAULT_SUS_MNT_ID) {
					mnt_id++;
				}
			}
			WRITE_ONCE(mnt->mnt.susfs_mnt_id_backup, READ_ONCE(mnt->mnt_id));
			WRITE_ONCE(mnt->mnt_id, READ_ONCE(mnt_id));
			rcu_read_unlock();
			put_mnt_ns(mnt_ns);
		}
"""

a = ("\tstruct super_block *sb = old->mnt.mnt_sb;\n"
     "\tstruct mount *mnt;\n"
     "\tint err;\n"
     "\n"
     "\tmnt = alloc_vfsmnt(old->mnt_devname);\n")

if a not in s:
    print("[!] cabecalho do clone_mnt nao encontrado")
    sys.exit(1)

novo = ("\tstruct super_block *sb = old->mnt.mnt_sb;\n"
        "\tstruct mount *mnt;\n"
        "\tint err;\n"
        "\n"
        "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
        "\tstruct mount *m;\n"
        "\tstruct mnt_namespace *mnt_ns;\n"
        "\tint mnt_id;\n"
        + MARKER + "\n"
        "\tbool is_current_zygote_domain = susfs_is_current_zygote_domain();\n"
        "\n"
        "\t/* KSU: clone avulso => novo mnt_id sus; unshare => preserva o antigo.\n"
        "\t * Demais processos: se o mnt_id de origem ja e sus, gera outro sus. */\n"
        "\tif (unlikely(is_current_ksu_domain)) {\n"
        "\t\tif (!(flag & CL_COPY_MNT_NS)) {\n"
        "\t\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, 0);\n"
        "\t\t\tgoto bypass_orig_flow;\n"
        "\t\t}\n"
        "\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, old->mnt_id);\n"
        "\t\tif (mnt) {\n"
        "\t\t\tmnt->mnt.susfs_mnt_id_backup = DEFAULT_SUS_MNT_ID_FOR_KSU_PROC_UNSHARE;\n"
        "\t\t}\n"
        "\t\tgoto bypass_orig_flow;\n"
        "\t}\n"
        "\tif (old->mnt_id >= DEFAULT_SUS_MNT_ID) {\n"
        "\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, 0);\n"
        "\t\tgoto bypass_orig_flow;\n"
        "\t}\n"
        "\tmnt = alloc_vfsmnt(old->mnt_devname, false, 0);\n"
        "bypass_orig_flow:\n"
        "#else\n"
        "\tmnt = alloc_vfsmnt(old->mnt_devname);\n"
        "#endif\n")

s = s.replace(a, novo, 1)
print("[+] clone_mnt: alloc_vfsmnt portado (4 casos)")

# substitui o bloco de renumeracao que veio da variante errada (vfs_kern_mount)
m = re.search(
    r"#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
    r"\t// - If caller process is zygote.*?\n#endif\n", s, re.S)
if m is None:
    print("[!] bloco de renumeracao original nao encontrado no clone_mnt")
    rc = 1
else:
    correto = ("#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
               "\t// zygote + clone avulso (nao copy_tree): so reordena o mnt_id\n"
               "\tif (likely(is_current_zygote_domain) && !(flag & CL_COPY_MNT_NS)) {\n"
               + ZYG +
               "\t}\n"
               "#endif\n")
    s = s[:m.start()] + correto + s[m.end():]
    print("[+] clone_mnt: bloco de renumeracao trocado pela variante correta")

io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("")
print("conferencia:")
print("  alloc_vfsmnt de 1 arg restante :", len(re.findall(r"alloc_vfsmnt\([^,)]*\);", t)))
print("  alloc_vfsmnt de 3 args         :", len(re.findall(r"alloc_vfsmnt\([^)]*,[^)]*,[^)]*\)", t)))
print("  CL_COPY_MNT_NS usado           :", t.count("CL_COPY_MNT_NS"))
print("PORTB-RC=%d" % rc)
sys.exit(rc)
