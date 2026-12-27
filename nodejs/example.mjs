// Run from the repository root, e.g. node nodejs/example.mjs translate
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { extname } from 'node:path'
import { stream } from './stream.mjs'

const base = 'https://tts.bhashini.ai/v1/'
const docs = {
  '.html': 'text/html', '.pdf': 'application/pdf',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
}

function upload(path, types, fields = {}) {
  const suffix = extname(path).toLowerCase()
  const bytes = readFileSync(path)
  if (!Object.hasOwn(types, suffix) || !bytes.length) throw Error('Invalid input')
  const form = new FormData()
  for (const [name, value] of Object.entries(fields)) form.append(name, value)
  form.append('file', new Blob([bytes], { type: types[suffix] }), crypto.randomUUID() + suffix)
  return form
}

function readJson(task, file) {
  return JSON.parse(readFileSync(file ?? 'samples/requests/' + task + '.json', 'utf8'))
}

function request(task, file, source, target) {
  switch (task) {
    case 'asr':
      return { path: 'asr', body: upload(file ?? 'samples/audio/telugu.wav',
        { '.wav': 'audio/wav', '.mp3': 'audio/mpeg' }, { language: source ?? 'Telugu' }) }
    case 'ocr':
      return { path: 'ocr', body: upload(file ?? 'samples/images/notice.jpg',
        { '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.pdf': 'application/pdf' }),
        output: 'notice.xml', mime: 'application/xml' }
    case 'pdf':
      return { path: 'ocr/text-pdf', body: readFileSync(file ?? 'samples/documents/scan.xml'),
        type: 'application/xml; charset=utf-8', output: 'searchable.pdf', mime: 'application/pdf' }
    case 'document': {
      const input = file ?? 'samples/documents/notice.html'
      const suffix = extname(input).toLowerCase()
      return { path: 'translate/document', body: upload(input, docs,
        { inputLanguage: source ?? 'English', outputLanguage: target ?? 'Hindi' }),
        output: 'translated' + suffix, mime: docs[suffix] }
    }
    default: {
      const paths = { translate: 'translate', batch: 'translate/batch', transliterate: 'transliterate',
        tts: 'synthesize', 'translate-speak': 'synthesize' }
      if (!Object.hasOwn(paths, task)) throw Error('Unknown operation')
      const input = readJson(task, file)
      const audio = paths[task] === 'synthesize' ? { output: task + '.mp3', mime: 'audio/mpeg' } : {}
      return { path: paths[task], type: 'application/json', body: JSON.stringify(input), ...audio }
    }
  }
}

async function rest(key, task, { path, type, body, output, mime }) {
  if (output && existsSync(output)) return fail('Move the existing ' + output + ' before running.')
  const headers = { 'X-API-KEY': key }
  if (type) headers['Content-Type'] = type // FormData sets its own multipart boundary.
  const response = await fetch(base + path, {
    method: 'POST', headers, body, redirect: 'error',
    signal: AbortSignal.timeout(task === 'document' ? 300000 : 120000),
  })
  if (response.status !== 200) return fail('HTTP ' + response.status + '. Check API access, input and credits.')
  if (output) {
    const actual = response.headers.get('content-type')?.split(';')[0].trim().toLowerCase()
    if (actual !== mime && !(task === 'document' && actual === 'application/octet-stream')) throw Error()
    const bytes = Buffer.from(await response.arrayBuffer())
    if (!bytes.length || (task === 'pdf' && bytes.toString('ascii', 0, 5) !== '%PDF-')) throw Error()
    writeFileSync(output, bytes, { flag: 'wx' })
    console.log('Saved', output)
  } else if (task === 'batch') {
    const { translatedSentences } = await response.json()
    if (!Array.isArray(translatedSentences) || translatedSentences.length !== JSON.parse(body).length ||
        translatedSentences.some(text => !text.trim())) throw Error()
    console.log(translatedSentences.join('\n'))
  } else if (task === 'asr') {
    const { text } = await response.json()
    if (typeof text !== 'string') throw Error()
    console.log(text)
  } else {
    const text = await response.text()
    if (!text.trim()) throw Error()
    console.log(text)
  }
}

function fail(message) {
  console.error(message)
  process.exitCode = 1
}

const [task, file, option, target, ...extra] = process.argv.slice(2)
const key = process.env.BHASHINI_API_KEY?.trim()
try {
  if (!key || /\s/.test(key)) fail('Set BHASHINI_API_KEY.')
  else if (!task || extra.length || (target && !['stream-stt', 'document'].includes(task)) ||
    (option && !['asr', 'document', 'stream-stt', 'stream-tts'].includes(task))) fail('See nodejs/README.md for usage.')
  else if (task === 'stream-stt') await stream(key, { file: file ?? 'samples/audio/telugu.wav',
    language: option ?? 'Telugu', target })
  else if (task === 'stream-tts') await stream(key, { tts: readJson('tts', file), encoding: option ?? 'MP3' })
  else await rest(key, task, request(task, file, option, target))
} catch {
  fail('Check the operation, input, connection and output paths. Check usage before retrying.')
}
