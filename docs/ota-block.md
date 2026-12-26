# OTA 차단 — 시스템 버전 8.17.34 고정

목적: OTA 업데이트로 시스템(커널)이 바뀌어 exploit 이 패치되는 것 방지.

## 한 일 (root / KSU live 상태에서)

```sh
# 1) 시스템 업데이트 앱 비활성화  (com.bbk.updater v4.9.4.16_s)
./ksu -c "pm disable-user --user 0 com.bbk.updater"
./ksu -c "am force-stop com.bbk.updater"

# 2) vivo 데몬의 업데이터 서비스 컴포넌트만 비활성화
#    (com.vivo.daemonService 는 알람·메모 등 공용 데몬이라 패키지 전체는 끄지 않음)
./ksu -c "pm disable com.vivo.daemonService/.updater.daemon.UpdaterDaemonService"
```

## 확인

```
pm list packages -d | grep -i updater      → package:com.bbk.updater
dumpsys package com.bbk.updater            → enabled=3  (disabled-user)
/data/system/users/0/package-restrictions.xml:
   <pkg name="com.bbk.updater" ... stopped="true" enabled="3" enabledCaller="shell:1000">
```

- `enabled=3` 는 package-restrictions.xml 에 저장 → **재부팅에도 유지**
- 관련 global 설정 (건드리지 않음): `vivo_update_auto_download=-11`, `vivo_update_available=0`,
  `vivo_update_version=` (빈 값), system `bbk_update_version= PD1981C_A_8.17.34`

## 되돌리기

```sh
./ksu -c "pm enable com.bbk.updater"
./ksu -c "pm enable com.vivo.daemonService/.updater.daemon.UpdaterDaemonService"
```

## 참고

- system OTA 담당: `com.bbk.updater` (vivo "系统升级")
- `com.google.android.configupdater` 는 Google 설정 업데이트(무관) — 건드리지 않음
- `pm list packages -d` 에는 원래 Google 계열 비활성 패키지들이 함께 보임
  (com.google.android.gms 등) — 이번 작업과 무관.
