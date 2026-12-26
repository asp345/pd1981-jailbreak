# 대상 기기 정보

| 항목 | 값 |
|---|---|
| 모델 | vivo V1981A / PD1981 (iQOO Neo3) |
| SoC | Qualcomm SM8250 (arm64-v8a, 8 core) |
| Android | 12 (SDK 31), OriginOS 13.0 |
| 펌웨어 | `PD1981_A_8.17.34` (incremental `compiler11261559`) |
| Fingerprint | `vivo/PD1981/PD1981:12/SP1A.210812.003/compiler11261559:user/release-keys` |
| 커널 | `4.19.125-perf+ #1 SMP PREEMPT Wed Nov 26 16:18:32 CST 2025` (clang 10.0.5) |
| 보안패치 | 2024-03-01 |
| Bootloader | **locked** (`ro.boot.flash.locked=1`), verified boot `green`, AVB 1.1 |
| SELinux | Enforcing (초기 상태) |
| 페이지 | 4KB, VA_BITS=39, `CONFIG_VMAP_STACK=y` |

## 커널 설정 (발췌: `/proc/config.gz`)

```
CONFIG_KALLSYMS=y / CONFIG_KALLSYMS_ALL=y / CONFIG_KALLSYMS_BASE_RELATIVE=y
CONFIG_RANDOMIZE_BASE=y
CONFIG_MODULE_SIG=y / CONFIG_MODULE_SIG_FORCE=y / CONFIG_MODULE_SIG_ALL=y
CONFIG_MODULE_SIG_HASH="sha512"
CONFIG_MODVERSIONS=y            # MODULE_REL_CRCS 는 없음 → __kcrctab 값이 절대 CRC
CONFIG_STATIC_USERMODEHELPER=y
CONFIG_STATIC_USERMODEHELPER_PATH="/system/bin/vivo_coredump"
CONFIG_DEBUG_INFO=y
# CONFIG_GCC_PLUGINS 미사용 → randstruct 없음 (구조체 레이아웃은 config 로 결정)
```

## 파티션 / boot 이미지

```
/dev/block/by-name/boot -> /dev/block/sde11      (brw------- root root, u:object_r:boot_block_device)
/dev/block/sde                                   (whole disk, 1048576 KiB = 1GB)
sde11: start=1413168 (512B 섹터), size=196608 섹터 = 96MB
```

- `sde11`(boot) 은 uid 0 으로도 `EACCES` (vivo LSM/장치 필터). `sda1`/`sde1`/`sdd1` 등은 열림.
- 우회: **whole disk `/dev/block/sde` 에서 파티션 오프셋으로 읽기** — euid=0 셸에서 성공.
  ```sh
  dd if=/dev/block/sde of=/data/local/tmp/boot_34.img bs=4096 skip=176646 count=24576
  # 1413168/8 = 176646 , 196608/8 = 24576 (4096B 블록)
  ```
  → `tmp/boot_34.img` (96MB)

## boot.img 파싱 → vmlinux

1. `tools/unpack_boot.py boot_34.img` (원본 레포 도구) → `kernel.bin` (46.4MB, raw arm64 Image), `ramdisk.bin`, dtb
   - cmdline 에 `product.version=PD1981_A_8.17.34` 확인
2. `vmlinux-to-elf kernel.bin vmlinux_34.elf` → base `0xffffff8008080000`, kallsyms at file off `0x01d80600`
   - 심볼 약 106k (`data/symbols_34_full.txt`)
   - `_text = 0xffffff8008080000`
3. .34 vs .30 차이 (중요):
   - **텍스트 심볼은 .30 과 동일** (`__sys_setuid 0xffffff80080dd430`, `prepare_creds 0xffffff80080f1b38`,
     `do_futex 0xffffff80081ad410`, `sig_enforce 0xffffff800ac84130`, `init_thread_union 0xffffff800ac00000` …)
   - **데이터 일부만 +0x2a88 이동**: `selinux_state 0xffffff800a2ffdd8` (from 0xa2fd350),
     `security_hook_heads 0xffffff800a2ff758` (from 0xa2fccd0)
   - `init_cred` / `init_task` / `sys_call_table` 은 .34 kallsyms 에 없음 (원본 .30 코드도 상수 사용)
   - `__set_fixmap` 은 .34 kallsyms 에서 빠짐 → disasm 으로 **0xffffff80080ab3b0** 확인 (.30 과 동일)
