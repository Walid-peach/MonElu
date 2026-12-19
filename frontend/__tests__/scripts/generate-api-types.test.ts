/** @jest-environment node */
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

const FRONTEND = path.resolve(__dirname, '../..')
const SNAPSHOT = path.resolve(FRONTEND, '../ios/Packages/MonEluAPI/Sources/MonEluAPI/openapi.json')
const GENERATED = path.join(FRONTEND, 'src/lib/api-schema.generated.ts')

function generator(...args: string[]) {
  return spawnSync(process.execPath, ['scripts/generate-api-types.mjs', ...args], {
    cwd: FRONTEND,
    encoding: 'utf8',
  })
}

function schemaBlock(name: string): string {
  const source = readFileSync(GENERATED, 'utf8')
  const start = source.indexOf(`        ${name}: {`)
  expect(start).toBeGreaterThan(-1)
  return source.slice(start, source.indexOf('\n        };', start))
}

describe('generate-api-types', () => {
  it('passes the check against the committed OpenAPI snapshot', () => {
    const result = generator('--check')
    expect(result.stderr).toBe('')
    expect(result.status).toBe(0)
  })

  it('fails the check when the snapshot no longer matches the committed types', () => {
    const document = JSON.parse(readFileSync(SNAPSHOT, 'utf8'))
    delete document.components.schemas.VoteSummary.properties.theme
    const stale = path.join(mkdtempSync(path.join(tmpdir(), 'api-types-')), 'openapi.json')
    writeFileSync(stale, JSON.stringify(document))

    const result = generator('--check', '--snapshot', stale)
    expect(result.status).toBe(1)
    expect(result.stderr).toContain('npm run generate:api-types')
  })

  it('types a field the API may send as null as nullable', () => {
    const vote = schemaBlock('VoteSummary')
    expect(vote).toContain('voted_at?: string | null;')
    expect(vote).toContain('result?: string | null;')
    expect(vote).toContain('vote_id: string;')
  })

  it('types a field with a default as always present', () => {
    expect(schemaBlock('LoiActe')).toContain('amendement_count: number;')
  })
})
