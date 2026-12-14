#!/bin/bash
set -eu
cd "$(dirname "$0")"
app=Payload/MinikBalikci.app
mkdir -p "$app"
cp Info.plist "$app/"
cp -R ../../minik "$app/game"
for pair in 120:60@2x 180:60@3x 152:76@2x; do
  sips -Z "${pair%:*}" ../../minik/icon-512.png --out "$app/Icon-${pair#*:}.png"
done
xcrun -sdk iphoneos clang -arch arm64 -miphoneos-version-min=15.0 -fobjc-arc -framework UIKit -framework Foundation -framework WebKit main.m -o "$app/MinikBalikci"
zip -qr MinikBalikci-unsigned.ipa Payload
