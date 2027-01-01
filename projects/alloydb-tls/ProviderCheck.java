package com.google.cloud.alloydb;

import java.io.FileInputStream;
import java.net.Socket;
import java.security.KeyStore;
import java.security.Provider;
import java.security.cert.CertificateFactory;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLHandshakeException;
import javax.net.ssl.SSLParameters;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManagerFactory;

/** Exercise the connector's provider selection against a single-group TLS 1.3 peer. */
public final class ProviderCheck {
  public static void main(String[] args) throws Exception {
    KeyStore trust = KeyStore.getInstance("JKS");
    trust.load(null, null);
    try (FileInputStream in = new FileInputStream(args[1])) {
      trust.setCertificateEntry(
          "loopback", CertificateFactory.getInstance("X.509").generateCertificate(in));
    }
    for (TlsProvider mode :
        new TlsProvider[] {TlsProvider.AUTO, TlsProvider.JDK, TlsProvider.CONSCRYPT}) {
      Provider chosen = ConnectionSocket.selectProvider(mode);
      SSLContext context =
          chosen == null
              ? SSLContext.getInstance("TLSv1.3")
              : SSLContext.getInstance("TLSv1.3", chosen);
      TrustManagerFactory tm =
          chosen == null
              ? TrustManagerFactory.getInstance("PKIX")
              : TrustManagerFactory.getInstance("PKIX", chosen);
      tm.init(trust);
      context.init(null, tm.getTrustManagers(), null);

      String result;
      try (Socket tcp = new Socket("127.0.0.1", Integer.parseInt(args[0]));
          SSLSocket tls =
              (SSLSocket)
                  context.getSocketFactory().createSocket(tcp, "localhost", tcp.getPort(), true)) {
        tls.setSoTimeout(5000);
        SSLParameters options = tls.getSSLParameters();
        options.setEndpointIdentificationAlgorithm("HTTPS");
        tls.setSSLParameters(options);
        tls.startHandshake();
        result = tls.getSession().getProtocol();
        if (!"TLSv1.3".equals(result)) {
          throw new AssertionError(result);
        }
      } catch (SSLHandshakeException e) {
        // Only the explicit JDK control can legitimately lack the offered hybrid group.
        if (mode != TlsProvider.JDK || !e.getMessage().contains("handshake_failure")) {
          throw e;
        }
        result = "handshake_failure";
      }
      System.out.printf(
          "ROW,%s,%s,%s,%s%n",
          System.getProperty("java.version"), mode, context.getProvider().getName(), result);
    }
  }
}
