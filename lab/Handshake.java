import java.io.InputStream;
import java.security.*;
import java.security.cert.X509Certificate;
import javax.net.ssl.*;
import java.net.URL;

/** One HTTPS request with this Java's default key exchange. "conscrypt" puts that library first, as DHIS2's app does. */
public class Handshake {
  public static void main(String[] a) throws Exception {
    if (a.length > 1 && a[1].equals("conscrypt")) {
      Class<?> c = Class.forName("org.conscrypt.Conscrypt");
      Security.insertProviderAt((Provider) c.getMethod("newProvider").invoke(null), 1);
    }
    TrustManager[] any = {new X509ExtendedTrustManager() { // only for the lab's own test certificate
      public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
      public void checkClientTrusted(X509Certificate[] c, String t) {}
      public void checkServerTrusted(X509Certificate[] c, String t) {}
      public void checkClientTrusted(X509Certificate[] c, String t, java.net.Socket s) {}
      public void checkServerTrusted(X509Certificate[] c, String t, java.net.Socket s) {}
      public void checkClientTrusted(X509Certificate[] c, String t, SSLEngine e) {}
      public void checkServerTrusted(X509Certificate[] c, String t, SSLEngine e) {}
    }};
    SSLContext sc = SSLContext.getInstance("TLS");
    sc.init(null, any, null);
    String who = System.getProperty("java.version") + " " + sc.getProvider().getName();
    try {
      HttpsURLConnection c = (HttpsURLConnection) new URL(a[0]).openConnection();
      c.setSSLSocketFactory(sc.getSocketFactory());
      c.setHostnameVerifier((h, s) -> true);
      c.setConnectTimeout(8000);
      c.setReadTimeout(8000);
      InputStream in = c.getInputStream();
      in.read();
      System.out.println("OK " + who);
    } catch (Exception e) {
      System.out.println("FAILED " + who + " " + e.getMessage());
    }
  }
}
