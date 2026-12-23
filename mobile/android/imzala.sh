#!/bin/bash
# Google Play paketini yükleme anahtarıyla imzalar: bash mobile/android/imzala.sh paket.aab
# Anahtar proje dışında durur. Şifre ekranda görünmez ve kaydedilmez. İkisini de yedekleyin.
set -eu
in=${1:?Kullanım: imzala.sh paket.aab}
[[ -f "$in" ]] || { echo "Dosya yok: $in"; exit 1; }
unity=$(ls -d /Applications/Unity/Hub/Editor/*/PlaybackEngines/AndroidPlayer/OpenJDK/bin 2>/dev/null | tail -1 || true)
[[ -z "$unity" ]] || PATH="$unity:$PATH"
ks=${ANAHTAR:-$HOME/MinikBalikciAnahtar/minik-balikci-upload.keystore}
if [[ ! -f "$ks" ]]; then
  mkdir -p "$(dirname "$ks")"; chmod 700 "$(dirname "$ks")"
  echo "Yükleme anahtarı oluşturuluyor. En az 6 karakterlik bir şifre belirleyin."
  keytool -genkeypair -keystore "$ks" -storetype PKCS12 -alias upload -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Minik Balikci, C=TR"
  chmod 600 "$ks"
fi
read -rsp "Anahtar şifresi: " KS_PASS; echo
export KS_PASS
out="${in%.aab}-imzali.aab"
jarsigner -keystore "$ks" -storepass:env KS_PASS -sigalg SHA256withRSA -digestalg SHA-256 -signedjar "$out" "$in" upload >/dev/null || { echo "İmzalanamadı. Şifreyi kontrol edin."; exit 1; }
jarsigner -verify "$out" | grep -q "jar verified" && echo "Hazır: $out"
