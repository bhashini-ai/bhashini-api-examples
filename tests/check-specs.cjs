// Use independent standards parsers in CI, with all references restricted to this document.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const SwaggerParser = require('@apidevtools/swagger-parser')
const { Parser } = require('@asyncapi/parser')

function read(name) {
  return JSON.parse(fs.readFileSync(`.agents/skills/bhashini-api/contracts/${name}.json`, 'utf8'),
    (key, value) => {
      if (key === '$ref') assert.match(value, /^#\//)
      return value
    })
}

async function check() {
  await SwaggerParser.validate(read('openapi'), { resolve: { external: false } })
  const { document, diagnostics } = await new Parser().parse(JSON.stringify(read('asyncapi')))
  const errors = diagnostics.filter(d => d.severity === 0)
  assert.deepEqual(errors.map(d => [d.path.join('.'), d.message]), [])
  assert.ok(document)
}

check().catch(error => {
  console.error(error)
  process.exitCode = 1
})
