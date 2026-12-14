import WebKit
import StoreKit
import GoogleMobileAds

@MainActor @objc(Store) final class Store: NSObject, WKScriptMessageHandler, FullScreenContentDelegate {
    private let productID = "minikbalikci.reklamsiz"
    private let unit = "ca-app-pub-3940256099942544/4411468910"
    private weak var web: WKWebView?
    private var product: Product?
    private var owned = false, busy = false, loading = false, started = false
    private var ad: InterstitialAd?
    private var loaded = Date.distantPast
    private var updates: Task<Void, Never>?

    override init() {
        super.init()
        updates = Task { [weak self] in
            for await result in Transaction.updates {
                guard case .verified(let transaction) = result, transaction.productID == self?.productID else { continue }
                await self?.refresh()
                await transaction.finish()
            }
        }
    }

    private func emit(_ key: String, _ value: String) {
        web?.callAsyncJavaScript("window.minikEvent?.(key, value)", arguments: ["key":key,"value":value],
                                 in: nil, in: .page, completionHandler: nil)
    }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, message.webView?.url?.scheme == "minik",
              let action = message.body as? String else { return }
        web = message.webView
        switch action {
        case "status": Task { await refresh() }
        case "buy", "restore":
            guard !busy else { return }
            busy = true
            Task {
                defer { busy = false }
                do {
                    if action == "restore" {
                        try await AppStore.sync()
                        await refresh()
                        if !owned { emit("message","Bu hesapta satın alma bulunamadı.") }
                    } else if let product, !owned {
                        switch try await product.purchase() {
                        case .success(.verified(let transaction)):
                            guard transaction.productID == productID else { return }
                            await refresh()
                            await transaction.finish()
                        case .pending: emit("message","Ödeme onayı bekleniyor.")
                        case .userCancelled: emit("message","İşlem iptal edildi.")
                        default: emit("message","Ödeme doğrulanamadı.")
                        }
                    }
                } catch { emit("message","Mağaza işlemi tamamlanamadı.") }
            }
        case "ad":
            guard !owned, !busy, let current = ad, Date().timeIntervalSince(loaded) < 3500,
                  let controller = web?.window?.rootViewController else { preload(); return }
            ad = nil
            emit("ad","open")
            current.present(from: controller)
        default: break
        }
    }

    private func refresh() async {
        var active = false
        for await result in Transaction.currentEntitlements {
            if case .verified(let t) = result, t.productID == productID && t.revocationDate == nil { active = true }
        }
        owned = active
        emit("owned",active ? "yes":"no")
        if active { ad = nil; return }
        preload()
        product = try? await Product.products(for:[productID]).first
        emit("price",product?.displayPrice ?? "")
    }

    private func preload() {
        guard !owned, !loading, ad == nil || Date().timeIntervalSince(loaded) >= 3500 else { return }
        loading = true
        Task {
            defer { loading = false }
            if !started {
                started = true
                let config = MobileAds.shared.requestConfiguration
                config.tagForChildDirectedTreatment = true
                config.maxAdContentRating = .general
                _ = await MobileAds.shared.start()
            }
            guard let next = try? await InterstitialAd.load(with: unit, request: Request()), !owned else { return }
            next.fullScreenContentDelegate = self
            loaded = Date()
            ad = next
        }
    }
    func adDidDismissFullScreenContent(_ ad: FullScreenPresentingAd) {
        emit("ad","close")
        preload()
    }
    func ad(_ ad: FullScreenPresentingAd, didFailToPresentFullScreenContentWithError error: Error) {
        emit("ad","close")
        preload()
    }
}
