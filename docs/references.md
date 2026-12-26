# 참고자료 (References)

## 원본 / 기반

| 자료 | 링크 | 쓰임 |
|---|---|---|
| Ywbjxk / iQOO-Neo3-temp-root (MIT) | https://github.com/Ywbjxk/iQOO-Neo3-temp-root | `gl_pd1981.c` 원본 (8.17.30), `kotool`, `ksud.real`/`ksud_bridge`/`ksu`, `ksu_dev_ok.ko`, `syms_static.txt`, `unpack_boot.py` 등 |
| └ Release v1.3.2 `PD1981-OneKey.apk` | https://github.com/Ywbjxk/iQOO-Neo3-temp-root/releases/tag/v1.3.2 | 위 바이너리 일체가 assets 에 들어있음 (ksud 3.3.1, ko, kotool, sud …) |
| └ Issue #1 — 8.17.34 지원 요청 | https://github.com/Ywbjxk/iQOO-Neo3-temp-root/issues/1 | 8.17.34 사용자 제보: "perf 누수는 됨, sig_enforce 단계서 miss", "vivo OTA 가 8.17.34 풀패키지를 안 줌" |
| tiann / KernelSU | https://github.com/tiann/KernelSU | 매니저 APK v3.3.1 (32680), late-load / Magica(越狱) 구조 |
| └ Release v3.3.1 | https://github.com/tiann/KernelSU/releases/tag/v3.3.1 | `KernelSU_v3.3.1_32680-release.apk` |
| └ Issue #3971 (late-load LKM 越狱模式) | https://github.com/tiann/KernelSU/issues/3971 | "late-load → 매니저 工作中[越狱模式]" 근거 |

## 임시 root 생태계 / 배경

| 자료 | 링크 | 쓰임 |
|---|---|---|
| awesome-temporary-root — vivo/iQOO 문서 | https://github.com/fynks/awesome-temporary-root/blob/main/docs/devices/vivo.md | vivo/iQOO 기기별 GhostLock/DirtyFrag 사례, 용어 정리 |
| b9348 / iqoo-neo3-temp-root-skill | https://github.com/b9348/iqoo-neo3-temp-root-skill | Neo3 임시 root 운영 매뉴얼(다른 펌웨어 기준) |
| nmsglmg / temproot-tools-backup | https://github.com/nmsglmg/temproot-tools-backup | 酷安 배포 도구 모음 (iQOO Neo3 폴더 등) |
| JoinChang / ghostlock-oneplus | https://github.com/JoinChang/ghostlock-oneplus | GhostLock 계열 참고 구현 (awesome-temporary-root 에서 언급) |

## 도구

| 도구 | 링크 / 설치 | 쓰임 |
|---|---|---|
| vmlinux-to-elf | https://github.com/marin-m/vmlinux-to-ELF (`pip install vmlinux-to-elf`) | `kernel.bin` → `vmlinux_34.elf` (kallsyms 로 심볼 재구성) |
| pyelftools | `pip install pyelftools` | ELF/symtab 파싱 |
| capstone | `pip install capstone` | `__set_fixmap` 주소 확인용 disasm |
| Android NDK r28c | (로컬) `clang --target=aarch64-linux-android24 -O2 -static` | `gl34`, `sud` 빌드 |
| adb (platform-tools 34.0.5) | — | 기기 제어 |
| `unpack_boot.py` (원본 레포 `tools/`) | 위 레포 | `boot_34.img` → `kernel.bin` / `ramdisk.bin` |

## 원리 / 배경 (일반)

- CVE-2026-43499 — "GhostLock" (futex PI / rt_mutex UAF → 임의 쓰기). 원본 레포의 `gl_pd1981.c` 주석에
  전체 체인 설명이 자세히 적혀 있음 (rb_erase_cached Case1/Case2, iovstack == rt_waiter Δ=0 등).
- Linux 4.19 arm64: `CONFIG_VMAP_STACK` (16KB 정렬 스택), `CONFIG_MODVERSIONS` + `__kcrctab`,
  `CONFIG_MODULE_SIG_FORCE`, `CONFIG_RANDOMIZE_BASE` — 모두 이 레포의 기법 근거.
- KernelSU 3.x "Jailbreak mode": `ksud late-load` / `insmod` 로 부팅 후 커널 모듈을 올리면
  매니저가 `Working [Jailbreak mode]` 로 표시.
- vivo 공개 커널 소스 포털: https://opensource.vivo.com (PD1981 4.19.125 소스 — 이번엔 미사용, boot.img 덤프로 대체)

## 이 작업에서 나온 것

- `data/symbols_34_full.txt` — `vmlinux_34.elf` (base 0xffffff8008080000) 의 심볼 106,085개
- `data/symbols_34_key.txt` — 핵심 20개
- `data/ksu_jailbreak_mode.png` — 매니저 "Working [Jailbreak mode]" 스크린샷
- (레포 밖) `tmp/boot_34.img` (96MB), `tmp/vmlinux_34.elf` (51MB), `tmp/kernel.bin` — 재생성 가능
