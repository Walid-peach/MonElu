import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import openapiTS, { astToString } from 'openapi-typescript'

const SNAPSHOT = new URL('../../ios/Packages/MonEluAPI/Sources/MonEluAPI/openapi.json', import.meta.url)
const OUTPUT = new URL('../src/lib/api-schema.generated.ts', import.meta.url)
const NULL_SCHEMA = { type: 'null' }
const ANNOTATIONS = ['summary', 'title', 'description', 'default', 'examples', 'example', 'format', 'deprecated']

export function withNullsRestored(node) {
  if (Array.isArray(node)) return node.map(withNullsRestored)
  if (node === null || typeof node !== 'object') return node

  const out = Object.fromEntries(
    Object.entries(node)
      .filter(([key]) => !ANNOTATIONS.includes(key))
      .map(([key, value]) => [key, key === 'properties' ? value : withNullsRestored(value)])
  )
  if (!out.properties || typeof out.properties !== 'object') return out

  const required = new Set(node.required ?? [])
  out.properties = Object.fromEntries(
    Object.entries(node.properties).map(([name, schema]) => {
      const bare = withNullsRestored(schema)
      if (required.has(name)) return [name, bare]
      if (schema.default !== undefined && schema.default !== null) {
        required.add(name)
        return [name, bare]
      }
      return [name, { anyOf: [bare, NULL_SCHEMA] }]
    })
  )
  if (required.size) out.required = [...required]
  return out
}

export async function render(snapshot) {
  const ast = await openapiTS(withNullsRestored(snapshot), {
    defaultNonNullable: false,
    alphabetize: true,
  })
  return astToString(ast)
    .split('\n')
    .filter(line => !/^\s*\/\*\*.*\*\/\s*$/.test(line))
    .join('\n')
}

function option(name, fallback) {
  const index = process.argv.indexOf(name)
  return index === -1 ? fileURLToPath(fallback) : process.argv[index + 1]
}

async function main() {
  const snapshot = JSON.parse(readFileSync(option('--snapshot', SNAPSHOT), 'utf8'))
  const fresh = await render(snapshot)
  const target = option('--out', OUTPUT)

  if (process.argv.includes('--check')) {
    const committed = existsSync(target) ? readFileSync(target, 'utf8') : ''
    if (committed !== fresh) {
      console.error(
        `${target} is stale against the OpenAPI snapshot. Run \`npm run generate:api-types\` and commit the result.`
      )
      process.exit(1)
    }
    console.log('API types are current.')
    return
  }

  writeFileSync(target, fresh)
  console.log(`Wrote ${target}`)
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await main()
