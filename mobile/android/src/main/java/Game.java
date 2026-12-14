package io.github.sonerozturk.minikbalikci;
import android.app.Activity;
import android.os.Bundle;
import android.webkit.*;
import android.view.View;
import java.io.IOException;

public final class Game extends Activity {
    private WebView game;
    private Store store;
    private static final String HOST = "appassets.androidplatform.net";

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        game = new WebView(this);
        if (android.os.Build.VERSION.SDK_INT >= 28) {
            android.view.WindowManager.LayoutParams params = getWindow().getAttributes();
            params.layoutInDisplayCutoutMode = android.os.Build.VERSION.SDK_INT >= 30 ? 3 : 1;
            getWindow().setAttributes(params);
        }
        if (android.os.Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        store = new Store(this, game);
        if (BuildConfig.FLAVOR.equals("ads")) game.addJavascriptInterface(store, "MinikStore");
        setContentView(game);
        WebSettings settings = game.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        game.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                String path = request.getUrl().getPath();
                if (!HOST.equals(request.getUrl().getHost()) || path == null || path.contains("..")) return new WebResourceResponse("text/plain","UTF-8",null);
                String type = MimeTypeMap.getSingleton().getMimeTypeFromExtension(path.substring(path.lastIndexOf('.')+1));
                if (path.endsWith(".js")) type = "application/javascript";
                if (type == null) type = "application/octet-stream";
                try {
                    return new WebResourceResponse(type, type.startsWith("text/") ? "UTF-8" : null,
                        getAssets().open(path.substring(1)));
                } catch (IOException e) { return new WebResourceResponse("text/plain","UTF-8",null); }
            }
        });
        game.loadUrl("https://" + HOST + "/index.html");
    }
    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY |
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN);
    }
    @Override protected void onPause() { game.onPause(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); game.onResume(); if (store != null) store.refresh(); }
    @Override protected void onDestroy() { store.close(); game.destroy(); super.onDestroy(); }
}
