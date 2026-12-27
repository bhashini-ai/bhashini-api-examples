using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;

var key = Environment.GetEnvironmentVariable("BHASHINI_API_KEY")?.Trim();
if (string.IsNullOrEmpty(key)) {
    Console.Error.WriteLine("Set BHASHINI_API_KEY.");
    return 1;
}

using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(args.FirstOrDefault() == "document" ? 300 : 120));
Console.CancelKeyPress += (_, e) => { e.Cancel = true; timeout.Cancel(); };
try {
    string task = args[0];
    int limit = task switch { "document" or "stream-stt" => 4, "asr" or "stream-tts" => 3, _ => 2 };
    if (args.Length > limit) throw new ArgumentException();
    string sample = task switch {
        "asr" or "stream-stt" => "audio/telugu.wav",
        "document" => "documents/notice.html",
        "ocr" => "images/notice.jpg",
        "pdf" => "documents/scan.xml",
        "stream-tts" => "requests/tts.json",
        "translate" or "batch" or "transliterate" or "tts" or "translate-speak" => $"requests/{task}.json",
        _ => throw new ArgumentException()
    };
    string file = args.ElementAtOrDefault(1) ?? "samples/" + sample;
    string? option = args.ElementAtOrDefault(2);
    string? target = args.ElementAtOrDefault(3);
    if (task == "stream-tts")
        await SpeechStream.Synthesize(key, file, option ?? "MP3", timeout.Token);
    else if (task == "stream-stt")
        await SpeechStream.Transcribe(key, file, option ?? "Telugu", target, timeout.Token);
    else
        await Rest(task, file, option, target, key, timeout.Token);
    return 0;
} catch (OperationCanceledException) {
    Console.Error.WriteLine("Cancelled or timed out. Earlier results may be incomplete.");
    return 1;
} catch (Exception) {
    Console.Error.WriteLine("Check the operation, input, connection and output paths. Check usage before retrying.");
    return 1;
}

static MultipartFormDataContent Upload(string file, byte[] data, string type) {
    var form = new MultipartFormDataContent();
    var part = new ByteArrayContent(data);
    part.Headers.ContentType = new MediaTypeHeaderValue(type);
    form.Add(part, "file", Guid.NewGuid().ToString("N") + Path.GetExtension(file).ToLowerInvariant());
    return form;
}

static async Task Rest(string task, string file, string? option, string? target, string key, CancellationToken ct) {
    string path = task;
    string? output = null, expected = null;
    string suffix = Path.GetExtension(file).ToLowerInvariant();
    var input = await File.ReadAllBytesAsync(file, ct);
    if (input.Length == 0) throw new InvalidDataException();
    using var request = new HttpRequestMessage { Method = HttpMethod.Post };
    switch (task) {
        case "document":
            path = "translate/document";
            expected = suffix switch {
                ".html" => "text/html", ".pdf" => "application/pdf",
                ".docx" => "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                _ => throw new ArgumentException()
            };
            output = "translated" + suffix;
            var doc = Upload(file, input, expected);
            doc.Add(new StringContent(option ?? "English"), "inputLanguage");
            doc.Add(new StringContent(target ?? "Hindi"), "outputLanguage");
            request.Content = doc;
            break;
        case "asr":
            var audio = Upload(file, input, suffix switch {
                ".wav" => "audio/wav", ".mp3" => "audio/mpeg", _ => throw new ArgumentException()
            });
            audio.Add(new StringContent(option ?? "Telugu"), "language");
            request.Content = audio;
            break;
        case "ocr":
            request.Content = Upload(file, input, suffix switch {
                ".jpg" or ".jpeg" => "image/jpeg", ".pdf" => "application/pdf", _ => throw new ArgumentException()
            });
            expected = "application/xml";
            output = "notice.xml";
            break;
        case "pdf":
            path = "ocr/text-pdf";
            request.Content = new ByteArrayContent(input);
            request.Content.Headers.ContentType = MediaTypeHeaderValue.Parse("application/xml; charset=utf-8");
            expected = "application/pdf";
            output = "searchable.pdf";
            break;
        default:
            var json = JsonSerializer.Deserialize<JsonElement>(input);
            request.Content = new StringContent(json.GetRawText(), Encoding.UTF8, "application/json");
            if (task == "batch") path = "translate/batch";
            if (task is "tts" or "translate-speak") {
                path = "synthesize";
                expected = "audio/mpeg";
                output = task + ".mp3";
            }
            break;
    }
    if (output != null && Path.Exists(output)) {
        Console.Error.WriteLine($"Move the existing {output} before running.");
        throw new IOException();
    }
    using var http = new HttpClient(new HttpClientHandler { AllowAutoRedirect = false }) {
        Timeout = Timeout.InfiniteTimeSpan
    };
    request.RequestUri = new Uri("https://tts.bhashini.ai/v1/" + path);
    request.Headers.Add("X-API-KEY", key);
    using var response = await http.SendAsync(request, ct);
    if (response.StatusCode != HttpStatusCode.OK) {
        Console.Error.WriteLine($"HTTP {(int)response.StatusCode}. Check API access, input and credits.");
        throw new HttpRequestException();
    }
    var bytes = await response.Content.ReadAsByteArrayAsync(ct);
    if (bytes.Length == 0) throw new InvalidDataException();
    if (output != null) {
        string? actual = response.Content.Headers.ContentType?.MediaType?.ToLowerInvariant();
        if (actual != expected && !(task == "document" && actual == "application/octet-stream"))
            throw new InvalidDataException();
        if (task == "pdf" && !bytes.AsSpan().StartsWith("%PDF-"u8)) throw new InvalidDataException();
        await using var destination = File.Open(output, FileMode.CreateNew, FileAccess.Write);
        await destination.WriteAsync(bytes, ct);
        Console.WriteLine($"Saved {output}");
    } else if (task == "batch") {
        var items = JsonSerializer.Deserialize<JsonElement>(bytes).GetProperty("translatedSentences");
        if (items.GetArrayLength() != JsonSerializer.Deserialize<JsonElement>(input).GetArrayLength())
            throw new InvalidDataException();
        foreach (var item in items.EnumerateArray()) {
            if (string.IsNullOrWhiteSpace(item.GetString())) throw new InvalidDataException();
            Console.WriteLine(item.GetString());
        }
    } else if (task == "asr") {
        Console.WriteLine(JsonSerializer.Deserialize<JsonElement>(bytes).GetProperty("text").GetString());
    } else {
        var text = Encoding.UTF8.GetString(bytes);
        if (string.IsNullOrWhiteSpace(text)) throw new InvalidDataException();
        Console.WriteLine(text);
    }
}
