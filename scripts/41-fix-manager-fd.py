#!/usr/bin/env python3
"""App do SukiSU mostra "Sem suporte" com CONFIG_KSU_SUSFS=y.

Causa: nesse modo o fd do driver e instalado por ksu_handle_setresuid(), cuja
PRIMEIRA linha e:

    if (!susfs_is_sid_equal(current_cred(), susfs_zygote_sid))
        return 0;

susfs_zygote_sid so e preenchido quando o userspace do susfs configura o
kernel. Sem isso a funcao retorna antes de chegar no ramo do gerenciador, e o
app nunca recebe o fd - mesmo com o root funcionando (zygisk injeta e o PIF
roda normalmente).

Correcao: no nosso shim LSM, tratar o gerenciador ANTES de delegar, do mesmo
jeito que faz a variante sem SUSFS.
"""
import io, sys

P = "/root/kbuild/kernel/KernelSU/kernel/hook/lsm_hook.c"
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()

OLD = """static int ksu_task_fix_setuid(struct cred *new, const struct cred *old, int flags)
{
    if (unlikely(!new || !old))
        return 0;

    return ksu_handle_setresuid(new->uid.val, new->euid.val, new->suid.val);
}"""

NEW = """static int ksu_task_fix_setuid(struct cred *new, const struct cred *old, int flags)
{
    if (unlikely(!new || !old))
        return 0;

    /* O gerenciador precisa do fd independentemente do gate de zygote-sid do
     * susfs (susfs_zygote_sid so e preenchido pelo userspace do susfs, que
     * pode nunca rodar). Mesmo tratamento da variante sem SUSFS. */
    if (unlikely(is_uid_manager(new->uid.val))) {
        disable_seccomp();
        pr_info("install fd for manager: %d\\n", new->uid.val);
        ksu_install_fd();
        return 0;
    }

    return ksu_handle_setresuid(new->uid.val, new->euid.val, new->suid.val);
}"""

if "install fd for manager" in s and "ksu_handle_setresuid(new->uid.val" in s:
    print("[=] ja corrigido")
    sys.exit(0)

if OLD not in s:
    print("[!] shim nao encontrado no formato esperado")
    sys.exit(1)

s = s.replace(OLD, NEW, 1)
io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
print("[+] shim agora instala o fd do gerenciador antes do gate do susfs")

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("conferencia: is_uid_manager no shim =", "is_uid_manager(new->uid.val)" in t)
