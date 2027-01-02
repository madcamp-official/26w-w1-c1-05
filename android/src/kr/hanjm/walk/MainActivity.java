package kr.hanjm.walk;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.view.WindowManager;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.HashMap;

/** 앱 안에 넣은 웹 화면(assets/app)을 보여 준다. 위치 기능은 https에서만 되므로, 안드로이드가 앱 전용으로 비워 둔 https 주소로 연다 */
public class MainActivity extends Activity {
    static final String HOST = "appassets.androidplatform.net", START = "https://" + HOST + "/app/";
    static final int ASK_LOCATION = 1;
    WebView web;
    GeolocationPermissions.Callback waiting;
    String waitingOrigin;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setNavigationBarColor(Color.WHITE);
        web = new WebView(this);
        web.setSystemUiVisibility(0x2010);   // 밝은 상태 표시줄과 내비게이션 바에 어두운 아이콘
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setUserAgentString(s.getUserAgentString() + " GangnamWalk/1.16 (kr.hanjm.walk)");
        web.addJavascriptInterface(new Bridge(), "Phone");
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.loadUrl(START);
    }

    @Override protected void onResume() { super.onResume(); web.onResume(); }
    @Override protected void onPause() { web.onPause(); super.onPause(); }
    @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }

    /** 뒤로 가기: 열린 창이나 길 안내를 먼저 닫고, 닫을 것이 없으면 앱을 내린다 */
    @Override public void onBackPressed() {
        web.evaluateJavascript("typeof goBack === 'function' && goBack()", new ValueCallback<String>() {
            @Override public void onReceiveValue(String v) { if (!"true".equals(v)) moveTaskToBack(true); }
        });
    }

    boolean has(String p) { return checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED; }
    boolean located() { return has(Manifest.permission.ACCESS_FINE_LOCATION) || has(Manifest.permission.ACCESS_COARSE_LOCATION); }

    @Override public void onRequestPermissionsResult(int code, String[] names, int[] results) {
        if (code != ASK_LOCATION || waiting == null) return;
        waiting.invoke(waitingOrigin, located(), false);
        waiting = null;
    }

    String server() { return getSharedPreferences("walk", MODE_PRIVATE).getString("server", ""); }

    class Bridge {
        /** 내 PC에서 켠 서버 주소. 비우면 서버 없이 시간표로만 계산한다 */
        @JavascriptInterface public String getServer() { return server(); }
        @JavascriptInterface public boolean setServer(String s) {
            if (!s.isEmpty() && !Server.valid(s)) return false;
            getSharedPreferences("walk", MODE_PRIVATE).edit().putString("server", s).commit(); return true;
        }

        /** 길 안내 중에는 화면이 꺼지지 않게 한다 */
        @JavascriptInterface public void keepOn(final boolean on) {
            runOnUiThread(new Runnable() {
                @Override public void run() {
                    if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                    else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
            });
        }
    }

    class Chrome extends WebChromeClient {
        @Override public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
            if (!HOST.equals(Uri.parse(origin).getHost())) { cb.invoke(origin, false, false); return; }
            if (has(Manifest.permission.ACCESS_FINE_LOCATION)) { cb.invoke(origin, true, false); return; }
            waiting = cb; waitingOrigin = origin;
            requestPermissions(new String[] { Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION }, ASK_LOCATION);
        }
    }

    class Client extends WebViewClient {
        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl();
            if (!HOST.equals(u.getHost())) return null;
            String p = u.getPath() == null ? "" : u.getPath();
            if (p.startsWith("/api/") && "GET".equals(q.getMethod()) && !server().isEmpty()) {   // 신호와 열차는 내 PC의 서버에서 받아 온다
                byte[] b = Server.get(server(), p + (u.getEncodedQuery() == null ? "" : "?" + u.getEncodedQuery()));
                if (b != null) return new WebResourceResponse("application/json", "utf-8", new ByteArrayInputStream(b));
            }
            if (p.equals("/app/")) p = "/app/index.html";
            if (p.startsWith("/app/") && !p.contains("..")) {
                try { return new WebResourceResponse(p.endsWith(".html") ? "text/html" : p.endsWith(".js") ? "text/javascript" : p.endsWith(".png") ? "image/png" : "application/json", p.endsWith(".png") ? null : "utf-8", getAssets().open(p.substring(1))); }
                catch (IOException e) { /* 아래에서 404 */ }
            }
            return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
        }

        @Override public boolean shouldOverrideUrlLoading(WebView v, String url) {
            Uri u = Uri.parse(url);
            if (HOST.equals(u.getHost())) return false;
            if ("https".equals(u.getScheme())) try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException e) { /* 브라우저가 없음 */ }
            return true;                                     // 바깥 주소는 앱 안에서 열지 않고 브라우저로 보낸다
        }
    }
}
