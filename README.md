# iQOO Neo3 (V1981A / PD1981) · 8.17.34 — GhostLock 임시 root + KernelSU Jailbreak mode

vivo iQOO Neo3, 펌웨어 `PD1981_A_8.17.34` (커널 `4.19.125-perf+`)에서
CVE-2026-43499 (GhostLock) 으로 임시 root 를 얻고, KernelSU LKM 을 late-load 해
매니저에 **Working [Jailbreak mode]** 를 띄우는 것까지 재현 가능하게 정리한 레포.

- 부트로더 언락 / 플래싱 없음 — BL locked, verified boot green 그대로
- 전부 RAM-only — **재부팅하면 사라짐** → 매 boot 마다 체인 재실행
- 성공 스크린샷: [`data/ksu_jailbreak_mode.png`](data/ksu_jailbreak_mode.png)
  (Manager v3.3.1 32680-5 · Kernel 4.19.125-perf+ · SELinux Permissive)

## 체인 한눈에

| # | 명령 | 결과 |
|---|---|---|
| 0 | `gl34 --dry --stackfl` | perf 로 KASLR slide 누수 (`_text`) |
| 1 | `gl34 --raw <sig_enforce_addr> 0 --stackfl` | `sig_enforce=0` (unsigned ko 로딩 게이트) |
| 2 | `gl34 --euidw --permissive --stackfl` | `cred+0x14=0` → euid=0 → SELinux Permissive |
| 3 | `gl34 --capw-root --capw-daemon --capval 2 --stackfl` | CapEff 확보 + `sud` 데몬 |
| 4 | `kotool reloc ksu_dev_ok_34.ko syms34.txt <slide> su_rt.ko` → `sud -c "insmod ..."` | `kernelsu` Live |
| 5 | params `sct_apply=1 dev_iter=1 skip_enforce=1 hook_only=0`, `ksu_boot=2` | `init_stage=5` |
| 6 | ksud 설치 (`/data/adb/...`) + `mgr_appid` | `./ksu -c id` → `uid=0(root)` |

전체 자동화: [`scripts/ksu_jb.sh`](scripts/ksu_jb.sh) (기기에서) /
[`scripts/auto_root.bat`](scripts/auto_root.bat) (PC 에서, 실패 시 자동 reboot 후 재시도).

**원버튼 앱 (Shizuku)**: [`prebuilt/PD1981-JB.apk`](prebuilt/PD1981-JB.apk) — 앱에서 **② 실행** 한 번.
앱 단독은 SELinux 가 막고(neverallow: untrusted_app 의 selinuxfs 쓰기·perf_event) Shizuku(shell)를 거친다.
매 부팅: Shizuku 시작 → 앱 → ② 실행. 자세히: [`docs/app.md`](docs/app.md)

## 디렉터리

```
pd1981-jailbreak/
├── README.md                     ← 이 파일
├── docs/
│   ├── device.md                 기기/커널/파티션 정보
│   ├── exploit.md                GhostLock 체인 + .34 오프셋 차이 + --stackfl 패치
│   ├── kernelsu-jailbreak.md     KernelSU late-load: CRC 패치, syms34, ksud, 매니저
│   ├── reliability.md            매 boot / 자동 루프 / cleanup
│   ├── app.md                    원버튼 앱 (Shizuku) + Shizuku 세팅 + 실측
│   ├── ota-block.md              OTA 차단 (시스템 버전 8.17.34 고정)
│   └── references.md             참고자료 링크
├── app/                          PD1981 JB (Shizuku 원버튼 앱)
│   ├── AndroidManifest.xml · src/ · build.sh · assets/ · README.md
├── scripts/
│   ├── ksu_jb.sh                 재부팅 후 체인 전체 실행 (기기)
│   ├── auto_root.bat             PC 루프: 실패하면 adb reboot 후 재시도
│   └── root_helper.sh            euid=0 헬퍼: boot.img 덤프 + root 명령 큐
├── src/
│   ├── gl34.c                    gl_pd1981.c + --stackfl 패치 (소스)
│   ├── patch_gl34.py             --stackfl 패치 스크립트
│   ├── findwin.c                 perf 샘플로 __sys_setuid/prepare_creds 윈도우 찾기 (진단)
│   ├── spwin.c                   perf SP 샘플 → 커널 스택 T0 구하기 (진단)
│   └── gl34_shift_test.c         (.30+0x2a88 가설 검증용 빌드 소스, 참고)
├── tools/
│   ├── crc_all.py                .34 __kcrctab 파싱 + ko __versions CRC 비교
│   ├── crc_parse.py              .34 ksymtab/kcrctab 파싱 (초기 버전)
│   ├── make_syms34.py            .34 syms34.txt 생성 + ko __versions 패치
│   └── extract_onekey.py         PD1981-OneKey.apk assets 추출
├── prebuilt/
│   ├── gl34                      익스플로잇 (aarch64 static, NDK r28c)
│   ├── sud                       capw 데몬 클라이언트
│   ├── ksu_dev_ok_34.ko          .34 CRC 패치된 KernelSU 모듈
│   ├── syms34.txt                .34 심볼 주소 152개
│   └── PD1981-JB.apk             Shizuku 원버튼 앱 (com.pd1981.jb)
└── data/
    ├── symbols_34_key.txt        .34 핵심 심볼 20개
    ├── symbols_34_full.txt       .34 전체 심볼 106,085개 (vmlinux_34.elf 에서)
    └── ksu_jailbreak_mode.png    매니저 "Working [Jailbreak mode]" 스크린샷
```

## 체크섬 (md5)

```
b7267995bef3d56e37384ef42e05f49f  prebuilt/gl34
49a4b3a44fd34c2c3fbacb27ca298e9c  prebuilt/ksu_dev_ok_34.ko
74f50532bea70ed1618fe76d0d1ba7fc  prebuilt/sud
fe4c62f1afe4fe3ac2142ebe0e1b1121  prebuilt/syms34.txt
c659c20e201dfbc190891b40bf86c727  src/gl34.c
2068623697aab8c40dbcc5a7659919c1  scripts/ksu_jb.sh
4beb2a97005bbafceefe42cf55014c45  prebuilt/PD1981-JB.apk
```

## 기기에 필요한 것 (전부 /data/local/tmp)

이 레포의 `prebuilt/*` + 아래 외부 파일(레포에 포함 안 함 — 출처는 [docs/references.md](docs/references.md)):

| 파일 | 출처 |
|---|---|
| `ksud.real` (4,990,848 B, ksud 3.3.1 uapi 5) | PD1981-OneKey.apk v1.3.2 assets (`pkg/bin/ksud.real`) |
| `ksud_bridge` | 同上 (`pkg/bin/ksud_bridge`) |
| `ksu` | 同上 (`pkg/bin/ksu`) |
| `kotool` | 同上 (`pkg/bin/kotool`) |
| `KernelSU.apk` → v3.3.1 (32680) | tiann/KernelSU release `KernelSU_v3.3.1_32680-release.apk` |

> `ksu_dev_ok_34.ko` 는 PD1981-OneKey.apk 의 `pkg/ko/ksu_dev_ok.ko` 에
> .34 `__versions` CRC 를 패치한 것 (`tools/make_syms34.py`).
> KernelSU 매니저는 `adb install` 이 vivo 확인창에 막히므로 **root `pm install`** 로 설치.

## 빠른 시작 (재부팅 후)

```sh
# 1) 기기에 파일 배치 (한 번만)
adb push prebuilt/gl34 prebuilt/sud prebuilt/ksu_dev_ok_34.ko prebuilt/syms34.txt /data/local/tmp/
#    + ksud.real / ksud_bridge / ksu / kotool (위 표 출처에서 추출)

# 2) 실행 (기기에서)
adb shell "sh /data/local/tmp/ksu_jb.sh"

# 또는 PC 에서 자동 루프 (실패 → reboot → 재시도)
scripts\auto_root.bat
```

성공 후:
```sh
cd /data/local/tmp && ./ksu -c id     # uid=0(root) gid=0(root)
# 매니저 앱: 화면 깨운 뒤(KEYCODE_WAKEUP) 열기 → Working [Jailbreak mode]
```

## 주의 / 한계

- **확률적**: 쓰기 프리미티브 hit ≈ 50~70%. miss 면 reboot 후 재시도 (auto_root.bat 이 처리).
- **재부팅 = 초기화** (RAM-only). 영구 root 는 BL 언락 없이 불가.
- 성공 후 `gl34` 자전(spin) 프로세스들이 CPU 를 태운다 → KSU Live 후 반드시 정리
  (`ksu_jb.sh` 마지막 단계에 포함; load avg 22 → 8).
- 자기 기기 / 합법적 보안 연구 전용. 벽돌·데이터 손실 가능성 있음.

## 라이선스 / 출처

- `src/gl34.c` 는 [Ywbjxk/iQOO-Neo3-temp-root](https://github.com/Ywbjxk/iQOO-Neo3-temp-root) (MIT, © 2026 Ywbjxk) 의
  `exploit/src/gl_pd1981.c` 를 기반으로 한 파생물이며, 원 라이선스(MIT)를 따른다.
- `prebuilt/ksu_dev_ok_34.ko` 는 같은 레포 릴리즈의 `ksu_dev_ok.ko` 에 .34 CRC 패치를 적용한 것.
- 그 외 문서·스크립트·도구는 이 작업에서 작성. 참고자료 전체 목록은 [docs/references.md](docs/references.md).
