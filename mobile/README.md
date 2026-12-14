# Minik Balıkçı mobil sürümler

GitHub Actions üzerinde Android ve iOS iş akışları ikişer paket üretir. Android çıktıları dağıtım öncesinde mevcut anahtarla imzalanır. iOS çıktıları imzasızdır. Reklamsız sürümün paket kimliği .reklamsiz ile biter. Bu sürüm reklam ve satın alma hizmetlerini içermez.

## Mağaza hazırlığı

- Reklamlı sürümün uygulama kimliği her iki platformda io.github.sonerozturk.minikbalikci olarak tanımlıdır.
- Google Play Console ve App Store Connect içinde minikbalikci.reklamsiz kimlikli tek seferlik, tüketilmeyen ürün oluşturup fiyatını belirleyin. Mağazanın bildirdiği yerel fiyat ayarlarda gösterilir.
- Android için src/ads/AndroidManifest.xml ve src/ads/java/Store.java, iOS için build.sh ve Store.swift içinde Google'ın örnek AdMob kimlikleri bulunur. Canlı yayından önce her platform için uygulama ve geçiş reklamı kimliklerini ayrı ayrı değiştirin. Çocuklara uygun reklam ayarlarını, hedef kitle ve gizlilik beyanlarını ve mağaza kurallarını kontrol edin.
- Klasik oyunda her 10. av kovaya girdiğinde hazır bir reklam varsa gösterilir. Reklam hazır değilse oyun sürer. Satın alma aynı mağaza hesabıyla geri yüklenebilir. Satın alınan sürümde reklam gösterimi kapanır.
- Mağaza test hesaplarıyla satın alma, iptal, bekleyen ödeme, iade ve yeniden kurulumdan sonra geri yüklemeyi gerçek cihazlarda sınayın.
- GitHub Pages sürümünde mobil mağaza ve AdMob bileşenleri çalışmaz.
