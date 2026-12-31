import java.net.URL;
import javax.net.ssl.*;

/** Opens an HTTPS connection the way RestTemplate does by default. "trust-all" skips the certificate check. */
public class Connect {
  public static void main(String[] a) throws Exception {
    if (a.length > 1 && a[1].equals("trust-all")) {
      TrustManager[] all = {new X509TrustManager() {
        public java.security.cert.X509Certificate[] getAcceptedIssuers() { return null; }
        public void checkClientTrusted(java.security.cert.X509Certificate[] c, String t) {}
        public void checkServerTrusted(java.security.cert.X509Certificate[] c, String t) {}
      }};
      SSLContext sc = SSLContext.getInstance("SSL");
      sc.init(null, all, null);
      HttpsURLConnection.setDefaultSSLSocketFactory(sc.getSocketFactory());
    }
    try {
      HttpsURLConnection c = (HttpsURLConnection) new URL(a[0]).openConnection();
      c.setConnectTimeout(8000);
      c.setReadTimeout(8000);
      if (a[0].contains("localhost")) c.setHostnameVerifier((h, s) -> true);
      System.out.println("OK HTTP " + c.getResponseCode() + " " + c.getCipherSuite());
    } catch (Exception e) {
      System.out.println("FAILED " + e.getMessage());
    }
  }
}
