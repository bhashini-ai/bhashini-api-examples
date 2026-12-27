// Build from the repository root with: go -C go build -o bhashini .
package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mime"
	"mime/multipart"
	"net/http"
	"net/textproto"
	"os"
	"os/signal"
	"path/filepath"
	"strings"
	"time"
)

// Don't forward credentials or replay a POST on redirects.
var client = &http.Client{
	CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
}

func main() {
	key := strings.TrimSpace(os.Getenv("BHASHINI_API_KEY"))
	if key == "" || strings.ContainsAny(key, " \t\r\n") {
		fmt.Fprintln(os.Stderr, "Set BHASHINI_API_KEY.")
		os.Exit(1)
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	err := run(ctx, key, os.Args[1:])
	stop()
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(ctx context.Context, key string, args []string) error {
	usage := errors.New("choose a task and its inputs as shown in go/README.md")
	if len(args) == 0 {
		return usage
	}
	task := args[0]
	maxArgs := 2
	timeout := 120 * time.Second
	var sample string
	switch task {
	case "document":
		sample, maxArgs, timeout = "documents/notice.html", 4, 300*time.Second
	case "asr", "stream-stt":
		sample, maxArgs = "audio/telugu.wav", 3
		if task == "stream-stt" {
			maxArgs = 4
		}
	case "ocr":
		sample = "images/notice.jpg"
	case "pdf":
		sample = "documents/scan.xml"
	case "stream-tts":
		sample, maxArgs = "requests/tts.json", 3
	case "translate", "batch", "transliterate", "tts", "translate-speak":
		sample = "requests/" + task + ".json"
	default:
		return usage
	}
	if len(args) > maxArgs {
		return usage
	}
	arg := func(index int, fallback string) string {
		if len(args) > index {
			return args[index]
		}
		return fallback
	}
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()
	file := arg(1, "samples/"+sample)
	switch task {
	case "stream-tts":
		return synthesize(ctx, key, file, arg(2, "MP3"))
	case "stream-stt":
		return transcribe(ctx, key, file, arg(2, "Telugu"), arg(3, ""))
	}
	source := "English"
	if task == "asr" {
		source = "Telugu"
	}
	return rest(ctx, key, task, file, arg(2, source), arg(3, "Hindi"))
}

func readInput(file string) ([]byte, error) {
	data, err := os.ReadFile(file)
	if err != nil || len(data) == 0 {
		return nil, errors.New("choose a readable, nonempty file")
	}
	return data, nil
}

func saveNew(path string, data []byte) error {
	out, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return errors.New("cannot create output; check permissions and existing files")
	}
	_, err = out.Write(data)
	if closeErr := out.Close(); err != nil || closeErr != nil {
		return errors.New("incomplete file; check disk space and usage before retrying")
	}
	fmt.Println("Saved", path)
	return nil
}

func upload(ext, media string, input []byte, fields map[string]string) ([]byte, string, error) {
	var buf bytes.Buffer
	form := multipart.NewWriter(&buf)
	for name, value := range fields {
		if err := form.WriteField(name, value); err != nil {
			return nil, "", err
		}
	}
	header := textproto.MIMEHeader{}
	header.Set("Content-Disposition", mime.FormatMediaType("form-data", map[string]string{
		"name": "file", "filename": rand.Text() + ext,
	}))
	header.Set("Content-Type", media)
	part, err := form.CreatePart(header)
	if err != nil {
		return nil, "", err
	}
	if _, err := part.Write(input); err != nil {
		return nil, "", err
	}
	if err := form.Close(); err != nil {
		return nil, "", err
	}
	return buf.Bytes(), form.FormDataContentType(), nil
}

func rest(ctx context.Context, key, task, file, source, target string) error {
	input, err := readInput(file)
	if err != nil {
		return err
	}
	path, contentType := task, "application/json"
	var output, expected string
	var batch []json.RawMessage
	switch task {
	case "document", "asr", "ocr":
		ext := strings.ToLower(filepath.Ext(file))
		fields := map[string]string{}
		var media string
		switch task {
		case "document":
			media = map[string]string{".pdf": "application/pdf", ".html": "text/html",
				".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}[ext]
			fields["inputLanguage"], fields["outputLanguage"] = source, target
			path, output, expected = "translate/document", "translated"+ext, media
		case "asr":
			media = map[string]string{".wav": "audio/wav", ".mp3": "audio/mpeg"}[ext]
			fields["language"] = source
		case "ocr":
			media = map[string]string{".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".pdf": "application/pdf"}[ext]
			output, expected = "notice.xml", "application/xml"
		}
		if media == "" {
			return errors.New("unsupported input file type")
		}
		input, contentType, err = upload(ext, media, input, fields)
		if err != nil {
			return err
		}
	case "pdf":
		path, contentType = "ocr/text-pdf", "application/xml; charset=utf-8"
		output, expected = "searchable.pdf", "application/pdf"
	case "batch":
		path = "translate/batch"
		if json.Unmarshal(input, &batch) != nil || len(batch) == 0 {
			return errors.New("expected a nonempty JSON array")
		}
	default:
		if !json.Valid(input) {
			return errors.New("invalid JSON input")
		}
		if task == "tts" || task == "translate-speak" {
			path, output, expected = "synthesize", task+".mp3", "audio/mpeg"
		}
	}
	if output != "" {
		if _, err := os.Lstat(output); !errors.Is(err, os.ErrNotExist) {
			return fmt.Errorf("check permissions or move existing %s before running", output)
		}
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, "https://tts.bhashini.ai/v1/"+path, bytes.NewReader(input))
	if err != nil {
		return err
	}
	req.Header.Set("X-API-KEY", key)
	req.Header.Set("Content-Type", contentType)
	resp, err := client.Do(req)
	if err != nil {
		return errors.New("request interrupted; check usage before retrying")
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("HTTP %d: check API access, input and credits", resp.StatusCode)
	}
	data, err := io.ReadAll(resp.Body)
	if err != nil || len(data) == 0 {
		return errors.New("empty or incomplete response")
	}
	switch {
	case output != "":
		actual, _, _ := mime.ParseMediaType(resp.Header.Get("Content-Type"))
		if actual != expected && !(task == "document" && actual == "application/octet-stream") {
			return errors.New("unexpected response type; no file saved")
		}
		if task == "pdf" && !bytes.HasPrefix(data, []byte("%PDF-")) {
			return errors.New("invalid PDF response")
		}
		return saveNew(output, data)
	case task == "batch":
		var result struct{ TranslatedSentences []string }
		if json.Unmarshal(data, &result) != nil || len(result.TranslatedSentences) != len(batch) {
			return errors.New("expected one translation per input")
		}
		for _, text := range result.TranslatedSentences {
			if strings.TrimSpace(text) == "" {
				return errors.New("missing translation; check prior results before retrying")
			}
			fmt.Println(text)
		}
	case task == "asr":
		var result struct{ Text *string }
		if json.Unmarshal(data, &result) != nil || result.Text == nil {
			return errors.New("expected a transcript")
		}
		fmt.Println(*result.Text)
	default:
		fmt.Println(string(data))
	}
	return nil
}
