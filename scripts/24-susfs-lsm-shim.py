#!/usr/bin/env python3
"""Com CONFIG_KSU_SUSFS=y o SukiSU 'builtin' troca ksu_task_fix_setuid por
ksu_handle_setresuid() - e deixa a funcao SEM CHAMADOR, alem de remover o
LSM_HOOK_INIT(task_fix_setuid) do array.

Resultado se ficar assim: nao ha umount de modulos por app, o gerenciador nao
recebe o fd por esse caminho e o seccomp nao e liberado. Ou seja, o SUSFS
entraria justamente as custas da ocultacao que ele deveria reforcar.

Religamos pelo mesmo hook LSM que ja funciona no modo sem SUSFS - as
semanticas batem: em task_fix_setuid o current_cred() ainda e o do zygote
(que e o que ksu_handle_setresuid quer checar) e current_uid() ainda e o uid
antigo (o que ksu_handle_umount espera).
"""
import io, sys

P = "/root/kbuild/kernel/KernelSU/kernel/hook/lsm_hook.c"
MARK = "/* shim: religa ksu_handle_setresuid no hook LSM */"

SHIM = """
%s
static int ksu_task_fix_setuid(struct cred *new, const struct cred *old, int flags)
{
    if (unlikely(!new || !old))
        return 0;

    return ksu_handle_setresuid(new->uid.val, new->euid.val, new->suid.val);
}
""" % MARK

ANCHOR_END_SUSFS = "    return 0;\n}\n#else\nstatic int ksu_task_fix_setuid(struct cred *new, const struct cred *old, int flags)\n"

OLD_ARRAY = """#ifndef CONFIG_KSU_SUSFS
    LSM_HOOK_INIT(task_fix_setuid, ksu_task_fix_setuid),
#endif
"""
NEW_ARRAY = """    LSM_HOOK_INIT(task_fix_setuid, ksu_task_fix_setuid),
"""

s = io.open(P, encoding="utf-8", errors="surrogateescape").read()

if MARK in s:
    print("[=] shim ja aplicado")
else:
    if ANCHOR_END_SUSFS not in s:
        print("[!] ancora do #else nao encontrada")
        sys.exit(1)
    # insere o shim logo antes do #else (fim do bloco CONFIG_KSU_SUSFS)
    s = s.replace(
        "    return 0;\n}\n#else\n",
        "    return 0;\n}\n" + SHIM + "#else\n",
        1,
    )
    print("[+] shim inserido")

if OLD_ARRAY in s:
    s = s.replace(OLD_ARRAY, NEW_ARRAY, 1)
    print("[+] hook registrado incondicionalmente")
elif NEW_ARRAY in s and "#ifndef CONFIG_KSU_SUSFS" not in s.split("ksu_hooks[]")[1][:300]:
    print("[=] array ja ajustado")
else:
    print("[!] nao consegui ajustar o array de hooks")
    sys.exit(1)

io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("")
print("conferencia:")
print("  shim presente          :", MARK in t)
print("  hook sem #ifndef       :", "#ifndef CONFIG_KSU_SUSFS\n    LSM_HOOK_INIT" not in t)
print("  ksu_task_fix_setuid x2 :", t.count("static int ksu_task_fix_setuid"))
