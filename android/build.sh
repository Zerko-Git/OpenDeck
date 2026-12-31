#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK path}"
tools=${BUILD_TOOLS:-"$ANDROID_HOME/build-tools/35.0.0"}
jar=${ANDROID_JAR:-"$ANDROID_HOME/platforms/android-35/android.jar"}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/classes" "$tmp/src" "$tmp/asset"
cp assets/lucide.ttf assets/symbols.ttf assets/*LICENSE.txt "$tmp/asset/"
"$tools/aapt2" compile --dir android/res -o "$tmp/res.zip"
"$tools/aapt2" link -I "$jar" --manifest android/AndroidManifest.xml -A "$tmp/asset" --java "$tmp/src" -o "$tmp/base.apk" "$tmp/res.zip"
javac --release 8 -cp "$jar:$tools/core-lambda-stubs.jar" -d "$tmp/classes" android/MainActivity.java "$tmp/src/io/opendeck/usb/R.java"
"$tools/d8" --min-api 26 --lib "$jar" --output "$tmp" "$tmp"/classes/io/opendeck/usb/*.class
(cd "$tmp"; zip -q base.apk classes.dex)
"$tools/zipalign" -f -p 4 "$tmp/base.apk" "$tmp/aligned.apk"
key=${OPENDECK_KEY:-"$HOME/.local/share/opendeck/signing.p12"}
mkdir -p "$(dirname "$key")"
umask 077
if [[ ! -f $key ]]; then
    openssl rand -hex 24 > "$key.pass"
    keytool -genkeypair -keystore "$key" -storepass:file "$key.pass" -alias opendeck -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=OpenDeck local build"
fi
"$tools/apksigner" sign --ks "$key" --ks-pass "file:$key.pass" --v4-signing-enabled false --out OpenDeck.apk "$tmp/aligned.apk"
"$tools/apksigner" verify --verbose OpenDeck.apk
chmod 644 OpenDeck.apk
