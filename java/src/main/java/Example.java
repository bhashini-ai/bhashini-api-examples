import com.google.gson.JsonParser;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

import static java.nio.charset.StandardCharsets.UTF_8;
import static java.nio.file.StandardOpenOption.CREATE_NEW;

public class Example {
    static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(10)).followRedirects(HttpClient.Redirect.NEVER).build();
    static final Map<String, String> DOCUMENTS = Map.of(
            ".html", "text/html", ".pdf", "application/pdf",
            ".docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document");

    public static void main(String[] args) {
        String key = System.getenv("BHASHINI_API_KEY");
        if (key == null || key.isBlank()) {
            System.err.println("Set BHASHINI_API_KEY.");
            System.exit(1);
        }
        try {
            run(args, key.strip());
        } catch (Exception failure) {
            System.err.println("Check the operation, input, connection and output paths. Check usage before retrying.");
            System.exit(1);
        }
    }

    static void run(String[] args, String key) throws Exception {
        String task = args[0];
        int limit = switch (task) {
            case "document", "stream-stt" -> 4;
            case "asr", "stream-tts" -> 3;
            default -> 2;
        };
        if (args.length > limit) throw new IllegalArgumentException();
        String option = args.length > 2 ? args[2] : null;
        String target = args.length > 3 ? args[3] : null;
        String sample = switch (task) {
            case "asr", "stream-stt" -> "audio/telugu.wav";
            case "document" -> "documents/notice.html";
            case "pdf" -> "documents/scan.xml";
            case "ocr" -> "images/notice.jpg";
            case "stream-tts" -> "requests/tts.json";
            case "translate", "transliterate", "batch", "tts", "translate-speak" -> "requests/" + task + ".json";
            default -> throw new IllegalArgumentException();
        };
        Path input = args.length > 1 ? Path.of(args[1]) : Path.of("samples", sample);
        if (task.equals("stream-tts")) {
            SpeechStream.synthesize(key, JsonParser.parseString(Files.readString(input)).getAsJsonObject(),
                    option == null ? "MP3" : option);
            return;
        }
        if (task.equals("stream-stt")) {
            SpeechStream.transcribe(key, input, option == null ? "Telugu" : option, target);
            return;
        }

        String path = task;
        String output = null, expected = null;
        Body body;
        switch (task) {
            case "document" -> {
                path = "translate/document";
                String suffix = extension(input);
                expected = DOCUMENTS.get(suffix);
                output = "translated" + suffix;
                body = multipart(input, DOCUMENTS, Map.of("inputLanguage", option == null ? "English" : option,
                        "outputLanguage", target == null ? "Hindi" : target));
            }
            case "asr" -> body = multipart(input, Map.of(".wav", "audio/wav", ".mp3", "audio/mpeg"),
                    Map.of("language", option == null ? "Telugu" : option));
            case "ocr" -> {
                body = multipart(input, Map.of(".jpg", "image/jpeg", ".jpeg", "image/jpeg", ".pdf", "application/pdf"), Map.of());
                output = "notice.xml";
                expected = "application/xml";
            }
            case "pdf" -> {
                path = "ocr/text-pdf";
                body = new Body("application/xml; charset=utf-8", Files.readAllBytes(input));
                output = "searchable.pdf";
                expected = "application/pdf";
            }
            default -> {
                body = new Body("application/json", JsonParser.parseString(Files.readString(input)).toString().getBytes(UTF_8));
                if (task.equals("batch")) path = "translate/batch";
                if (task.equals("tts") || task.equals("translate-speak")) {
                    path = "synthesize";
                    output = task + ".mp3";
                    expected = "audio/mpeg";
                }
            }
        }
        if (output != null && Files.exists(Path.of(output))) {
            System.err.println("Move the existing " + output + " before running.");
            throw new IOException();
        }
        var request = HttpRequest.newBuilder(URI.create("https://tts.bhashini.ai/v1/" + path))
                .header("X-API-KEY", key).header("Content-Type", body.type())
                .timeout(Duration.ofSeconds(task.equals("document") ? 300 : 120))
                .POST(HttpRequest.BodyPublishers.ofByteArray(body.bytes())).build();
        var response = CLIENT.send(request, HttpResponse.BodyHandlers.ofByteArray());
        if (response.statusCode() != 200) {
            System.err.println("HTTP " + response.statusCode() + ". Check API access, input and credits.");
            throw new IOException();
        }
        byte[] bytes = response.body();
        if (bytes.length == 0) throw new IOException();
        if (output != null) {
            String actual = response.headers().firstValue("Content-Type").orElse("").split(";")[0].strip();
            if (!expected.equalsIgnoreCase(actual) &&
                    !(task.equals("document") && actual.equalsIgnoreCase("application/octet-stream"))) throw new IOException();
            if (task.equals("pdf") && !new String(bytes, 0, 5, UTF_8).equals("%PDF-")) throw new IOException();
            Files.write(Path.of(output), bytes, CREATE_NEW);
            System.out.println("Saved " + output);
        } else {
            String text = new String(bytes, UTF_8);
            if (task.equals("batch")) {
                var translations = JsonParser.parseString(text).getAsJsonObject().getAsJsonArray("translatedSentences");
                if (translations.size() != JsonParser.parseString(new String(body.bytes(), UTF_8)).getAsJsonArray().size())
                    throw new IOException();
                for (var item : translations) {
                    if (item.getAsString().isBlank()) throw new IOException();
                    System.out.println(item.getAsString());
                }
            } else if (task.equals("asr")) {
                System.out.println(JsonParser.parseString(text).getAsJsonObject().get("text").getAsString());
            } else {
                if (text.isBlank()) throw new IOException();
                System.out.println(text);
            }
        }
    }

    record Body(String type, byte[] bytes) {}

    static String extension(Path file) {
        String name = file.getFileName().toString();
        return name.substring(name.lastIndexOf('.')).toLowerCase(Locale.ROOT);
    }

    // The JDK HTTP client needs a multipart boundary and CRLF between parts.
    static Body multipart(Path file, Map<String, String> types, Map<String, String> fields) throws IOException {
        String suffix = extension(file);
        if (!types.containsKey(suffix) || Files.size(file) == 0) throw new IOException();
        String boundary = UUID.randomUUID().toString();
        var out = new ByteArrayOutputStream();
        String part = "--" + boundary + "\r\nContent-Disposition: form-data; name=\"";
        fields.forEach((name, value) -> out.writeBytes((part + name + "\"\r\n\r\n" + value + "\r\n").getBytes(UTF_8)));
        out.writeBytes((part + "file\"; filename=\"" + UUID.randomUUID() + suffix + "\"\r\nContent-Type: "
                + types.get(suffix) + "\r\n\r\n").getBytes(UTF_8));
        Files.copy(file, out);
        out.writeBytes(("\r\n--" + boundary + "--\r\n").getBytes(UTF_8));
        return new Body("multipart/form-data; boundary=" + boundary, out.toByteArray());
    }
}
