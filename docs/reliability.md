# 매 부팅 / 자동화 / 안정성

## 매 부팅 해야 하나? — 예

- 부트로더 잠김 (`ro.boot.flash.locked=1`), verified boot green, AVB 1.1
- boot/system 파티션 RO (dm-verity) → 수정·영구화 불가
- KASLR slide, cred(euid=0/caps), insmod 한 kernelsu, SELinux Permissive — 전부 RAM-only
- ⇒ 재부팅하면 초기화. **영구 root 는 BL 언락 없이 불가능** (vivo 는 언락도 막혀 있음).

## 자동 루프 (PC)

`scripts/auto_root.bat`:
```
adb wait-for-device → sys.boot_completed=1 대기 → adb shell sh /data/local/tmp/ksu_jb.sh
   rc==0 → 끝
   rc!=0 → adb reboot → 15s → 반복
```

## 체인이 요구하는 hit 수

`ksu_jb.sh` 는 아래 3번의 "쓰기"가 각각 성공해야 함 (확률적, 대략 50~70%/시도):

| 순서 | 무엇 | 성공 판정 |
|---|---|---|
| 1 | `--raw sig_enforce 0` | euidw 이후 `cat .../sig_enforce` == `N` |
| 2 | `--euidw --permissive` | `getenforce` == `Permissive` |
| 3 | `--capw-root --capw-daemon` | `./sud --status` 성공 |

- 1번 판정은 **euidw(permissive) 이후에만** 가능: Enforcing 상태에서 sysfs 는 `Permission denied`.
- `sig_enforce` 는 1일 때 sysfs 쓰기가 EROFS(vivo 패치) → `--raw` 메모리 쓰기가 필수.
- **capw-root 는 같은 boot 에서 재시도 가능**: `ksu_jb.sh` 가 floff `0 / 0x800 / 0x1000 / 0x1800`
  로 최대 4회 시도 (커널 스택 제로 영역의 다른 위치). 실측: floff=0 미스 → 0x800 hit.
- `--raw`/`--euidw` 미스는 reboot 후 재시도 (스크립트 exit 4/5).

## 성공 후 cleanup (중요)

성공하면 `gl34` 자전(spin) 자식들이 CPU 를 태운다 (load avg 22.6 관측).
`ksu_jb.sh` 마지막에 자동:

```sh
GP=$(./ksu -c "ps -A -o PID,NAME" | awk '$2=="gl34"{print $1}')
./ksu -c "kill -9 $GP"
```

- 정리 후: load 22.6 → 8.1 (1분 평균), gl34 잔여 0, 좀비 0
- su / kernelsu Live / Permissive / 매니저 화면 그대로 (dmesg oops 없음)
- `sud` 데몬도 같이 죽는데, KSU su 가 있으니 더 이상 필요 없음.

## 참고: 확률 관련 실측 로그

- 성공 예: `[euidw] setfsuid old=2000 ... now=0` → `enforce readback=0` → `geteuid=0`
- 실패 예: `waiter wake ret=-1 errno=110 (ETIMEDOUT 超时 ✗ 必 Miss)` → `geteuid=2000`
- 같은 boot 에서 연속 miss 후에도 기기는 살아있는 경우가 있지만, 다음 hit 는 잘 안 나옴다 → reboot 권장.
