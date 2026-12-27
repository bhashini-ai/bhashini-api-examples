#!/usr/bin/env bash
# Run one request from the repository root. Never put the key on curl's command line.
set +x
set -euo pipefail
if [[ -z "${BHASHINI_API_KEY:-}" || "$BHASHINI_API_KEY" =~ [[:space:]] ]]; then
  echo 'Set BHASHINI_API_KEY.' >&2
  exit 1
fi
[[ $# == 1 ]] || { echo 'Choose one task from curl/README.md.' >&2; exit 1; }
path=$1
output=
mime=
case "$1" in
  translate|batch|transliterate|tts|translate-speak)
    case "$1" in
      batch) path=translate/batch ;;
      tts|translate-speak) path=synthesize; output="$1.mp3"; mime=audio/mpeg ;;
    esac
    options=(--header 'Content-Type: application/json' --data-binary "@samples/requests/$1.json")
    ;;
  document)
    path=translate/document
    output=translated.html
    mime=text/html
    options=(-F 'inputLanguage=English' -F 'outputLanguage=Hindi' -F 'file=@samples/documents/notice.html;type=text/html')
    ;;
  asr) options=(-F 'language=Telugu' -F 'file=@samples/audio/telugu.wav;type=audio/wav') ;;
  ocr)
    output=notice.xml
    mime=application/xml
    options=(-F 'file=@samples/images/notice.jpg;type=image/jpeg')
    ;;
  pdf)
    path=ocr/text-pdf
    output=searchable.pdf
    mime=application/pdf
    options=(--header 'Content-Type: application/xml; charset=utf-8' --data-binary @samples/documents/scan.xml)
    ;;
  *) echo 'Unknown task. See curl/README.md.' >&2; exit 1 ;;
esac
if [[ -n "$output" && ( -e "$output" || -L "$output" ) ]]; then
  echo "Move the existing $output before running." >&2
  exit 1
fi
tmp=$(mktemp ./.bhashini-response.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
result=$(printf 'X-API-KEY: %s\n' "$BHASHINI_API_KEY" |
  curl -q --silent --show-error --connect-timeout 10 --max-time 300 --header @- \
    "${options[@]}" --output "$tmp" --write-out '%{http_code} %{content_type}' \
    "https://tts.bhashini.ai/v1/$path")
if [[ $result != '200 '* || ! -s "$tmp" ]]; then
  echo "Unexpected response (HTTP ${result%% *}). Check input, access and usage before retrying." >&2
  exit 1
fi
if [[ -z "$output" ]]; then
  cat "$tmp"
  printf '\n'
elif [[ "$result;" == "200 $mime;"* || ( "$1" == document && "$result;" == "200 application/octet-stream;"* ) ]]; then
  ln "$tmp" "$output"
  echo "Saved $output"
else
  echo 'Unexpected response type. No output saved.' >&2
  exit 1
fi
