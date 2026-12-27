<?php
// Run from the repository root: php php/example.php translate
declare(strict_types=1);

function fail(string $message): never
{
    fwrite(STDERR, $message . PHP_EOL);
    exit(1);
}

function saveNew(string $path, string $data): void
{
    $file = @fopen($path, 'xb');
    if (!$file) {
        fail("Cannot create $path. Check existing files and permissions.");
    }
    $written = fwrite($file, $data);
    $closed = fclose($file);
    if ($written !== strlen($data) || !$closed) {
        fail("Incomplete $path. Check disk space and usage before retrying.");
    }
    echo "Saved $path", PHP_EOL;
}

function run(array $args, string $key): void
{
    $routes = [
        'translate' => 'translate', 'batch' => 'translate/batch', 'document' => 'translate/document',
        'transliterate' => 'transliterate', 'tts' => 'synthesize', 'translate-speak' => 'synthesize',
        'asr' => 'asr', 'ocr' => 'ocr', 'pdf' => 'ocr/text-pdf',
    ];
    $task = $args[1] ?? '';
    $limit = match ($task) { 'document' => 5, 'asr' => 4, default => 3 };
    if (!isset($routes[$task]) || count($args) > $limit) {
        fail('Choose one REST task. See php/README.md.');
    }
    $path = $args[2] ?? match ($task) {
        'document' => 'samples/documents/notice.html',
        'asr' => 'samples/audio/telugu.wav',
        'ocr' => 'samples/images/notice.jpg',
        'pdf' => 'samples/documents/scan.xml',
        default => "samples/requests/$task.json",
    };
    $path = realpath($path);
    if (!$path || !is_file($path) || !is_readable($path) || !filesize($path)) {
        fail('Choose a readable, nonempty local file.');
    }

    $headers = ["X-API-KEY: $key"];
    $output = null;
    $expected = null;
    if (in_array($task, ['document', 'asr', 'ocr'], true)) {
        $types = match ($task) {
            'document' => ['html' => 'text/html', 'pdf' => 'application/pdf',
                'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
            'asr' => ['wav' => 'audio/wav', 'mp3' => 'audio/mpeg'],
            'ocr' => ['jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg', 'pdf' => 'application/pdf'],
        };
        $ext = strtolower(pathinfo($path, PATHINFO_EXTENSION));
        $type = $types[$ext] ?? fail('Unsupported file type for this operation.');
        // Passing an array with CURLFile lets cURL supply the multipart boundary.
        $body = ['file' => new CURLFile($path, $type, bin2hex(random_bytes(12)) . ".$ext")];
        if ($task === 'document') {
            $body['inputLanguage'] = $args[3] ?? 'English';
            $body['outputLanguage'] = $args[4] ?? 'Hindi';
            $output = "translated.$ext";
            $expected = $type;
        } elseif ($task === 'asr') {
            $body['language'] = $args[3] ?? 'Telugu';
        } else {
            $output = 'notice.xml';
            $expected = 'application/xml';
        }
    } else {
        $body = file_get_contents($path);
        if ($task === 'pdf') {
            $headers[] = 'Content-Type: application/xml; charset=utf-8';
            $output = 'searchable.pdf';
            $expected = 'application/pdf';
        } else {
            $input = json_decode($body, false, 512, JSON_THROW_ON_ERROR);
            $headers[] = 'Content-Type: application/json';
            if ($routes[$task] === 'synthesize') {
                $output = "$task.mp3";
                $expected = 'audio/mpeg';
            }
        }
    }

    if ($output && (file_exists($output) || is_link($output))) {
        fail("Move the existing $output before running.");
    }
    $curl = curl_init('https://tts.bhashini.ai/v1/' . $routes[$task]);
    curl_setopt_array($curl, [
        CURLOPT_HTTPHEADER => $headers,
        CURLOPT_POSTFIELDS => $body,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_CONNECTTIMEOUT => 10,
        CURLOPT_TIMEOUT => $task === 'document' ? 300 : 120,
    ]);
    $response = curl_exec($curl);
    $status = curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
    if ($response === false) {
        fail('Connection failed. Check usage before retrying.');
    }
    if ($status !== 200) {
        fail("HTTP $status. Check API access, input and credits.");
    }
    if (!is_string($response) || trim($response) === '') {
        fail('Empty response.');
    }

    if ($output) {
        $mime = strtolower(trim(explode(';', (string)curl_getinfo($curl, CURLINFO_CONTENT_TYPE))[0]));
        if ($mime !== $expected && !($task === 'document' && $mime === 'application/octet-stream')) {
            fail('Unexpected file type. No output saved.');
        }
        if ($task === 'pdf' && !str_starts_with($response, '%PDF-')) {
            fail('Invalid PDF. No output saved.');
        }
        saveNew($output, $response);
    } elseif ($task === 'batch') {
        $items = json_decode($response, false, 512, JSON_THROW_ON_ERROR)->translatedSentences ?? null;
        if (!is_array($items) || count($items) !== count($input)) {
            fail('Expected one translation per item.');
        }
        foreach ($items as $item) {
            if (!is_string($item) || trim($item) === '') {
                fail('Missing translation. Check prior results before retrying.');
            }
            echo $item, PHP_EOL;
        }
    } elseif ($task === 'asr') {
        $text = json_decode($response, false, 512, JSON_THROW_ON_ERROR)->text ?? null;
        if (!is_string($text)) {
            fail('Expected a transcript.');
        }
        echo $text, PHP_EOL;
    } else {
        echo $response, PHP_EOL;
    }
}

if (PHP_SAPI !== 'cli') {
    exit;
}
$key = trim((string)getenv('BHASHINI_API_KEY'));
if ($key === '' || preg_match('/\s/', $key)) {
    fail('Set BHASHINI_API_KEY.');
}
if (!extension_loaded('curl')) {
    fail('Enable the PHP cURL extension.');
}
try {
    run($argv, $key);
} catch (Throwable) {
    fail('Check the input and response format. Check usage before retrying.');
}
