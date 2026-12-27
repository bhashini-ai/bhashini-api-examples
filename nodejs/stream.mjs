import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'

// RIFF can contain metadata before the samples. Never send WAV headers as audio.
function readPcm(path) {
  const wav = readFileSync(path)
  const tag = offset => wav.toString('ascii', offset, offset + 4)
  if (tag(0) !== 'RIFF' || tag(8) !== 'WAVE') throw Error()
  let valid = false
  for (let i = 12; i + 8 <= wav.length;) {
    const size = wav.readUInt32LE(i + 4)
    const start = i + 8
    if (start + size > wav.length) throw Error()
    if (tag(i) === 'fmt ') {
      valid = size >= 16 && wav.readUInt16LE(start) === 1 && wav.readUInt16LE(start + 2) === 1 &&
        wav.readUInt32LE(start + 4) === 16000 && wav.readUInt16LE(start + 14) === 16
    }
    if (tag(i) === 'data' && valid && size && size % 2 === 0 && size <= 30 * 32000)
      return wav.subarray(start, start + size)
    i = start + size + (size % 2)
  }
  throw Error('Expected a short 16 kHz mono PCM16 WAV')
}

export async function stream(key, { tts, encoding, file, language, target }) {
  const extension = { MP3: 'mp3', WAV: 'wav', LINEAR16: 'pcm' }
  if (tts && !Object.hasOwn(extension, encoding)) throw Error()
  if (target && (target === language || target === 'Auto')) throw Error()
  const pcm = tts ? null : readPcm(file)
  if (tts) mkdirSync('chunks')
  const path = tts ? '/stream/tts?encoding=' + encoding : '/stt/stream'
  const socket = new WebSocket('wss://tts.bhashini.ai' + path, 'apikey.' + key)
  socket.binaryType = 'arraybuffer'
  let timer, next, offset = 0, count = 0
  const send = message => socket.send(JSON.stringify(message))
  function packet() {
    if (socket.readyState !== WebSocket.OPEN) return
    if (offset === pcm.length) return send({ event: 'stop' })
    const bytes = pcm.subarray(offset, offset + 32000)
    socket.send(bytes)
    offset += bytes.length
    next = setTimeout(packet, bytes.length / 32)
  }
  function cancel() {
    if (socket.readyState === WebSocket.OPEN) send({ event: tts ? 'Stop' : 'stop' })
    socket.close()
  }
  process.once('SIGINT', cancel)
  try {
    await new Promise((resolve, reject) => {
      timer = setTimeout(reject, 120000)
      socket.onerror = socket.onclose = () => reject(Error('Interrupted stream'))
      socket.onopen = () => {
        if (tts) return send({ event: 'Synthesize', ttsInput: tts })
        send({ event: 'start', language, translateToLanguage: target, useVad: false,
          inputEncoding: { encoding: 'linear16', samplingRate: 16000, bitsPerSample: 16,
            numChannels: 1, isSigned: true, isBigEndian: false } })
        packet()
      }
      socket.onmessage = ({ data }) => {
        try {
          if (tts && data instanceof ArrayBuffer) {
            if (!data.byteLength) return
            const name = 'chunks/chunk_' + count++ + '.' + extension[encoding]
            writeFileSync(name, Buffer.from(data), { flag: 'wx' })
            console.log('Saved', name)
            return
          }
          const result = JSON.parse(data)
          if ('error' in result || ['error', 'language_detection_failed'].includes(result.event)) return reject()
          if (tts && result.event === 'done') return count ? resolve() : reject()
          if (!tts && typeof result.transcript === 'string') {
            console.log(result.isFinal ? 'Final:' : 'Interim:', result.transcript)
            if (result.translatedTranscript) console.log('Translation:', result.translatedTranscript)
            if (result.isFinal === true) resolve()
          }
        } catch (error) {
          reject(error)
        }
      }
    })
  } finally {
    process.removeListener('SIGINT', cancel)
    clearTimeout(timer)
    clearTimeout(next)
    socket.close()
  }
}
