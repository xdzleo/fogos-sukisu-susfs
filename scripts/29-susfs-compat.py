#!/usr/bin/env python3
"""Camada de compatibilidade entre o SukiSU 'builtin' (escrito contra o susfs
da linha GKI, ~2.x) e o susfs 1.5.9 do branch kernel-5.4.

3 frentes:
  1. constantes que o dispatch usa e o 1.5.9 nao define (valores tirados do
     susfs_def.h do proprio SukiSU, branch gki-android12-5.10, entao o
     protocolo com o userspace continua batendo);
  2. funcoes ausentes -> fs/susfs_compat.c (starts_with/ends_with sao helpers
     de string de verdade; o resto e no-op seguro);
  3. convencao de ponteiro: o dispatch tem 'void __user **arg' e o 1.5.9
     espera o ponteiro direto -> passar '*arg'.
"""
import io, os, re, sys

K = "/root/kbuild/kernel"
rc = 0

# ---------------- 1. constantes ----------------
DEF = os.path.join(K, "include/linux/susfs_def.h")
MARK = "/* --- compat SukiSU builtin --- */"
CONSTS = """
%s
/* valores do susfs_def.h do SukiSU (branch gki-android12-5.10) */
#define SUSFS_MAGIC 0xFAFAFAFA
#define CMD_SUSFS_HIDE_SUS_MNTS_FOR_NON_SU_PROCS CMD_SUSFS_HIDE_SUS_MNTS_FOR_ALL_PROCS
#define CMD_SUSFS_ENABLE_AVC_LOG_SPOOFING 0x60010
#define CMD_SUSFS_ADD_SUS_PATH_LOOP 0x55553
#define CMD_SUSFS_ADD_SUS_MAP 0x60020
""" % MARK

s = io.open(DEF, encoding="utf-8", errors="surrogateescape").read()
if MARK in s:
    print("[=] constantes ja definidas")
else:
    # antes do #endif final
    i = s.rstrip().rfind("#endif")
    if i < 0:
        print("[!] susfs_def.h sem #endif final")
        rc = 1
    else:
        s = s[:i] + CONSTS + "\n" + s[i:]
        io.open(DEF, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
        print("[+] constantes adicionadas em susfs_def.h")

# ---------------- 2. funcoes ----------------
COMPAT_C = r"""// SPDX-License-Identifier: GPL-2.0
/*
 * Compat SukiSU 'builtin' <-> susfs 1.5.9 (branch kernel-5.4).
 *
 * O SukiSU builtin foi escrito contra o susfs da linha GKI. Estas funcoes
 * existem la e nao no 1.5.9. As duas primeiras sao helpers de string reais;
 * as demais sao no-op deliberado - nenhuma delas participa do caminho de
 * ocultacao (sus_path/sus_mount/sus_kstat), sao marcacoes e telemetria.
 */
#include <linux/kernel.h>
#include <linux/string.h>
#include <linux/uaccess.h>
#include <linux/susfs.h>

bool susfs_starts_with(const char *str, const char *prefix)
{
	if (!str || !prefix)
		return false;
	return strncmp(str, prefix, strlen(prefix)) == 0;
}

bool susfs_ends_with(const char *str, const char *suffix)
{
	size_t ls, lf;

	if (!str || !suffix)
		return false;
	ls = strlen(str);
	lf = strlen(suffix);
	if (lf > ls)
		return false;
	return strncmp(str + ls - lf, suffix, lf) == 0;
}

/*
 * No 1.5.9 nao existe o campo de estado por task (o fork do SukiSU removeu o
 * membro kabi). Marcar e so uma otimizacao: sem ela o sucompat continua
 * checando o processo, que e o comportamento conservador.
 */
void susfs_set_current_proc_umounted(void)
{
}

/* o 1.5.9 esconde mounts para todo processo nao-root; nao ha o modo seletivo */
int susfs_set_hide_sus_mnts_for_non_su_procs(void __user *arg)
{
	return 0;
}

/* spoofing de log do AVC nao existe no 1.5.9 */
int susfs_set_avc_log_spoofing(void __user *arg)
{
	return 0;
}

/* monitor de sdcard so existe na linha GKI */
void susfs_start_sdcard_monitor_fn(void)
{
}

/*
 * SHOW_*: puramente informativo (a UI do app mostra versao/variante). Sem
 * saber o tamanho do buffer do userspace, escrever nele seria arriscado, entao
 * devolvemos erro em vez de estourar memoria alheia.
 */
int susfs_show_variant(void __user *arg)
{
	return -EINVAL;
}

int susfs_show_version(void __user *arg)
{
	return -EINVAL;
}

/* no 1.5.9 chama-se susfs_set_log(bool) e o userspace manda o bool por valor */
int susfs_enable_log(void __user *arg)
{
	susfs_set_log(!!arg);
	return 0;
}
"""

p = os.path.join(K, "fs/susfs_compat.c")
if os.path.exists(p) and "susfs_starts_with" in io.open(p, encoding="utf-8").read():
    print("[=] fs/susfs_compat.c ja existe")
else:
    io.open(p, "w", encoding="utf-8", newline="").write(COMPAT_C)
    print("[+] fs/susfs_compat.c criado")

# declaracoes
H = os.path.join(K, "include/linux/susfs.h")
DECLS = """
/* --- compat SukiSU builtin (fs/susfs_compat.c) --- */
bool susfs_starts_with(const char *str, const char *prefix);
bool susfs_ends_with(const char *str, const char *suffix);
void susfs_set_current_proc_umounted(void);
int susfs_set_hide_sus_mnts_for_non_su_procs(void __user *arg);
int susfs_set_avc_log_spoofing(void __user *arg);
void susfs_start_sdcard_monitor_fn(void);
int susfs_show_variant(void __user *arg);
int susfs_show_version(void __user *arg);
int susfs_enable_log(void __user *arg);
"""
s = io.open(H, encoding="utf-8", errors="surrogateescape").read()
if "susfs_starts_with" in s:
    print("[=] declaracoes ja em susfs.h")
else:
    i = s.rstrip().rfind("#endif")
    s = s[:i] + DECLS + "\n" + s[i:]
    io.open(H, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] declaracoes adicionadas em susfs.h")

# Makefile
MK = os.path.join(K, "fs/Makefile")
s = io.open(MK, encoding="utf-8", errors="surrogateescape").read()
if "susfs_compat.o" in s:
    print("[=] Makefile ja tem susfs_compat.o")
elif "susfs.o" in s:
    s = re.sub(r"(obj-\$\(CONFIG_KSU_SUSFS\)\s*\+=\s*susfs\.o)",
               r"\1\nobj-$(CONFIG_KSU_SUSFS)\t\t+= susfs_compat.o", s, count=1)
    io.open(MK, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] susfs_compat.o adicionado ao fs/Makefile")
else:
    print("[!] nao achei susfs.o no fs/Makefile")
    rc = 1

# ---------------- 3. convencao de ponteiro no dispatch ----------------
D = os.path.join(K, "KernelSU/kernel/supercall/dispatch.c")
s = io.open(D, encoding="utf-8", errors="surrogateescape").read()
CALLS = [
    "susfs_add_sus_path", "susfs_add_sus_path_loop",
    "susfs_set_hide_sus_mnts_for_non_su_procs",
    "susfs_add_sus_kstat", "susfs_update_sus_kstat",
    "susfs_set_uname", "susfs_enable_log",
    "susfs_set_cmdline_or_bootconfig", "susfs_add_open_redirect",
    "susfs_add_sus_map", "susfs_set_avc_log_spoofing",
    "susfs_get_enabled_features", "susfs_show_variant", "susfs_show_version",
]
n = 0
for fn in CALLS:
    old = "%s(arg);" % fn
    new = "%s(*arg);" % fn
    c = s.count(old)
    if c:
        s = s.replace(old, new)
        n += c
io.open(D, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
print("[+] dispatch.c: %d chamadas passadas para *arg" % n)

print("COMPAT-RC=%d" % rc)
sys.exit(rc)
