# 원버튼 앱 (Shizuku) + Shizuku 세팅

`prebuilt/PD1981-JB.apk` (com.pd1981.jb) — 앱에서 **② 실행** 버튼 하나로 체인 전체를 돌린다.

## 왜 Shizuku 인가 (앱 단독은 안 되는 이유)

기기의 CIL 정책(`/system/etc/selinux/plat_sepolicy.cil`)을 직접 확인한 결과:

```
(neverallow untrusted_app selinuxfs (file (ioctl read write ... open ...)))
(allow shell self (perf_event (open kernel read write)))     # untrusted_app 엔 없음
```

- 앱(uid 10xxx, `untrusted_app`)은 `perf_event_open` 이 거부 → KASLR 누수(첫 단계)부터 불가
- `selinuxfs` 쓰기는 neverallow → euid=0 이 돼도 em_enforce/enforce 쓰기 불가
- 커널에 `selinux_perf_event_open` 훅이 실제로 있음 (`symbols_34_full.txt`)
- ⇒ `shell` 도메인(uid 2000)이 필요 → **Shizuku** (shell 로 명령 실행) 를 거친다.

## 매 부팅 순서 (PC 없이)

1. **Shizuku 시작** — 둘 중 하나:
   - **무선 디버깅 (기기 단독)**: 설정 → 개발자 옵션 → "무선 디버깅" 켜기 →
     Shizuku 앱 → *Start via Wireless debugging* → **Pairing** (설정의 페어링 코드 입력) → **Start**
   - **adb (PC/다른 기기)**: Shizuku 앱 → *Start by connecting to a computer* → **View command** 에 나오는
     `adb shell /data/app/~~.../moe.shizuku.privileged.api-.../lib/arm64/libshizuku.so` 실행
     (실측: `info: shizuku_server pid is 4663` → `shizuku_server` 프로세스 생성)
   - root(KSU live) 상태라면: Shizuku 앱 → *Start (for rooted devices)* → **Start**
     (단, 이 경우 KernelSU `allow_uid` 에 Shizuku uid 를 먼저 넣어야 함:
      `echo <shizuku uid> > /sys/module/kernelsu/parameters/allow_uid`)
2. 앱 **PD1981 JB** 열기 → 상태줄이 `Shizuku: 실행 중 ✓ · 권한 허용됨 ✓` 인지 확인
   - 최초 1회: **① Shizuku 권한 요청** → "Allow all the time"
     (권한은 `/data/user_de/0/com.android.shell/shizuku.json` 에 저장 → 재부팅에도 유지)
3. **② 실행 — KernelSU jailbreak** → ~1–2분, 로그 실시간 표시
   성공 로그 마지막: `verify: uid=0(root) gid=0(root) ...` → `DONE`
4. KernelSU 매니저 → **Working [Jailbreak mode]**

## 앱이 하는 일

- `Shizuku.getBinder()` → `IShizukuService.Stub.asInterface(b).newProcess(new String[]{"sh","-c",cmd}, null, null)`
  → `IRemoteProcess.getInputStream()` (ParcelFileDescriptor → FileInputStream) 로 로그 스트리밍
- `sh /data/local/tmp/ksu_jb.sh` 실행 (파일이 없으면 `assets/` 의 9개 파일을 꺼내 shell 로 복사)
- 스크립트 종료 후 `./ksu -c id` 로 결과 표시

## 실측 (2026-12-26, 재부팅 후)

```
(재부팅 → Enforcing, KSU 없음)
adb shell <libshizuku.so>                 → shizuku_server (uid 2000)
앱 열기 → ② 실행:
  [11:42:01] slide=0x202f800000 ... 1/6 sig_enforce zero (raw)
  [11:42:21] 2/6 euidw permissive → enforce=Permissive → sig_enforce readback = N
  [11:42:41] 3/6 capw-root daemon → MISS capw   ← 확률적 미스
  (② 다시) ... capw floff=0 → hit
  [11:45:51] daemon OK: uid=0 euid=0 fsuid=0 CapEff=0x203a67c582
  init_module(...) = 0 (Success) → module=kernelsu → init_stage=5 → ksud → mgr_appid=10184
  [11:45:58] verify: uid=0(root) gid=0(root) ... context=u:r:shell:s0
  [11:45:58] cleanup gl34: ...  → DONE
매니저: Working [Jailbreak mode] ✓
```

## 같은 boot 재시도 (스크립트 수정)

capw-root 가 miss 나도 재부팅 없이 **같은 boot 에서 floff 를 바꿔 최대 4회 재시도**한다:

```sh
for CFG in 0 0x800 0x1000 0x1800; do
  gl34 --capw-root --capw-daemon --capval 2 --attempts 1 --stackfl --floff $CFG ...
  sleep 22;  sud --status && break
done
```

- `--stackfl` 에서 `g_fake_lock = T0 - 0x3000 + floff` → 커널 스택 제로 영역의 다른 위치
  (0 → T0-0x3000, 0x800 → T0-0x2800, 0x1000 → T0-0x2000, 0x1800 → T0-0x1800)
- 실측: boot D 에서 floff=0 두 번 미스 → 0x800 에서 hit. 이번 재부팅 테스트에서도
  floff=0 미스 → (② 재실행) floff=0 에서 hit.
- `--raw`/`--euidw` 미스는 여전히 재부팅이 필요 (스크립트가 exit 4/5).

## 제약

- 재부팅하면 KSU·Permissive 다 사라짐 (RAM-only) → Shizuku 부터 시작부터 반복
- Shizuku 는 재부팅 때마다 다시 시작해야 함 (위 1번)
- Shizuku 가 root 로 떠 있는 경우(위 1-c) 명령이 uid 0 으로 실행됨 — 체인은 그대로 동작
- 앱이 필요로 하는 파일은 `/data/local/tmp` 에 이미 있어야 함 (없으면 assets 에서 자동 복사)
