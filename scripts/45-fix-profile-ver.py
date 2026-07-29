#!/usr/bin/env python3
"""Conceder root a um app falha com:

    KernelSU: Unsupported profile version: 3
    KernelSU: Failed to set app profile: invalid profile!

O gerenciador v4.1.3 manda app_profile na versao 3; este kernel (branch
builtin) define KSU_APP_PROFILE_VER 4 e a validacao exige igualdade exata.

Nao e bug do susfs - e mismatch de UAPI entre o APK e o snapshot do kernel;
so nao tinha aparecido porque nenhuma concessao havia sido tentada.

O kernel JA sabe migrar perfis antigos: ksu_load_allow_list() le perfis v2/v3
do disco e chama migrate_profile() antes de aplicar. A diferenca v3->v4 e
apenas o campo 'flags' no fim de root_profile. Aqui aplicamos a MESMA migracao
no caminho que vem do gerenciador.

migrate_profile() e static em policy/allowlist.c, que o ksu.c inclui ANTES de
supercall/dispatch.c no unity build - entao esta visivel.
"""
import io, sys

P = "/root/kbuild/kernel/KernelSU/kernel/supercall/dispatch.c"
MARK = "PROFILE_VER_MIGRATE"

s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
if MARK in s:
    print("[=] ja aplicado")
    sys.exit(0)

OLD = """    if (copy_from_user(&cmd, arg, sizeof(cmd))) {
        pr_err("set_app_profile: copy_from_user failed\\n");
        return -EFAULT;
    }

    ret = ksu_set_app_profile(&cmd.profile);"""

NEW = """    if (copy_from_user(&cmd, arg, sizeof(cmd))) {
        pr_err("set_app_profile: copy_from_user failed\\n");
        return -EFAULT;
    }

    /* """ + MARK + """: gerenciador mais antigo que o kernel manda perfil v2/v3,
     * que e a struct v4 sem o campo 'flags'. Mesma migracao que o kernel ja
     * faz ao carregar a allowlist do disco. */
    if (cmd.profile.version >= 2 && cmd.profile.version < KSU_APP_PROFILE_VER) {
        u32 old_ver = cmd.profile.version;

        cmd.profile.rp_config.profile.flags = 0;
        migrate_profile(old_ver, &cmd.profile);
        pr_info("migrated app_profile v%u -> v%u for %s\\n", old_ver,
                cmd.profile.version, cmd.profile.key);
    }

    ret = ksu_set_app_profile(&cmd.profile);"""

if OLD not in s:
    print("[!] ancora nao encontrada em do_set_app_profile")
    sys.exit(1)

s = s.replace(OLD, NEW, 1)
io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
print("[+] migracao de versao aplicada em do_set_app_profile")

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("conferencia:", MARK in t and "migrate_profile(old_ver" in t)
