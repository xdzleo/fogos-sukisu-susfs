#!/usr/bin/env python3
"""Port a mao do SUS_MOUNT para a arvore da Motorola.

O patch do susfs foi escrito contra o 5.4 antigo, onde a alocacao de mount
ficava em vfs_kern_mount(type, flags, name, data). A Motorola ja usa a versao
refatorada, vfs_create_mount(struct fs_context *fc), entao 3 hunks nao
encaixaram. Aqui eles sao reescritos para as funcoes reais, preservando a
semantica original:

  A) copy_mnt_ns : marcar copy_flags com CL_COPY_MNT_NS (e o que permite ao
     clone_mnt distinguir copy_tree() de clone avulso)
  B) clone_mnt   : declaracoes + logica de 4 casos do alloc_vfsmnt, e troca do
     bloco de renumeracao que caiu ali (veio da variante do vfs_kern_mount,
     sem a condicao !(flag & CL_COPY_MNT_NS))
  C) vfs_create_mount : declaracoes + alloc_vfsmnt condicional + bloco de
     renumeracao do zygote
"""
import io, re, sys

P = "/root/kbuild/kernel/fs/namespace.c"
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
orig = s
rc = 0


def need(cond, msg):
    global rc
    if not cond:
        print("[!] %s" % msg)
        rc = 1
    return cond


ZYGOTE_BLOCK_BODY = """		mnt_ns = current->nsproxy->mnt_ns;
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

# ---------------- A) copy_mnt_ns ----------------
if "copy_flags |= CL_COPY_MNT_NS;" in s:
    print("[=] A copy_mnt_ns ja marcado")
else:
    a = "\tnew = copy_tree(old, old->mnt.mnt_root, copy_flags);\n"
    if need(a in s, "A: ancora do copy_tree nao encontrada"):
        s = s.replace(
            a,
            "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
            "\t// Always let clone_mnt() in copy_tree() know it is from copy_mnt_ns()\n"
            "\tcopy_flags |= CL_COPY_MNT_NS;\n"
            "#endif\n"
            + a,
            1,
        )
        print("[+] A copy_mnt_ns: CL_COPY_MNT_NS marcado")

# ---------------- B) clone_mnt ----------------
if "is_current_ksu_domain" in s:
    print("[=] B clone_mnt ja portado")
else:
    a = ("static struct mount *clone_mnt(struct mount *old, struct dentry *root,\n"
         "\t\t\t\t\tint flag)\n"
         "{\n"
         "\tstruct super_block *sb = old->mnt.mnt_sb;\n"
         "\tstruct mount *mnt;\n"
         "\tint err;\n"
         "\n"
         "\tmnt = alloc_vfsmnt(old->mnt_devname);\n")
    if need(a in s, "B: cabecalho do clone_mnt nao encontrado"):
        novo = ("static struct mount *clone_mnt(struct mount *old, struct dentry *root,\n"
                "\t\t\t\t\tint flag)\n"
                "{\n"
                "\tstruct super_block *sb = old->mnt.mnt_sb;\n"
                "\tstruct mount *mnt;\n"
                "\tint err;\n"
                "\n"
                "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
                "\tstruct mount *m;\n"
                "\tstruct mnt_namespace *mnt_ns;\n"
                "\tint mnt_id;\n"
                "\tbool is_current_ksu_domain = susfs_is_current_ksu_domain();\n"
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
        print("[+] B clone_mnt: alloc_vfsmnt portado")

        # troca o bloco de renumeracao que caiu aqui pela variante do clone_mnt
        m = re.search(
            r"#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
            r"\t// - If caller process is zygote.*?\n#endif\n",
            s, re.S)
        if need(m is not None, "B: bloco de renumeracao nao encontrado no clone_mnt"):
            correto = ("#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
                       "\t// zygote e clone avulso (nao copy_tree): so reordena o mnt_id\n"
                       "\tif (likely(is_current_zygote_domain) && !(flag & CL_COPY_MNT_NS)) {\n"
                       + ZYGOTE_BLOCK_BODY +
                       "\t}\n"
                       "#endif\n")
            s = s[:m.start()] + correto + s[m.end():]
            print("[+] B clone_mnt: bloco de renumeracao corrigido")

# ---------------- C) vfs_create_mount ----------------
if "// vfs_create_mount: susfs" in s:
    print("[=] C vfs_create_mount ja portado")
else:
    a = ("\tstruct mount *mnt;\n"
         "\tstruct super_block *sb;\n"
         "\n"
         "\tif (!fc->root)\n"
         "\t\treturn ERR_PTR(-EINVAL);\n"
         "\tsb = fc->root->d_sb;\n"
         "\n"
         "\tmnt = alloc_vfsmnt(fc->source ?: \"none\");\n")
    if need(a in s, "C: cabecalho do vfs_create_mount nao encontrado"):
        novo = ("\tstruct mount *mnt;\n"
                "\tstruct super_block *sb;\n"
                "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
                "\t// vfs_create_mount: susfs\n"
                "\tstruct mount *m;\n"
                "\tstruct mnt_namespace *mnt_ns;\n"
                "\tint mnt_id;\n"
                "#endif\n"
                "\n"
                "\tif (!fc->root)\n"
                "\t\treturn ERR_PTR(-EINVAL);\n"
                "\tsb = fc->root->d_sb;\n"
                "\n"
                "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
                "\t// mount novo: so interessa quando quem monta e o KSU\n"
                "\tif (unlikely(susfs_is_current_ksu_domain())) {\n"
                "\t\tmnt = alloc_vfsmnt(fc->source ?: \"none\", true, 0);\n"
                "\t\tgoto bypass_orig_flow;\n"
                "\t}\n"
                "\tmnt = alloc_vfsmnt(fc->source ?: \"none\", false, 0);\n"
                "bypass_orig_flow:\n"
                "#else\n"
                "\tmnt = alloc_vfsmnt(fc->source ?: \"none\");\n"
                "#endif\n")
        s = s.replace(a, novo, 1)
        print("[+] C vfs_create_mount: alloc_vfsmnt portado")

        a2 = ("\tmnt->mnt.mnt_root\t= dget(fc->root);\n"
              "\tmnt->mnt_mountpoint\t= mnt->mnt.mnt_root;\n"
              "\tmnt->mnt_parent\t\t= mnt;\n")
        if need(a2 in s, "C: ancora do mnt_parent nao encontrada"):
            s = s.replace(
                a2,
                a2 +
                "\n#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
                "\t// zygote monta normal: calcula o proximo mnt_id falso disponivel\n"
                "\tif (susfs_is_current_zygote_domain()) {\n"
                + ZYGOTE_BLOCK_BODY +
                "\t}\n"
                "#endif\n",
                1,
            )
            print("[+] C vfs_create_mount: bloco de renumeracao inserido")

if s != orig:
    io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)

print("PORT-RC=%d" % rc)
sys.exit(rc)
