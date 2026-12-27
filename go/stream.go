package main

import (
	"context"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"time"

	"github.com/coder/websocket"
)

func synthesize(ctx context.Context, key, file, encoding string) error {
	ext := map[string]string{"MP3": "mp3", "WAV": "wav", "LINEAR16": "pcm"}[encoding]
	if ext == "" {
		return errors.New("choose MP3, WAV or LINEAR16")
	}
	input, err := readInput(file)
	if err != nil {
		return err
	}
	if !json.Valid(input) {
		return errors.New("invalid speech JSON")
	}
	if err := os.Mkdir("chunks", 0700); err != nil {
		return errors.New("move the existing chunks directory or check permissions")
	}
	start := map[string]any{"event": "Synthesize", "ttsInput": json.RawMessage(input)}
	return stream(ctx, key, "/stream/tts?encoding="+encoding, start, nil, ext)
}

func transcribe(ctx context.Context, key, file, language, target string) error {
	if language == "" || target == language || target == "Auto" {
		return errors.New("choose a spoken language and a different translation target")
	}
	wav, err := readInput(file)
	if err != nil {
		return err
	}
	pcm := readPCM(wav)
	if pcm == nil {
		return errors.New("choose a 16 kHz mono PCM16 WAV of up to 30 seconds")
	}
	start := map[string]any{
		"event": "start", "language": language, "useVad": false,
		"inputEncoding": map[string]any{"encoding": "linear16", "samplingRate": 16000,
			"bitsPerSample": 16, "numChannels": 1, "isSigned": true, "isBigEndian": false},
	}
	if target != "" {
		start["translateToLanguage"] = target
	}
	return stream(ctx, key, "/stt/stream", start, pcm, "")
}

// WAV headers can contain optional metadata and padding. Send only the data chunk.
func readPCM(wav []byte) []byte {
	if len(wav) < 12 || string(wav[:4]) != "RIFF" || string(wav[8:12]) != "WAVE" {
		return nil
	}
	le := binary.LittleEndian
	valid := false
	for chunks := wav[12:]; len(chunks) >= 8; {
		size := int64(le.Uint32(chunks[4:]))
		if size > int64(len(chunks)-8) {
			return nil
		}
		body := chunks[8 : 8+size]
		switch string(chunks[:4]) {
		case "fmt ":
			valid = size >= 16 && le.Uint16(body) == 1 && le.Uint16(body[2:]) == 1 &&
				le.Uint32(body[4:]) == 16000 && le.Uint16(body[14:]) == 16
		case "data":
			if valid && size > 0 && size%2 == 0 && size <= 30*32000 {
				return body
			}
			return nil
		}
		next := 8 + size + size%2
		if next > int64(len(chunks)) {
			return nil
		}
		chunks = chunks[next:]
	}
	return nil
}

type message struct {
	kind websocket.MessageType
	data []byte
}

// Keep reads independent of cancellation so the writer can send Stop before closing.
func receive(ctx context.Context, conn *websocket.Conn, messages chan<- message) {
	defer close(messages)
	for {
		kind, data, err := conn.Read(context.Background())
		if err != nil {
			return
		}
		select {
		case messages <- message{kind, data}:
		case <-ctx.Done():
			return
		}
	}
}

func stream(ctx context.Context, key, path string, start map[string]any, pcm []byte, ext string) error {
	dial, cancel := context.WithTimeout(ctx, 10*time.Second)
	conn, _, err := websocket.Dial(dial, "wss://tts.bhashini.ai"+path, &websocket.DialOptions{
		HTTPClient: client, Subprotocols: []string{"apikey." + key},
	})
	cancel()
	if err != nil {
		return errors.New("cannot connect; check API access and network")
	}
	defer conn.CloseNow()
	conn.SetReadLimit(16 << 20)
	ctx, stop := context.WithCancel(ctx)
	defer stop()
	messages := make(chan message)
	go receive(ctx, conn, messages)

	send := func(value any) error {
		data, err := json.Marshal(value)
		if err != nil || conn.Write(ctx, websocket.MessageText, data) != nil {
			return errors.New("could not send control message")
		}
		return nil
	}
	if err := send(start); err != nil {
		return err
	}
	count := 0
	var next <-chan time.Time
	if ext == "" {
		next = time.After(0)
	}
	for {
		select {
		case <-ctx.Done():
			if ext != "" {
				finish, cancel := context.WithTimeout(context.Background(), 2*time.Second)
				conn.Write(finish, websocket.MessageText, []byte("{\"event\":\"Stop\"}"))
				cancel()
			}
			return errors.New("stream interrupted; check partial output and usage before retrying")
		case <-next:
			if len(pcm) == 0 {
				if err := send(map[string]string{"event": "stop"}); err != nil {
					return err
				}
				next = nil // Keep listening for the final transcript.
				continue
			}
			n := min(len(pcm), 32000)
			if conn.Write(ctx, websocket.MessageBinary, pcm[:n]) != nil {
				return errors.New("could not send audio")
			}
			pcm = pcm[n:]
			next = time.After(time.Duration(n) * time.Second / 32000)
		case msg, ok := <-messages:
			if !ok {
				return errors.New("stream closed before completion; check usage before retrying")
			}
			if msg.kind == websocket.MessageBinary && ext != "" {
				if len(msg.data) > 0 {
					if err := saveNew(fmt.Sprintf("chunks/chunk_%d.%s", count, ext), msg.data); err != nil {
						return err
					}
					count++
				}
				continue
			}
			var result struct {
				Event                string
				Error                json.RawMessage
				Transcript           *string
				TranslatedTranscript *string
				IsFinal              bool
			}
			if json.Unmarshal(msg.data, &result) != nil || result.Error != nil ||
				result.Event == "error" || result.Event == "language_detection_failed" {
				return errors.New("speech service error; check input, access and credits")
			}
			if ext != "" && result.Event == "done" {
				if count == 0 {
					return errors.New("no audio received")
				}
				conn.Close(websocket.StatusNormalClosure, "")
				return nil
			}
			if ext == "" && result.Transcript != nil {
				label := "Interim:"
				if result.IsFinal {
					label = "Final:"
				}
				fmt.Println(label, *result.Transcript)
				if result.TranslatedTranscript != nil {
					fmt.Println("Translation:", *result.TranslatedTranscript)
				}
				if result.IsFinal {
					conn.Close(websocket.StatusNormalClosure, "")
					return nil
				}
			}
		}
	}
}
