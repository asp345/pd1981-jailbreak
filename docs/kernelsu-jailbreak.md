# KernelSU Jailbreak mode (late-load) — PD1981 8.17.34

목표: `kernelsu.ko` 를 부팅 후에 `insmod` (late-load) 해서
KernelSU 매니저가 **Working [Jailbreak mode]** 로 뜨게 만들기.

## 준비물

| 파일 | 크기 | 출처 |
|---|---|---|
| `KernelSU_v3.3.1_32680-release.apk` | 13.0MB | tiann/KernelSU releases v3.3.1 (me.weishu.kernelsu, versionCode 32680, minSdk 31) |
| `ksud.real` | 4,990,848 | PD1981-OneKey.apk v1.3.2 → `assets/pkg/bin/ksud.real` (ksud 3.3.1, uapi 5) |
| `ksud_bridge` | 9,056 | 同上 |
| `ksu` | 2,248 | 同上 (su 트리거: `/system/bin/su` 를 exec → sucompat 이 ksud 로 rewrite) |
| `kotool` | 7,160 | 同上 (ko relocation) |
| `ksu_dev_ok.ko` | 4,093,080 | 同上 `assets/pkg/ko/ksu_dev_ok.ko` (vermagic `4.19.125-perf+ SMP preempt mod_unload modversions aarch64`) |
| `syms_static.txt` | 4,906 | 同上 (.30 주소 152개) |

> KernelSU 매니저 설치: `adb install` 은 vivo 확인창 때문에 `INSTALL_FAILED_ABORTED: User rejected permissions`
> → **root 로 `pm install -r`** (`sud -c "pm install -r /data/local/tmp/KernelSU331.apk"` → Success)

## .34 에서 새로 해야 했던 것

### 1) ko `__versions` CRC 패치 (50/142)

첫 insmod: `kernelsu: disagrees about version of symbol module_layout` (ENOEXEC 8).

- .34 커널은 재빌드되면서 여러 심볼의 CRC 가 바뀜 (`module_layout`, `d_path`, `kernel_write`,
  `commit_creds`, `prepare_creds`, `param_ops_*` …) — 142개 중 50개가 .30 과 다름.
- .34 `__kcrctab` 을 직접 파싱해서 CRC 를 얻음 (`tools/crc_all.py`):
  - `CONFIG_MODULE_REL_CRCS` 없음 → 값이 절대 CRC 그대로 (4바이트).
  - `__start___ksymtab`/`__start___kcrctab`/`__ksymtab_gpl`/`__kcrctab_gpl` 경계 심볼을 kallsyms 에서 얻음.
  - `struct kernel_symbol { s32 value_offset; s32 name_offset; }` → name = `&name_offset + name_offset`.
- `tools/make_syms34.py` 가 ko 의 `__versions` (64B 레코드: u64 crc + name[56]) 를 .34 CRC 로 패치
  → `prebuilt/ksu_dev_ok_34.ko`

| 심볼 | .30 CRC (ko 원본) | .34 CRC |
|---|---|---|
| module_layout | 0x33b06dfb | **0xb0da0330** |
| param_ops_ulong | 0xaaa38b1d | **0xd7ec1df0** |
| printk | 0x7c32d0f0 | 0x7c32d0f0 (동일) |
| __memcpy_toio | 0xf77555cd | 동일 |
| __memcpy_fromio | 0x5d112304 | 동일 |
| ioremap_cache | 0xe7698027 | 동일 |
| kimage_voffset | 0xe4bbc1dd | 동일 |

### 2) syms34.txt (재배치 주소)

- `syms_static.txt`(.30) 의 152개 중 92개가 .34 와 주소가 다름 (예: kstrdup +0x50, kmalloc 등).
- `vmlinux_34.elf` 에서 같은 이름의 .34 주소로 재생성 → `prebuilt/syms34.txt`
- `__set_fixmap` 은 .34 kallsyms 에 없음 → disasm 으로 `0xffffff80080ab3b0` (.30 과 동일) 확인.

### 3) 로딩

```
kotool reloc ksu_dev_ok_34.ko syms34.txt <slide> su_rt.ko   # 146 patched, 10 missing (ksymtab 해석)
sud -c "insmod /data/local/tmp/su_rt.ko allow_shell=1 text_base=<TEXT> sys_call_table_addr=<TEXT+0x17808a8>"
   → init_module(...) = 0 (Success)  → /proc/modules: kernelsu ... Live (OE)
```

- `text_base` = `_text` (runtime) = `0xffffff8008080000 + slide`
- `sys_call_table_addr` = `text_base + 0x17808a8`
- 이어서 파라미터:
  ```
  sct_apply=1  dev_iter=1  skip_enforce=1  hook_only=0
  ksu_boot=2            → init_stage=5
  ```
- ksud 설치:
  ```
  /data/adb/ksu/bin/ksu-bridge   (ksud_bridge)
  /data/adb/ksud                 (ksud.real)
  /data/adb/ksud.real            (ksud.real)
  chmod 755 ×3
  ```
- `mgr_appid` = `me.weishu.kernelsu` 의 uid (10184) → `/sys/module/kernelsu/parameters/mgr_appid`

### 4) 검증

```
./ksu -c "id"   →  uid=0(root) gid=0(root) groups=0(root) context=u:r:shell:s0
./ksu -c "ls /data/data" | wc -l   →  230
```

## 매니저 앱이 안 열리던 문제

- 증상: `am start -n me.weishu.kernelsu/.ui.MainActivity` → `Error: Activity class ... does not exist`
  logcat: `_V_ActivityTaskManager: failed to start, err = START_CLASS_NOT_FOUND!`
- 원인: **화면이 꺼진(잠금) 상태**에서 vivo AMS 가 거부.
  → `input keyevent KEYCODE_WAKEUP` 후 정상 실행
  (`mResumedActivity: me.weishu.kernelsu/.ui.MainActivity`)
- 결과: 매니저 첫 화면 **Working [Jailbreak mode]** (Version 32680-5,
  Manager v3.3.1 (32680-5), Kernel 4.19.125-perf+, iQOO Neo3, SELinux Permissive, Seccomp Filter)
  → `data/ksu_jailbreak_mode.png`

## cleanup

성공 후 gl34 자전 자식들이 CPU 를 태움 (load avg ~22). KSU Live 후 안전하게 정리:

```
./ksu -c "kill -9 <gl34 pid 들>"
```
정리 후에도 su/모듈/Permissive 정상 (oops 없음), load 22 → 8 → 계속 하강.
