package kr.hanjm.walk;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** PC에서 켠 backend/server.py에서 신호와 열차 정보를 받아 온다 (읽기만 한다) */
class Server {
    static boolean valid(String s) {
        try { URL u = new URL(s); return ("http".equals(u.getProtocol()) || "https".equals(u.getProtocol())) && !u.getHost().isEmpty() && (u.getPath().isEmpty() || u.getPath().equals("/")) && u.getQuery() == null; }
        catch (IOException e) { return false; }
    }

    static byte[] get(String base, String path) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(base.replaceAll("/+$", "") + path).openConnection();
            c.setConnectTimeout(3000); c.setReadTimeout(12000); c.setInstanceFollowRedirects(false);
            if (c.getResponseCode() != 200) return null;
            InputStream in = c.getInputStream(); ByteArrayOutputStream out = new ByteArrayOutputStream(); byte[] b = new byte[8192];
            for (int n; (n = in.read(b)) > 0 && out.size() < 4000000; ) out.write(b, 0, n);
            return out.toByteArray();
        } catch (IOException e) { return null; }
        finally { if (c != null) c.disconnect(); }
    }
}
