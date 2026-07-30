# SukiSU Ultra + SUSFS para o moto g34 5G (`fogos`)

Kernel **5.4.295 non-GKI** para o **Motorola moto g34 5G** (codinome `fogos`, também usado pelo g45 5G) rodando a **ROM de fábrica Android 15**, com [SukiSU Ultra](https://github.com/SukiSU-Ultra/SukiSU-Ultra) e [SUSFS](https://gitlab.com/simonpunk/susfs4ksu) integrados.

Não existe imagem pronta de KernelSU/SukiSU para esse aparelho: 5.4 non-GKI só funciona compilando do fonte. Este repositório traz o kernel compilado e **todos os scripts que produzem o resultado**, para quem quiser auditar ou refazer.

```
Kernel      5.4.295-moto-17304-ga0de13f1d3b1   (mesma string do kernel de fábrica)
SukiSU      v4.1.3 (40796), branch builtin, hooks manuais
SUSFS       v1.5.9
Base        MMI-V1UGS35H.75-14-3-6 + techpacks display/video/audio/camera/dataipa
```

## Estado

| item | situação |
|---|---|
| Boot, touch, áudio, câmera, wifi, 5G | OK — os **61 módulos do vendor carregam** |
| Play Integrity | BASIC + DEVICE + STRONG (com PIF + Tricky Store) |
| Zygisk (NeoZygisk / ReZygisk / Zygisk Next) | OK |
| SUSFS | `sus_mount`, `sus_kstat`, `spoof_uname`, `hide_ksu_susfs_symbols`, `spoof_cmdline`, `open_redirect` |
| SUSFS `sus_path` e `sus_map` | **desligados** (ver limitações) |
| Conceder root a apps | OK |

## ⚠️ Antes de tudo: confira se o seu kernel bate

Este kernel reproduz **de propósito** a string de versão do kernel de fábrica de uma build específica. É isso que faz os 64 módulos pré-compilados do vendor continuarem carregando — eles são checados com `CONFIG_MODVERSIONS=y`, e um `vermagic` diferente faz **todos** serem recusados no boot: sem touch, sem áudio, sem wifi, sem câmera.

```bash
adb shell uname -r
```

Tem que sair **exatamente** isto:

```
5.4.295-moto-17304-ga0de13f1d3b1
```

Se sair qualquer outra coisa (outra OTA, outra região, g45), **não instale o zip**. Você não vai brickar — dá para voltar pelo fastboot — mas o aparelho sobe sem touch e sem rede, o que é bem chato de reverter.

Nesse caso, compile o seu: em `scripts/06-build.sh` troque a variável `UTS` pela string que o seu `uname -r` mostrou (a parte depois de `5.4.295`) e siga o passo a passo de compilação abaixo. O portão de ABI vai confirmar se ficou compatível antes de você flashar.

Build de referência deste release: `V1UGS35H.75-14-6-2-2` (`ro.build.display.id`).

## Instalação

Requer **bootloader destravado**. Faça backup do seu boot antes:

```bash
adb shell su -c "dd if=/dev/block/by-name/boot_a of=/data/local/tmp/boot_backup.img"
adb pull /data/local/tmp/boot_backup.img
```

Instale o zip pelo gerenciador de root que você já usa (ou por um recovery). Depois instale o APK do [SukiSU Ultra v4.1.3](https://github.com/SukiSU-Ultra/SukiSU-Ultra/releases/tag/v4.1.3).

Para voltar atrás:

```bash
fastboot flash boot_a boot_backup.img
```

> Só instale se seu aparelho for `fogos` com **ROM de fábrica Android 15** e o `uname -r` acima bater. Em ROM custom (LineageOS etc.) os módulos do vendor são outros e isto não serve.

## Reproduzindo o setup completo

O kernel sozinho só te dá root. Para chegar em BASIC + DEVICE + STRONG no Play Integrity, esta é a pilha, na ordem:

| # | módulo | por quê |
|---|---|---|
| 1 | [SukiSU Ultra v4.1.3](https://github.com/SukiSU-Ultra/SukiSU-Ultra/releases/tag/v4.1.3) (APK) | gerenciador |
| 2 | [NeoZygisk v2.3](https://github.com/JingMatrix/NeoZygisk/releases) | Zygisk — sem ele nada abaixo funciona |
| 3 | [Play Integrity Fork v17](https://github.com/osm0sis/PlayIntegrityFork/releases) | spoof de fingerprint |
| 4 | [Tricky Store v1.4.1](https://github.com/5ec1cff/TrickyStore/releases) | attestation de chave |
| 5 | [Yurikey Manager](https://github.com/Yurii0307/yurikey/releases) | fornece a keybox que o Tricky Store usa |

Opcional: [Vector](https://github.com/JingMatrix/Vector/releases) se quiser framework Xposed (instala o app como `org.lsposed.manager`).

Depois de instalar o Play Integrity Fork, rode o **Ação** dele no gerenciador (ou `sh /data/adb/modules/playintegrityfix/autopif4.sh`) para buscar uma fingerprint válida — ele vem sem configuração nenhuma.

Dois avisos que custaram tempo para descobrir:

- **O Tricky Store não é opcional neste aparelho.** O TEE do g34 é quebrado (`teeBroken=true`), então sem ele o keystore falha em gerar a chave de attestation (`KeyStoreException -10003`) e o Play Integrity falha **antes de avaliar** — cai até o BASIC. Desligar o TS "para isolar um problema" produz exatamente o sintoma que se quer diagnosticar.
- **Só um provedor de Zygisk por vez.** NeoZygisk, ReZygisk e Zygisk Next se excluem — remova o antigo antes de instalar o novo.

A fingerprint que o `autopif4` busca é canary e expira em algumas semanas; quando o DEVICE começar a falhar, rode o Ação de novo. Keybox pública (como a do Yurikey) é revogada pelo Google com o tempo; quando o STRONG cair, é isso.

## O que foi preciso corrigir

Cinco problemas que não estão documentados em lugar nenhum. Cada um está resolvido por um script em [`scripts/`](scripts).

**1. O `kernel-msm` publicado pela Motorola vem com o `techpack/` stubado.** Compilar só ele gera um kernel **sem display, sem `msm_vidc` e sem IPA/GSI** — tela preta, e nada avisa. Os techpacks reais estão em repositórios separados com os **mesmos tags MMI**: `kernel-msm-5.4-techpack-{display,video,audio,camera}` e `kernel-msm-techpack-dataipa`.

**2. O SukiSU `builtin` precisa de um sexto hook manual, em `kernel/reboot.c`.** A documentação do KernelSU lista cinco (`fs/exec.c`, `fs/open.c`, `fs/read_write.c`, `fs/stat.c`, `drivers/input/input.c`). Falta o do syscall `reboot`, por onde o driver entrega seu descritor. Sem ele o app gerenciador funciona normalmente, mas **nenhum provedor de Zygisk detecta o root** — o daemon sobe e não injeta em nada. Sintoma: `grep -c zygisk /proc/<pid>/maps` = 0 em tudo e Play Integrity falhando até no BASIC. (`19-reboot-hook.py`)

**3. O SUSFS quebra a ABI dos módulos pré-compilados do vendor — mas dá para evitar.** Aplicado como vem, muda o CRC de **570 dos 3.651 símbolos** que os 64 `.ko` da Motorola exigem, e nenhum deles carrega. Duas cirurgias resolvem (`35-drop-kstat-mntid.py`, `39-drop-internal-includes.py`):

- **`u64 mnt_id` na `struct kstat`** — serve para o `statx()` reportar `STATX_MNT_ID`, que **só existe no 5.8+**. No 5.4 é escrito e nunca lido, e como `kstat` não tem reserva `ANDROID_KABI`, cresce a struct de verdade. Sozinho responde por 569 das 570 divergências. (Bônus: o ramo `SUS_MOUNT` do upstream **omite o `path_put(&path)`** ali — vazamento de refcount; restaurado.)
- **`#include "internal.h"` e `#include "mount.h"` em `fs/stat.c`**, que o patch adiciona **fora de qualquer `#ifdef`** — por isso um diff por config não os revela. Mudam o que o `genksyms` registra para os tipos alcançáveis a partir de `struct inode` e alteram o CRC de `generic_fillattr`, usado pelo `exfat.ko`.

`ANDROID_KABI_USE` **não** quebra CRC: o `android_kabi.h` tem um ramo `#ifdef __GENKSYMS__` que faz o macro virar o campo reservado original. A mudança na `struct vfsmount` é inócua.

**4. O SukiSU `builtin` foi escrito contra o SUSFS da linha GKI.** Faltam `SUSFS_MAGIC` e ~9 funções no SUSFS de 5.4, e a convenção de argumento do dispatch é outra (`void **` em vez do ponteiro direto). Resolvido por uma camada de compatibilidade (`29-susfs-compat.py`) e pelo port à mão do `SUS_MOUNT` para `vfs_create_mount`/`clone_mnt`/`copy_mnt_ns` — o patch mira a API antiga `vfs_kern_mount` (`30-port-susmount.py`, `30b-port-clonemnt.py`).

**5. Conceder root a um app falhava com `Unsupported profile version: 3`.** O gerenciador v4.1.3 manda `app_profile` v3; este kernel define `KSU_APP_PROFILE_VER 4` e exigia igualdade exata. O kernel **já sabe migrar** perfis antigos (faz isso ao ler a allowlist do disco, via `migrate_profile()`) — só faltava aplicar a mesma migração no caminho que vem do gerenciador. (`45-fix-profile-ver.py`)

**6. `/system/bin/su` visível para qualquer app (detecção de root trivial).** No caminho de hook manual, `ksu_handle_execveat_sucompat()` checa a allowlist antes de agir, mas `ksu_handle_faccessat()` e `ksu_handle_stat()` **não checavam nada** — redirecionavam `su`→`sh` para todo processo. Como `/system/bin/sh` existe, qualquer app fazendo `access("/system/bin/su")` ou `stat()` recebia sucesso. É o teste de root de uma linha, e é o que apps de banco brasileiros usam ("sistema Android não homologado"). O fix replica a checagem de allowlist que o `execve` já fazia nos dois handlers: app autorizado continua achando o su, app comum recebe `ENOENT`. (`68-gate-sucompat.py`)

## Escondendo de apps de banco / anti-root

Passar no Play Integrity **não basta** para apps de banco brasileiros — eles rodam checagens próprias, fora da API do Google, e cada um checa coisas diferentes. Os itens abaixo cobrem os vetores mais comuns. O que é a nível de kernel já vem no build; o resto é configuração do aparelho.

**Já resolvido no kernel (vale para todos os apps):**
- `/system/bin/su` retorna `ENOENT` para apps não autorizados (item 6 acima).

**Configuração do aparelho (por app / manual):**
- **Frameworks Xposed (LSPosed/Vector) injetam em todo processo** e deixam um `/memfd:zygisk-module` mapeado — visível a qualquer app que leia o próprio `/proc/self/maps`. Foi o que travava o Banco Inter aqui. O PIF se auto-exclui de apps na denylist; o LSPosed **não**. Para apps de banco, **desligue o Vector/LSPosed** (`ksud module disable zygisk_vector` + reboot). Escopo por-app do LSPosed não basta: o framework injeta mesmo fora do escopo.
- **Nome do gerenciador visível.** `com.sukisu.ultra` e `org.lsposed.manager` aparecem para qualquer app que liste pacotes. Use "reempacotar com nome aleatório" no app do SukiSU; oculte/remova o app do LSPosed.
- **Ponha o app do banco na denylist do NeoZygisk** e ligue "umount modules" no perfil dele no SukiSU.
- **Cuidado com módulos que fazem `mount --bind` sobre `/proc` ou `/sys`** (spoof de serial, cmdline etc.). Um bind de `/data/adb` por cima de `/proc/cmdline` aparece no `/proc/mounts` como um mount `f2fs` sobre procfs — anomalia gritante. Se precisar spoofar serial, faça por KPM (kernel), não por bind-mount. `CONFIG_KPM` está desligado neste build; ligue-o se for esse o caso.

Detecção de banco é um alvo móvel: estes passos cobrem o que apps checam hoje, não são garantia permanente.

## Como isto foi validado

Os módulos do vendor da Motorola são **binários pré-compilados**, com `CONFIG_MODVERSIONS=y`: se um único CRC de símbolo divergir, o módulo é recusado no boot — sem touch, sem áudio, sem câmera. Então nada foi flashado sem passar por dois portões (`07-verify-abi.py`, `15-coverage.py`):

1. **ABI**: `vermagic` e o CRC de **cada símbolo** que os 64 `.ko` exigem, comparados com o `Module.symvers` do kernel novo.
2. **Cobertura**: o conjunto de símbolos exportados pelo vmlinux novo contra `grep __ksymtab_ /proc/kallsyms` do próprio aparelho.

Resultado: **0 divergências de CRC, 0 símbolos faltando, 13.384 exportados contra os mesmos 13.384 de fábrica.** Foi o portão 2 que pegou o techpack faltando — o portão 1 sozinho passava com só um símbolo ausente (`touch_set_state`).

## Limitações

- **`sus_path` e `sus_map` desligados.** Os hunks de `SUS_PATH` em `readdir.c`/`namei.c` foram escritos para um 5.4 mais antigo (`access_ok` de 3 argumentos, campo `previous` na `getdents_callback`) e a árvore 5.4.295 da Motorola divergiu (`prev_reclen`, `access_ok` de 2 argumentos). Portar exigiria reescrever ~10 hunks dentro de `getdents`/`filldir`, caminhos de syscall que rodam o tempo todo — não foi feito.
- Comandos SUSFS exclusivos da linha GKI (`sus_map`, `avc_log_spoofing`, `sdcard_monitor`, `sus_path_loop`) são no-op.
- `SHOW_VERSION`/`SHOW_VARIANT`/`SHOW_ENABLED_FEATURES` devolvem erro: sem saber o tamanho do buffer do userspace, escrever nele seria arriscado para um dado apenas informativo.
- `ipa_fmwk` reclama `disagrees about version of symbol module_layout` — isso **já acontece no kernel de fábrica**, não é regressão.

## Compilando do fonte

Precisa de Linux (ou WSL), ~15 GB livres e o clang do AOSP. Os scripts baixam tudo:

```bash
bash scripts/02-fetch.sh          # fonte Motorola MMI-V1UGS35H.75-14-3-6
bash scripts/03-clang.sh          # clang r416183b (AOSP)
bash scripts/12-techpack.sh       # display, video, audio, camera
bash scripts/16-dataipa.sh        # IPA/GSI
bash scripts/04-sukisu.sh         # SukiSU Ultra (branch builtin)
python3 scripts/05-hooks.py       # 5 hooks manuais
python3 scripts/19-reboot-hook.py # o sexto hook
python3 scripts/05b-sukisu-fix.py # 2 bugs do SukiSU no caminho não-SUSFS
bash scripts/34-susfs-full.sh     # SUSFS + compat + port do SUS_MOUNT
python3 scripts/35-drop-kstat-mntid.py
python3 scripts/39-drop-internal-includes.py
python3 scripts/45-fix-profile-ver.py
J=4 KSU_VERSION=40796 bash scripts/06-build.sh
python3 scripts/07-verify-abi.py  # NÃO FLASHE se este reprovar
```

`06-build.sh` usa o `/proc/config.gz` do próprio aparelho como `.config` e força
`CONFIG_LOCALVERSION` para reproduzir o `vermagic` de fábrica byte a byte — é isso
que mantém os módulos do vendor carregando.

## Licença e créditos

O kernel é **GPL-2.0**, como o fonte da Motorola do qual deriva. Os scripts deste repositório são as modificações aplicadas sobre fontes públicas — juntos com os tags citados acima, reproduzem o binário publicado.

- Kernel base: [MotorolaMobilityLLC/kernel-msm](https://github.com/MotorolaMobilityLLC/kernel-msm) e os repositórios de techpack
- [SukiSU Ultra](https://github.com/SukiSU-Ultra/SukiSU-Ultra) — ShirkNeko e contribuidores
- [SUSFS](https://gitlab.com/simonpunk/susfs4ksu) — simonpunk; fork de 5.4 por [ShirkNeko](https://github.com/ShirkNeko/susfs4ksu)
- [KernelSU](https://github.com/tiann/KernelSU) — tiann
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3) — osm0sis

Sem garantia. Bootloader destravado e flash de boot são por sua conta — faça o backup.
