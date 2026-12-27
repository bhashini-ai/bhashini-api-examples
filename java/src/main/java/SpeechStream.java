import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import javax.sound.sampled.AudioFormat;
import javax.sound.sampled.AudioSystem;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.URI;
import java.net.http.WebSocket;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.TimeUnit;

import static java.nio.file.StandardOpenOption.CREATE_NEW;

final class SpeechStream implements WebSocket.Listener {
    private static final Gson JSON = new Gson();
    private final CompletableFuture<Void> done = new CompletableFuture<>();
    private final StringBuilder text = new StringBuilder();
    private final ByteArrayOutputStream audio = new ByteArrayOutputStream();
    private final String extension;
    private int count;

    private SpeechStream(String extension) {
        this.extension = extension;
    }

    static void synthesize(String key, JsonObject input, String encoding) throws Exception {
        String suffix = Map.of("MP3", "mp3", "WAV", "wav", "LINEAR16", "pcm").get(encoding);
        if (suffix == null) throw new IllegalArgumentException();
        Files.createDirectory(Path.of("chunks"));
        new SpeechStream(suffix).run(key, "/stream/tts?encoding=" + encoding,
                JSON.toJson(Map.of("event", "Synthesize", "ttsInput", input)), null);
    }

    static void transcribe(String key, Path path, String language, String target) throws Exception {
        if (language.equals(target) || "Auto".equals(target)) throw new IllegalArgumentException();
        try (var input = AudioSystem.getAudioInputStream(path.toFile())) {
            var expected = new AudioFormat(16000, 16, 1, true, false);
            if (!input.getFormat().matches(expected) || input.getFrameLength() <= 0 ||
                    input.getFrameLength() > 30 * 16000) throw new IOException();
            byte[] pcm = input.readNBytes((int) input.getFrameLength() * 2);
            if (pcm.length != input.getFrameLength() * 2) throw new IOException();
            var start = new JsonObject();
            start.addProperty("event", "start");
            start.addProperty("language", language);
            start.addProperty("useVad", false);
            start.add("inputEncoding", JSON.toJsonTree(Map.of("encoding", "linear16", "samplingRate", 16000,
                    "bitsPerSample", 16, "numChannels", 1, "isSigned", true, "isBigEndian", false)));
            if (target != null) start.addProperty("translateToLanguage", target);
            new SpeechStream(null).run(key, "/stt/stream", start.toString(), pcm);
        }
    }

    private void run(String key, String path, String start, byte[] pcm) throws Exception {
        var ws = Example.CLIENT.newWebSocketBuilder().connectTimeout(Duration.ofSeconds(10))
                .subprotocols("apikey." + key).buildAsync(URI.create("wss://tts.bhashini.ai" + path), this).join();
        Thread cancel = new Thread(() -> {
            try {
                send(ws, pcm == null ? "{\"event\":\"Stop\"}" : "{\"event\":\"stop\"}");
            } finally {
                ws.abort();
            }
        });
        Runtime.getRuntime().addShutdownHook(cancel);
        try {
            send(ws, start);
            if (pcm != null) {
                // Send at playback speed while listener callbacks process interim results.
                for (int offset = 0; offset < pcm.length && !done.isDone(); offset += 32000) {
                    int length = Math.min(32000, pcm.length - offset);
                    ws.sendBinary(ByteBuffer.wrap(pcm, offset, length), true).orTimeout(10, TimeUnit.SECONDS).join();
                    Thread.sleep(length / 32);
                }
                if (!done.isDone()) send(ws, "{\"event\":\"stop\"}");
            }
            done.get(120, TimeUnit.SECONDS);
            ws.sendClose(WebSocket.NORMAL_CLOSURE, "").get(3, TimeUnit.SECONDS);
        } finally {
            Runtime.getRuntime().removeShutdownHook(cancel);
            if (!ws.isOutputClosed()) ws.abort();
        }
    }

    private static void send(WebSocket ws, String message) {
        ws.sendText(message, true).orTimeout(3, TimeUnit.SECONDS).join();
    }

    @Override
    public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) {
        text.append(data);
        if (last) {
            try {
                var message = JsonParser.parseString(text.toString()).getAsJsonObject();
                String event = message.has("event") ? message.get("event").getAsString() : "";
                if (message.has("error") || event.equals("error") || event.equals("language_detection_failed"))
                    throw new IOException();
                if (extension != null && event.equals("done")) {
                    if (count == 0) throw new IOException();
                    done.complete(null);
                } else if (extension == null && message.has("transcript")) {
                    boolean complete = message.get("isFinal").getAsBoolean();
                    System.out.println((complete ? "Final: " : "Interim: ") + message.get("transcript").getAsString());
                    if (message.has("translatedTranscript"))
                        System.out.println("Translation: " + message.get("translatedTranscript").getAsString());
                    if (complete) done.complete(null);
                }
            } catch (Exception failure) {
                done.completeExceptionally(failure);
            }
            text.setLength(0);
        }
        ws.request(1);
        return null;
    }

    @Override
    public CompletionStage<?> onBinary(WebSocket ws, ByteBuffer data, boolean last) {
        byte[] part = new byte[data.remaining()];
        data.get(part);
        audio.writeBytes(part);
        if (last && audio.size() > 0) {
            try {
                if (extension == null) throw new IOException();
                var file = Path.of("chunks", "chunk_" + count++ + "." + extension);
                Files.write(file, audio.toByteArray(), CREATE_NEW);
                System.out.println("Saved " + file);
                audio.reset();
            } catch (IOException failure) {
                done.completeExceptionally(failure);
            }
        }
        ws.request(1);
        return null;
    }

    @Override
    public void onError(WebSocket ws, Throwable error) {
        done.completeExceptionally(error);
    }

    @Override
    public CompletionStage<?> onClose(WebSocket ws, int code, String reason) {
        done.completeExceptionally(new IOException("Closed before completion"));
        return null;
    }
}
