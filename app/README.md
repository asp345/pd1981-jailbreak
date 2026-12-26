# app/ — PD1981 JB (Shizuku one-button app)

앱은 리모컨일 뿐이다: Shizuku(shell, uid 2000)에게 `/data/local/tmp/ksu_jb.sh` 실행을 부탁한다.
adb shell 로 하던 것과 완전히 같은 컨텍스트.

```
① Shizuku 권한 요청  → Shizuku 팝업에서 "Allow all the time"
② 실행               → sh /data/local/tmp/ksu_jb.sh  (로그를 화면에 실시간 표시)
```

## 빌드

```sh
cd app
# Shizuku API (Maven Central, dev.rikka.shizuku 13.1.5) → libs/{api,aidl,shared,provider}.jar
mkdir -p libs
for a in api aidl shared provider; do
  curl -sL -o libs/$a.aar https://repo1.maven.org/maven2/dev/rikka/shizuku/$a/13.1.5/$a-13.1.5.aar
  python -c "import zipfile; zipfile.ZipFile('libs/$a.aar').extract('classes.jar','libs')"
  mv libs/classes.jar libs/$a.jar
done

bash build.sh     # aapt2 link → javac → d8 → classes.dex → apksigner → PD1981-JB.apk
```

- build.sh 안의 `BT` (build-tools 35.0.0), `AJAR` (platforms/android-34/android.jar) 경로는 자기 SDK 에 맞게 수정.
- 서명 키는 build/jb.keystore 를 없으면 자동 생성 (비밀번호 jbpass123 — 테스트용).

## 파일

| 파일 | 설명 |
|---|---|
| `AndroidManifest.xml` | package com.pd1981.jb, ShizukuProvider, API_V23 권한 |
| `src/com/pd1981/jb/MainActivity.java` | UI + Shizuku exec (`IShizukuService.newProcess`) + assets → /data/local/tmp 복사 |
| `assets/` | gl34, sud, kotool, ksud.real, ksud_bridge, ksu, ksu_dev_ok_34.ko, syms34.txt, ksu_jb.sh |
| `build.sh` | Gradle 없는 빌드 스크립트 |

## 설치

이미 설치된 상태라면 `prebuilt/PD1981-JB.apk` 를:

```sh
adb push prebuilt/PD1981-JB.apk /data/local/tmp/
# vivo 는 adb install 확인창이 떠서 막히므로 root pm install (KSU live 상태에서)
adb shell 'cd /data/local/tmp && ./ksu -c "pm install -r /data/local/tmp/PD1981-JB.apk"'
```

(또는 기기에서 파일을 열어 패키지 인스톨러로 설치)
