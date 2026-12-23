# Minik Balıkçı mobil sürümler

GitHub Actions üzerinde Android ve iOS iş akışları ikişer paket üretir. Android çıktıları dağıtım öncesinde mevcut anahtarla imzalanır. iOS çıktıları imzasızdır. Android’de reklamsız sürümün kimliği com.minikbalikci.oyun, reklamlı sürümünki com.minikbalikci.oyun.reklamli olur. iOS’ta reklamsız sürümün kimliği .reklamsiz ile biter. Bu sürüm reklam ve satın alma hizmetlerini içermez.

## Mağaza hazırlığı

- Reklamlı sürümün uygulama kimliği iOS’ta io.github.sonerozturk.minikbalikci, Android’de com.minikbalikci.oyun.reklamli olarak tanımlıdır.
- Google Play Console ve App Store Connect içinde minikbalikci.reklamsiz kimlikli tek seferlik, tüketilmeyen ürün oluşturup fiyatını belirleyin. Mağazanın bildirdiği yerel fiyat ayarlarda gösterilir.
- Android reklamlı sürümünde gerçek AdMob kimlikleri kullanılıyor. Denemeler için cihazı AdMob test cihazı olarak kaydedin. iOS build.sh ve Store.swift dosyalarında Google örnek kimlikleri bulunuyor. Çocuklara uygun reklam ayarlarını, hedef kitle ve gizlilik beyanlarını ve mağaza kurallarını kontrol edin.
- Klasik oyunda her 10. av kovaya girdiğinde hazır bir reklam varsa gösterilir. Reklam hazır değilse oyun sürer. Satın alma aynı mağaza hesabıyla geri yüklenebilir. Satın alınan sürümde reklam gösterimi kapanır.
- Mağaza test hesaplarıyla satın alma, iptal, bekleyen ödeme, iade ve yeniden kurulumdan sonra geri yüklemeyi gerçek cihazlarda sınayın.
- GitHub Pages sürümünde mobil mağaza ve AdMob bileşenleri çalışmaz.
