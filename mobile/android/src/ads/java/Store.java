package io.github.sonerozturk.minikbalikci;

import android.app.Activity;
import android.webkit.*;
import com.android.billingclient.api.*;
import com.google.android.gms.ads.*;
import com.google.android.gms.ads.interstitial.*;
import java.util.*;
import org.json.JSONObject;

public final class Store {
    private static final String PRODUCT = "minikbalikci.reklamsiz";
    private static final String UNIT = "ca-app-pub-3940256099942544/1033173712";
    private final Activity app;
    private final WebView web;
    private final BillingClient client;
    private ProductDetails product;
    private InterstitialAd ad;
    private boolean owned, connecting, loading, busy, presenting, initialized;
    private long loaded;
    Store(Activity app, WebView web) {
        this.app = app;
        this.web = web;
        owned = prefs().getBoolean(PRODUCT, false);
        client = BillingClient.newBuilder(app)
            .setListener((result, purchases) -> {
                busy = false;
                if (ok(result) && purchases != null) accept(purchases, false);
                else if (result.getResponseCode()==7) refresh();
                else message(result.getResponseCode()==1 ? "İşlem iptal edildi." : "Satın alma tamamlanamadı.");
            })
            .enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build())
            .enableAutoServiceReconnection().build();
    }
    private android.content.SharedPreferences prefs() { return app.getSharedPreferences("store",0); }
    private boolean ok(BillingResult r) { return r.getResponseCode()==BillingClient.BillingResponseCode.OK; }
    private void emit(String key,String value) {
        web.post(() -> { if (!app.isDestroyed()) web.evaluateJavascript(
            "window.minikEvent?.("+JSONObject.quote(key)+","+JSONObject.quote(value)+")",null); });
    }
    private void message(String value) { emit("message",value); }

    @JavascriptInterface public void send(String action) {
        app.runOnUiThread(() -> {
            if (app.isDestroyed() || !"https://appassets.androidplatform.net/index.html".equals(web.getUrl())) return;
            switch(action) {
                case "status": refresh(); break;
                case "restore": if (client.isReady()) query(true); else refresh(); break;
                case "buy": buy(); break;
                case "ad": show(); break;
            }
        });
    }
    void refresh() {
        emit("owned", owned ? "yes":"no");
        if (!owned) preload();
        if (client.isReady()) { query(false); return; }
        if (connecting) return;
        connecting = true;
        client.startConnection(new BillingClientStateListener() {
            public void onBillingServiceDisconnected() { connecting = false; }
            public void onBillingSetupFinished(BillingResult result) {
                connecting = false;
                if (ok(result)) query(false);
                else message("Google Play bağlantısı kurulamadı.");
            }
        });
    }
    private void query(boolean restore) {
        String type=BillingClient.ProductType.INAPP;
        client.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(type).build(),
            (result,list) -> { if(ok(result)) accept(list,restore); else message("Satın almalar kontrol edilemedi."); });
        QueryProductDetailsParams.Product item = QueryProductDetailsParams.Product.newBuilder()
            .setProductId(PRODUCT).setProductType(type).build();
        client.queryProductDetailsAsync(QueryProductDetailsParams.newBuilder().setProductList(Collections.singletonList(item)).build(),
            (r,data) -> {
                product = ok(r) && !data.getProductDetailsList().isEmpty()?data.getProductDetailsList().get(0):null;
                emit("price",product!=null && product.getOneTimePurchaseOfferDetails()!=null ?
                    product.getOneTimePurchaseOfferDetails().getFormattedPrice():"");
            });
    }
    private void accept(List<Purchase> list, boolean restore) {
        boolean found=false, pending=false;
        for (Purchase p:list) {
            if (!p.getProducts().contains(PRODUCT)) continue;
            if (p.getPurchaseState()!=Purchase.PurchaseState.PURCHASED) { pending=true; continue; }
            found=true;
            if (!p.isAcknowledged()) client.acknowledgePurchase(AcknowledgePurchaseParams.newBuilder()
                .setPurchaseToken(p.getPurchaseToken()).build(), r -> { if(!ok(r)) message("Mağaza onayı bekleniyor."); });
        }
        owned=found;
        prefs().edit().putBoolean(PRODUCT,owned).apply();
        emit("owned",owned?"yes":"no");
        if (owned) ad=null;
        else if (pending) message("Ödeme onayı bekleniyor.");
        else if (restore) message("Bu hesapta satın alma bulunamadı.");
    }
    private void buy() {
        if (busy || owned) return;
        if (!client.isReady() || product==null) { message("Google Play hazır değil."); return; }
        BillingFlowParams.ProductDetailsParams item=BillingFlowParams.ProductDetailsParams.newBuilder()
            .setProductDetails(product).build();
        busy=true;
        BillingResult result=client.launchBillingFlow(app,BillingFlowParams.newBuilder()
            .setProductDetailsParamsList(Collections.singletonList(item)).build());
        if (!ok(result)) { busy=false; message("Google Play işlemi başlatılamadı."); }
    }
    private void preload() {
        if (owned || loading || ad!=null || app.isDestroyed()) return;
        if (!initialized) {
            initialized=true;
            MobileAds.setRequestConfiguration(new RequestConfiguration.Builder()
                .setTagForChildDirectedTreatment(RequestConfiguration.TAG_FOR_CHILD_DIRECTED_TREATMENT_TRUE)
                .setMaxAdContentRating(RequestConfiguration.MAX_AD_CONTENT_RATING_G).build());
            MobileAds.initialize(app);
        }
        loading=true;
        InterstitialAd.load(app,UNIT,new AdRequest.Builder().build(),new InterstitialAdLoadCallback() {
            @Override public void onAdLoaded(InterstitialAd next) {
                loading=false;
                if (!owned && !app.isDestroyed()) { ad=next; loaded=android.os.SystemClock.elapsedRealtime(); }
            }
            @Override public void onAdFailedToLoad(LoadAdError error) { loading=false; }
        });
    }
    private void show() {
        if(owned || busy || presenting || !app.hasWindowFocus()) return;
        if(ad==null || android.os.SystemClock.elapsedRealtime()-loaded>3500000) { ad=null; preload(); return; }
        InterstitialAd current=ad; ad=null;
        presenting=true;
        current.setFullScreenContentCallback(new FullScreenContentCallback() {
            private void finish() { presenting=false; emit("ad","close"); preload(); }
            @Override public void onAdDismissedFullScreenContent() { finish(); }
            @Override public void onAdFailedToShowFullScreenContent(AdError e) { finish(); }
        });
        emit("ad","open");
        current.show(app);
    }
    void close() { client.endConnection(); ad=null; }
}
