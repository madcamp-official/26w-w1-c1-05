#!/bin/bash
# 안드로이드 앱(APK) 만들기. 우분투에서 실행한다
# 준비: apt install aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk-headless
# 실행: KS_PASS=서명비밀번호 bash android/build.sh
# 서명 키(release.jks)와 비밀번호는 저장소에 올리지 않는다. 키를 잃어버리거나 바꾸면 이미 설치한 앱 위에 덮어 설치할 수 없다
# 새 버전을 낼 때는 AndroidManifest.xml의 versionCode를 1 올린다
set -e
cd "$(dirname "$0")"; B=$(mktemp -d); JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
KS=${KS:-$HOME/.gangnam-walk/release.jks}; : "${KS_PASS:?서명 비밀번호를 KS_PASS로 넣어 주세요}"; export KS_PASS
[ -f "$KS" ] || { echo "서명 키가 없습니다: $KS (다른 곳에 있으면 KS=경로)"; exit 1; }
mkdir -p "$B/assets/app" "$B/cls"; cp ../frontend/index.html ../frontend/data.js ../frontend/leaflet.js ../frontend/stores.json "$B/assets/app/"
aapt package -f -M AndroidManifest.xml -S res -A "$B/assets" -I $JAR -F "$B/a.apk" --auto-add-overlay
javac -nowarn -source 8 -target 8 -encoding UTF-8 -bootclasspath $JAR -d "$B/cls" $(find src -name '*.java')
dalvik-exchange --dex --min-sdk-version=26 --output="$B/classes.dex" "$B/cls"
(cd "$B" && aapt add a.apk classes.dex >/dev/null)
zipalign -f 4 "$B/a.apk" "$B/b.apk"
apksigner sign --ks "$KS" --ks-pass env:KS_PASS --min-sdk-version 26 --out gangnam-walk.apk "$B/b.apk"
rm -rf "$B" gangnam-walk.apk.idsig; ls -l gangnam-walk.apk
