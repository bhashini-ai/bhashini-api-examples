using System.Net.WebSockets;
using System.Text.Json;
using System.Text.Json.Serialization;

static class SpeechStream {
    static readonly JsonSerializerOptions Json = new() { DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull };

    public static async Task Synthesize(string key, string file, string encoding, CancellationToken ct) {
        string extension = encoding switch {
            "MP3" => "mp3", "WAV" => "wav", "LINEAR16" => "pcm", _ => throw new ArgumentException()
        };
        var ttsInput = JsonSerializer.Deserialize<JsonElement>(await File.ReadAllBytesAsync(file, ct));
        if (Path.Exists("chunks")) throw new IOException();
        Directory.CreateDirectory("chunks");
        await Run(key, "/stream/tts?encoding=" + encoding, new { @event = "Synthesize", ttsInput },
                  extension, null, ct);
    }

    public static async Task Transcribe(string key, string file, string language, string? target, CancellationToken ct) {
        if (language == target || target == "Auto") throw new ArgumentException();
        var start = new {
            @event = "start", language, useVad = false, translateToLanguage = target,
            inputEncoding = new { encoding = "linear16", samplingRate = 16000, bitsPerSample = 16,
                                  numChannels = 1, isSigned = true, isBigEndian = false }
        };
        await Run(key, "/stt/stream", start, null, ReadPcm(file), ct);
    }

    static byte[] ReadPcm(string file) {
        using var reader = new BinaryReader(File.OpenRead(file));
        string Tag() => System.Text.Encoding.ASCII.GetString(reader.ReadBytes(4));
        if (Tag() != "RIFF") throw new InvalidDataException();
        reader.ReadUInt32();
        if (Tag() != "WAVE") throw new InvalidDataException();
        bool valid = false;
        // Skip optional metadata and padding between RIFF chunks.
        while (reader.BaseStream.Position + 8 <= reader.BaseStream.Length) {
            string tag = Tag();
            long size = reader.ReadUInt32();
            long end = reader.BaseStream.Position + size;
            if (end > reader.BaseStream.Length) throw new InvalidDataException();
            if (tag == "fmt " && size >= 16) {
                valid = reader.ReadUInt16() == 1 && reader.ReadUInt16() == 1 && reader.ReadUInt32() == 16000;
                reader.BaseStream.Position += 6;
                valid = valid && reader.ReadUInt16() == 16;
            }
            if (tag == "data" && valid && size > 0 && size % 2 == 0 && size <= 30 * 32000)
                return reader.ReadBytes((int)size);
            reader.BaseStream.Position = end + size % 2;
        }
        throw new InvalidDataException();
    }

    static async Task Run(string key, string path, object start, string? extension, byte[]? pcm, CancellationToken ct) {
        using var socket = new ClientWebSocket();
        socket.Options.AddSubProtocol("apikey." + key);
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
        deadline.CancelAfter(TimeSpan.FromSeconds(10));
        await socket.ConnectAsync(new Uri("wss://tts.bhashini.ai" + path), deadline.Token);
        deadline.CancelAfter(Timeout.Infinite);
        await socket.SendAsync(JsonSerializer.SerializeToUtf8Bytes(start, Json).AsMemory(),
                               WebSocketMessageType.Text, true, ct);
        // Cancelling ReceiveAsync aborts the socket. Keep it open long enough
        // to send Stop when the caller cancels a synthesis request.
        using var reader = new CancellationTokenSource();
        var receive = Receive(socket, extension, reader.Token);
        try {
            if (pcm != null) {
                for (int i = 0; i < pcm.Length && !receive.IsCompleted; i += 32000) {
                    var packet = pcm.AsMemory(i, Math.Min(32000, pcm.Length - i));
                    await socket.SendAsync(packet, WebSocketMessageType.Binary, true, ct);
                    await Task.Delay(packet.Length / 32, ct);
                }
                if (!receive.IsCompleted)
                    await socket.SendAsync("{\"event\":\"stop\"}"u8.ToArray().AsMemory(), WebSocketMessageType.Text, true, ct);
            }
            await receive.WaitAsync(ct);
        } finally {
            using var close = new CancellationTokenSource(TimeSpan.FromSeconds(3));
            try {
                if (socket.State == WebSocketState.Open) {
                    if (ct.IsCancellationRequested && extension != null)
                        await socket.SendAsync("{\"event\":\"Stop\"}"u8.ToArray().AsMemory(), WebSocketMessageType.Text, true, close.Token);
                    await socket.CloseOutputAsync(WebSocketCloseStatus.NormalClosure, "", close.Token);
                }
            } finally {
                reader.Cancel();
            }
        }
    }

    static async Task Receive(ClientWebSocket socket, string? extension, CancellationToken ct) {
        int count = 0;
        byte[] buffer = new byte[16384];
        while (true) {
            using var message = new MemoryStream();
            ValueWebSocketReceiveResult frame;
            do {
                frame = await socket.ReceiveAsync(buffer.AsMemory(), ct);
                if (frame.MessageType == WebSocketMessageType.Close) throw new EndOfStreamException();
                message.Write(buffer, 0, frame.Count);
            } while (!frame.EndOfMessage);
            if (extension != null && frame.MessageType == WebSocketMessageType.Binary) {
                if (message.Length == 0) continue;
                string file = $"chunks/chunk_{count++}.{extension}";
                await using var destination = File.Open(file, FileMode.CreateNew, FileAccess.Write);
                message.Position = 0;
                await message.CopyToAsync(destination, ct);
                Console.WriteLine($"Saved {file}");
                continue;
            }
            var result = JsonSerializer.Deserialize<JsonElement>(message.ToArray());
            string? kind = result.TryGetProperty("event", out var item) ? item.GetString() : null;
            if (result.TryGetProperty("error", out _) || kind is "error" or "language_detection_failed")
                throw new InvalidDataException();
            if (extension != null && kind == "done") {
                if (count == 0) throw new InvalidDataException();
                return;
            }
            if (extension == null && result.TryGetProperty("transcript", out var text)) {
                bool final = result.GetProperty("isFinal").GetBoolean();
                Console.WriteLine((final ? "Final: " : "Interim: ") + text.GetString());
                if (result.TryGetProperty("translatedTranscript", out var translation))
                    Console.WriteLine("Translation: " + translation.GetString());
                if (final) return;
            }
        }
    }
}
