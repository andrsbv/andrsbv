package com.netflix.zuul.netty.server.ssl;

import com.netflix.netty.common.ssl.SslHandshakeInfo;
import com.netflix.spectator.api.DefaultRegistry;
import com.netflix.zuul.passport.CurrentPassport;
import io.netty.buffer.UnpooledByteBufAllocator;
import io.netty.channel.embedded.EmbeddedChannel;
import io.netty.handler.ssl.ClientAuth;
import io.netty.handler.ssl.OpenSslContextOption;
import io.netty.handler.ssl.SslContextBuilder;
import io.netty.handler.ssl.SslProvider;
import io.netty.handler.ssl.util.SelfSignedCertificate;
import io.netty.util.ReferenceCountUtil;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import org.junit.jupiter.api.Test;

/** Collect a CSV from local Netty engines. Neither side opens a network socket. */
public class HandshakeMatrixTest {
    private static void transfer(EmbeddedChannel sender, EmbeddedChannel receiver) {
        sender.runPendingTasks();
        Object message;
        while ((message = sender.readOutbound()) != null) {
            receiver.writeInbound(message);
        }
    }

    private static String measure(
            SslProvider provider,
            String protocol,
            String group,
            ClientAuth auth,
            boolean sendCertificate,
            SelfSignedCertificate client,
            SelfSignedCertificate server)
            throws Exception {
        var clientBuilder = SslContextBuilder.forClient()
                .sslProvider(provider)
                .protocols(protocol)
                .trustManager(server.cert());
        if (sendCertificate) {
            clientBuilder.keyManager(client.key(), client.cert());
        }
        var serverBuilder = SslContextBuilder.forServer(server.key(), server.cert())
                .sslProvider(provider)
                .protocols(protocol)
                .trustManager(client.cert())
                .clientAuth(auth);
        if (!group.equals("default")) {
            clientBuilder.option(OpenSslContextOption.GROUPS, new String[] {group});
            serverBuilder.option(OpenSslContextOption.GROUPS, new String[] {group});
        }

        var clientContext = clientBuilder.build();
        var serverContext = serverBuilder.build();
        var clientTls = clientContext.newHandler(UnpooledByteBufAllocator.DEFAULT, "localhost", 443);
        var serverTls = serverContext.newHandler(UnpooledByteBufAllocator.DEFAULT);
        var metrics = new DefaultRegistry();
        var outbound = new EmbeddedChannel(clientTls);
        var inbound = new EmbeddedChannel(serverTls, new SslHandshakeInfoHandler(metrics, false, "local"));
        CurrentPassport.fromChannel(inbound);
        try {
            for (int round = 0; round < 80; round++) {
                if (clientTls.handshakeFuture().isDone() && serverTls.handshakeFuture().isDone()) {
                    break;
                }
                transfer(outbound, inbound);
                transfer(inbound, outbound);
            }
            if (!clientTls.handshakeFuture().isSuccess() || !serverTls.handshakeFuture().isSuccess()) {
                throw new AssertionError("The handshake did not complete", serverTls.handshakeFuture().cause());
            }

            SslHandshakeInfo info = inbound.attr(SslHandshakeInfoHandler.ATTR_SSL_INFO).get();
            boolean metadata = info != null
                    && info.getClientAuthRequirement() == auth
                    && Objects.equals(info.getClientCertificate(), sendCertificate ? client.cert() : null)
                    && protocol.equals(info.getProtocol());
            long events = metrics.counters()
                    .filter(c -> c.id().name().equals("server.ssl.handshake"))
                    .mapToLong(c -> c.count())
                    .sum();
            return String.join(",", provider.name(), protocol, group, auth.name(),
                    Boolean.toString(sendCertificate), "true", Boolean.toString(metadata), Long.toString(events));
        } finally {
            outbound.finishAndReleaseAll();
            inbound.finishAndReleaseAll();
            ReferenceCountUtil.release(clientContext);
            ReferenceCountUtil.release(serverContext);
        }
    }

    @Test
    public void recordMatrix() throws Exception {
        Path output = Path.of(Objects.requireNonNull(System.getenv("TLS_CSV"), "Set TLS_CSV to an output path"));
        List<String> rows = new ArrayList<>();
        rows.add("provider,tls,groups,auth,client_cert,connected,metadata,events");
        var client = new SelfSignedCertificate("client.localhost");
        var server = new SelfSignedCertificate("localhost");
        try {
            for (SslProvider provider : List.of(SslProvider.JDK, SslProvider.OPENSSL)) {
                for (String tls : List.of("TLSv1.2", "TLSv1.3")) {
                    var groups = provider == SslProvider.OPENSSL && tls.equals("TLSv1.3")
                            ? List.of("default", "X25519MLKEM768")
                            : List.of("default");
                    for (String group : groups) {
                        rows.add(measure(provider, tls, group, ClientAuth.NONE, false, client, server));
                        rows.add(measure(provider, tls, group, ClientAuth.OPTIONAL, false, client, server));
                        rows.add(measure(provider, tls, group, ClientAuth.OPTIONAL, true, client, server));
                        rows.add(measure(provider, tls, group, ClientAuth.REQUIRE, true, client, server));
                    }
                }
            }
            Files.writeString(output, String.join("\n", rows) + "\n");
        } finally {
            client.delete();
            server.delete();
        }
    }
}
