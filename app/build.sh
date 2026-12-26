#!/usr/bin/env bash
# build.sh — PD1981 JB app (Shizuku one-button) — aapt2 + javac + d8 + apksigner, no Gradle.
set -e
cd "$(dirname "$0")"

BT="C:/Users/asp345/AppData/Local/Android/Sdk/build-tools/35.0.0"
AJAR="C:/Users/asp345/AppData/Local/Android/Sdk/platforms/android-34/android.jar"
JARS="libs/api.jar;libs/aidl.jar;libs/shared.jar;libs/provider.jar"

rm -rf build && mkdir -p build/classes build/dex

echo "== 1/5 aapt2 link"
"$BT/aapt2.exe" link -o build/base.apk -I "$AJAR" \
    --manifest AndroidManifest.xml -A assets \
    --min-sdk-version 26 --target-sdk-version 33 --version-code 1 --version-name 1.0

echo "== 2/5 javac"
javac -encoding UTF-8 -source 8 -target 8 -nowarn \
      -classpath "$AJAR;$JARS" \
      -d build/classes src/com/pd1981/jb/MainActivity.java 2>&1 | head -20 || true
ls build/classes/com/pd1981/jb/MainActivity.class >/dev/null

echo "== 3/5 d8"
"$BT/d8.bat" --lib "$AJAR" --min-api 26 --output build/dex \
    build/classes/com/pd1981/jb/*.class \
    libs/api.jar libs/aidl.jar libs/shared.jar libs/provider.jar 2>&1 | tail -3

echo "== 4/5 assemble apk"
python - build/base.apk build/dex/classes.dex build/unsigned.apk <<'PY'
import sys, zipfile
base, dex, out = sys.argv[1:4]
data = open(dex, 'rb').read()
with zipfile.ZipFile(base) as z, zipfile.ZipFile(out, 'w') as o:
    for i in z.infolist():
        ni = zipfile.ZipInfo(i.filename, date_time=i.date_time)
        ni.compress_type = i.compress_type
        ni.external_attr = i.external_attr
        ni.create_system = i.create_system
        o.writestr(ni, z.read(i.filename))
    ni = zipfile.ZipInfo('classes.dex', date_time=(2026, 12, 26, 0, 0, 0))
    ni.compress_type = zipfile.ZIP_DEFLATED
    o.writestr(ni, data)
print('apk assembled')
PY

echo "== 5/5 sign"
if [ ! -f build/jb.keystore ]; then
  keytool -genkeypair -keystore build/jb.keystore -storetype PKCS12 -alias jb \
      -keyalg RSA -keysize 2048 -validity 10000 \
      -storepass jbpass123 -keypass jbpass123 \
      -dname "CN=PD1981, O=local, C=CN" >/dev/null 2>&1
fi
"$BT/apksigner.bat" sign --ks build/jb.keystore --ks-key-alias jb \
    --ks-pass pass:jbpass123 --key-pass pass:jbpass123 \
    --v1-signing-enabled true --v2-signing-enabled true \
    --out PD1981-JB.apk build/unsigned.apk
"$BT/apksigner.bat" verify PD1981-JB.apk && echo "verify OK"
ls -la PD1981-JB.apk
