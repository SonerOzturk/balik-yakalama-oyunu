#!/bin/bash
set -eu
cd "$(dirname "$0")"
for edition in Reklamsiz Reklamli; do
  identifier=io.github.sonerozturk.minikbalikci
  cp Info.plist Game.plist
  if [[ "$edition" == Reklamli ]]; then
    /usr/libexec/PlistBuddy -c "Add :GADApplicationIdentifier string ca-app-pub-3940256099942544~1458002511" Game.plist
    packages='{"GoogleMobileAds":{"url":"https://github.com/googleads/swift-package-manager-google-mobile-ads.git","exactVersion":"12.12.0"}}'
    dependencies='[{"package":"GoogleMobileAds","product":"GoogleMobileAds"}]'
    sources='[main.m, Store.swift]'
    flags='ADS=1'
  else
    identifier="$identifier.reklamsiz"
    packages='{}'
    dependencies='[]'
    sources='[main.m]'
    flags='CLEAN=1'
  fi
  cat >project.yml <<YAML
name: MinikBalikci
packages: $packages
targets:
  MinikBalikci:
    type: application
    platform: iOS
    deploymentTarget: '15.0'
    sources: $sources
    dependencies: $dependencies
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: $identifier
        INFOPLIST_FILE: Game.plist
        GENERATE_INFOPLIST_FILE: NO
        GCC_PREPROCESSOR_DEFINITIONS: $flags
        SWIFT_VERSION: "5.0"
        OTHER_LDFLAGS: "-ObjC -framework WebKit"
YAML
  xcodegen generate
  xcodebuild -project MinikBalikci.xcodeproj -scheme MinikBalikci -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' -derivedDataPath "$PWD/$edition" CODE_SIGNING_ALLOWED=NO build
  mkdir -p "$edition/Payload"
  app="$edition/Payload/MinikBalikci.app"
  cp -R "$edition/Build/Products/Release-iphoneos/MinikBalikci.app" "$app"
  cp -R ../../minik "$app/game"
  for pair in 120:60@2x 180:60@3x 152:76@2x; do
    sips -Z "${pair%:*}" ../../minik/icon-512.png --out "$app/Icon-${pair#*:}.png"
  done
  (cd "$edition" && zip -qr "../MinikBalikci-$edition-unsigned.ipa" Payload)
done
