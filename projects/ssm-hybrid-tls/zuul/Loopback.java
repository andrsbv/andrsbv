import com.netflix.netty.common.ssl.ServerSslConfig;
import com.netflix.spectator.api.DefaultRegistry;
import com.netflix.zuul.netty.server.ssl.SslHandshakeInfoHandler;
import com.netflix.zuul.netty.ssl.BaseSslContextFactory;
import com.netflix.zuul.passport.CurrentPassport;
import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import io.netty.buffer.UnpooledByteBufAllocator;
import io.netty.channel.embedded.EmbeddedChannel;
import io.netty.handler.codec.http.HttpRequest;
import io.netty.handler.codec.http.HttpRequestDecoder;
import io.netty.handler.ssl.ClientAuth;
import io.netty.handler.ssl.OpenSslSession;
import io.netty.handler.ssl.SslContext;
import io.netty.handler.ssl.SslProvider;
import io.netty.util.ReferenceCountUtil;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** Pair a fresh AWS process with a Netty TLS endpoint on IPv4 loopback. */
public final class Loopback {
    private static final Path CERT = Path.of("local.pem").toAbsolutePath();
    private static final int TRIALS = 5;

    private static Process client(Path exe, int port) throws Exception {
        String host = "127.0.0.1:" + port;
        String endpoint = "https://" + host;
        String target = "i-00000000000000000";
        ProcessBuilder command;
        if (exe.endsWith("ssmcli")) {
            command = new ProcessBuilder(exe.toString(), "start-session", "--instance-id", target,
                    "--region", "us-east-1", "--endpoint", endpoint);
        } else {
            String body = "{\"SessionId\":\"local\",\"StreamUrl\":\"wss://" + host
                    + "/v1/data-channel/local\",\"TokenValue\":\"local\"}";
            command = new ProcessBuilder(exe.toString(), body, "us-east-1", "StartSession", "",
                    "{\"Target\":\"" + target + "\"}", endpoint);
        }
        String home = CERT.getParent().toString();
        command.environment().clear();
        command.environment().putAll(Map.of(
                "HOME", home, "SSL_CERT_FILE", CERT.toString(), "SSL_CERT_DIR", home,
                "AWS_EC2_METADATA_DISABLED", "true", "AWS_SSM_PLUGIN_ADDITIONAL_STREAM_HOSTS", "127.0.0.1",
                "AWS_ACCESS_KEY_ID", "local-only", "AWS_SECRET_ACCESS_KEY", "local-only"));
        return command.redirectError(ProcessBuilder.Redirect.DISCARD)
                .redirectOutput(ProcessBuilder.Redirect.DISCARD).start();
    }

    // Stop on the first request. The peer never sends an API response or starts a session.
    private static void exchange(EmbeddedChannel channel, Socket socket, boolean cli) throws Exception {
        socket.setSoTimeout(8000);
        var in = socket.getInputStream();
        var out = socket.getOutputStream();
        for (int round = 0; round < 64; round++) {
            byte[] input = new byte[16384];
            int n = in.read(input);
            if (n < 0) throw new IllegalStateException("Client closed before request");
            channel.writeInbound(Unpooled.wrappedBuffer(input, 0, n));
            channel.runPendingTasks();
            ByteBuf buf;
            while ((buf = channel.readOutbound()) != null) {
                try {
                    buf.readBytes(out, buf.readableBytes());
                } finally {
                    buf.release();
                }
            }
            Object msg = channel.readInbound();
            if (msg != null) {
                try {
                    if (!(msg instanceof HttpRequest req) || !req.decoderResult().isSuccess()) {
                        throw new AssertionError("Expected an HTTP request");
                    }
                    boolean valid = cli
                            ? "POST".equals(req.method().name())
                                    && "AmazonSSM.StartSession".equals(req.headers().get("X-Amz-Target"))
                            : "GET".equals(req.method().name())
                                    && "websocket".equalsIgnoreCase(req.headers().get("Upgrade"));
                    if (!valid) throw new AssertionError("Unexpected request");
                    return;
                } finally {
                    ReferenceCountUtil.release(msg);
                }
            }
        }
        throw new AssertionError("Request timeout");
    }

    private static String trial(Path exe, SslContext context, ClientAuth auth) throws Exception {
        var registry = new DefaultRegistry();
        var tls = context.newHandler(UnpooledByteBufAllocator.DEFAULT);
        var channel = new EmbeddedChannel(tls, new SslHandshakeInfoHandler(registry, false, "local"),
                new HttpRequestDecoder());
        CurrentPassport.fromChannel(channel);
        try (var listener = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
            listener.setSoTimeout(8000);
            var process = client(exe, listener.getLocalPort());
            try (var socket = listener.accept()) {
                exchange(channel, socket, exe.endsWith("ssmcli"));
                var session = (OpenSslSession) tls.engine().getSession();
                if (!tls.handshakeFuture().isSuccess() || !"TLSv1.3".equals(session.getProtocol())
                        || session.hasPeerCertificates() || tls.engine().getNeedClientAuth()
                        || tls.engine().getWantClientAuth() != (auth == ClientAuth.OPTIONAL)
                        || channel.attr(SslHandshakeInfoHandler.ATTR_SSL_NAMED_GROUP).get() != null) {
                    throw new AssertionError("Unexpected TLS state");
                }
                String group = Objects.requireNonNull(session.getNamedGroup());
                var info = channel.attr(SslHandshakeInfoHandler.ATTR_SSL_INFO).get();
                var counters = registry.counters()
                        .filter(c -> c.id().name().equals("server.ssl.handshake")).toList();
                if (info == null && counters.isEmpty()) return group + ",,,0";
                if (info == null || info.getClientAuthRequirement() != auth || info.getClientCertificate() != null
                        || counters.size() != 1 || counters.getFirst().count() != 1) {
                    throw new AssertionError("Inconsistent metadata and counters");
                }
                var tags = new HashMap<String, String>();
                counters.getFirst().id().tags().forEach(t -> tags.put(t.key(), t.value()));
                String tag = Objects.requireNonNull(tags.get("namedgroup"));
                if (!"true".equals(tags.get("success"))
                        || !tag.equals(Objects.toString(info.getNamedGroup(), "unknown"))) {
                    throw new AssertionError("Incorrect metric tags");
                }
                return String.join(",", group, Objects.toString(info.getNamedGroup(), ""), tag, "1");
            } finally {
                process.destroyForcibly().waitFor();
            }
        } finally {
            channel.finishAndReleaseAll();
        }
    }

    public static void main(String[] args) throws Exception {
        if (BaseSslContextFactory.chooseSslProvider() != SslProvider.OPENSSL) {
            throw new IllegalStateException("Requires Netty's native provider");
        }
        var config = ServerSslConfig.builder().protocols(new String[] {"TLSv1.3"})
                .ciphers(ServerSslConfig.getDefaultCiphers())
                .certChainFile(CERT.toFile()).keyFile(Path.of("local.key").toFile()).build();
        var factory = new BaseSslContextFactory(new DefaultRegistry(), config);
        for (ClientAuth auth : List.of(ClientAuth.NONE, ClientAuth.OPTIONAL)) {
            var context = factory.createBuilderForServer().protocols("TLSv1.3")
                    .trustManager(CERT.toFile()).clientAuth(auth).build();
            try {
                for (String name : List.of("sessionmanagerplugin", "ssmcli")) {
                    for (String build : List.of("base", "patched")) {
                        Path exe = Path.of(args[0], build, name);
                        String first = trial(exe, context, auth);
                        for (int i = 1; i < TRIALS; i++) {
                            if (!first.equals(trial(exe, context, auth))) {
                                throw new AssertionError("Different results on repeat");
                            }
                        }
                        System.out.println(name + "," + build + "," + auth + "," + first + "," + TRIALS);
                    }
                }
            } finally {
                ReferenceCountUtil.release(context);
            }
        }
    }
}
