#!/bin/bash
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
mkdir "$work/classes"
tools=${TOOLS:-$ANDROID_HOME/build-tools/35.0.0}
platform=${PLATFORM:-$ANDROID_HOME/platforms/android-35/android.jar}
if [ -n "${ECJ:-}" ]; then
  java -jar "$ECJ" -1.8 -warn:none -bootclasspath "$platform" -d "$work/classes" Game.java
else
  javac -source 8 -target 8 -bootclasspath "$platform" -d "$work/classes" Game.java
fi
"$tools/d8" --min-api 26 --lib "$platform" --output "$work" "$work"/classes/io/github/sonerozturk/minikbalikci/*.class
"$tools/aapt" package -f -M AndroidManifest.xml -I "$platform" -S res -A ../../minik -F "$work/base.apk"
(cd "$work" && "$tools/aapt" add base.apk classes.dex)
"$tools/zipalign" -f 4 "$work/base.apk" "$work/game.apk"
"$tools/apksigner" sign --ks "$KEYSTORE" --ks-pass env:STOREPASS --out "$work/MinikBalikci.apk" "$work/game.apk"
"$tools/apksigner" verify --verbose "$work/MinikBalikci.apk"
cp "$work/MinikBalikci.apk" "${OUT:-.}/"
