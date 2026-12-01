import fc from 'fast-check'

import { searchAddresses, MAX_SUGGESTIONS, PRECISE_TYPES } from '@/lib/address'
import { anScrutinUrl } from '@/lib/an'
import type { Deputy } from '@/lib/api'
import { buildDeputyMarkdown } from '@/lib/markdown'
import { PORTRAIT_IDS } from '@/lib/portraitIds'
import { portraitUpstream } from '@/lib/portraits'
import { scrubPrivateUrl, PRIVATE_QUERY_HOSTS } from '@/lib/sentryPrivacy'

const isoDate = fc
  .date({ min: new Date('2024-07-07T00:00:00Z'), max: new Date('2027-06-30T00:00:00Z'), noInvalidDate: true })
  .map(d => d.toISOString().slice(0, 10))

describe('Markdown twin of a deputy page (MON-271)', () => {
  it('never prints "Invalid Date", whichever mandate dates are missing', () => {
    fc.assert(
      fc.property(fc.option(isoDate), fc.option(isoDate), (start, end) => {
        const deputy: Deputy = {
          deputy_id: 'PA1',
          full_name: 'Alice Martin',
          first_name: 'Alice',
          last_name: 'Martin',
          party: null,
          department: null,
          photo_url: null,
          mandate_start: start,
          mandate_end: end,
        }
        const markdown = buildDeputyMarkdown({ deputy, scorecard: null, alignment: null, recentVotes: [] })
        expect(markdown).not.toContain('Invalid Date')
      })
    )
  })
})

describe('Portrait proxy (MON-251)', () => {
  const known = [...PORTRAIT_IDS]

  it('fetches upstream only for a sitting deputy, whatever the segment', () => {
    fc.assert(
      fc.property(
        fc.oneof(
          fc.constantFrom(...known),
          fc.stringMatching(/^\d{1,9}$/),
          fc.string(),
          fc
            .tuple(fc.string({ maxLength: 4 }), fc.constantFrom(...known), fc.string({ maxLength: 4 }))
            .map(([before, id, after]) => before + id + after)
        ),
        fc.boolean(),
        (id, withExtension) => {
          const upstream = portraitUpstream(withExtension ? `${id}.jpg` : id)
          if (PORTRAIT_IDS.has(id)) {
            expect(upstream).toMatch(new RegExp(`/${id}\\.jpg$`))
          } else {
            expect(upstream).toBeNull()
          }
        }
      )
    )
  })
})

describe('Official scrutin link (#617)', () => {
  it('points at the AN page that exists for any scrutin uid, and at nothing else', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 999 }),
        fc.integer({ min: 1, max: 99999 }),
        fc.string({ maxLength: 10 }),
        fc.string({ maxLength: 10 }),
        (legislature, number, before, after) => {
          const uid = `VTANR5L${legislature}V${number}`
          expect(anScrutinUrl(uid)).toBe(
            `https://www.assemblee-nationale.fr/dyn/${legislature}/scrutins/${number}`
          )
          const wrapped = before + uid + after
          if (!/^VTANR5L\d{1,3}V\d{1,9}$/.test(wrapped)) expect(anScrutinUrl(wrapped)).toBeNull()
        }
      )
    )
  })
})

describe('Sentry breadcrumbs (#663)', () => {
  const query = fc.stringMatching(/^[a-z0-9=&+%]{1,30}$/)
  const path = fc.stringMatching(/^(\/[a-z0-9-]{1,10}){0,3}$/)

  it('drops what the visitor typed from any URL to a lookup host, and leaves others alone', () => {
    fc.assert(
      fc.property(
        fc.constantFrom(...PRIVATE_QUERY_HOSTS, 'api.example.test', 'mon-elu.vercel.app'),
        path,
        query,
        fc.boolean(),
        (host, p, q, withFragment) => {
          const url = `https://${host}${p}?${q}${withFragment ? '#x' : ''}`
          const scrubbed = scrubPrivateUrl(url)
          if (PRIVATE_QUERY_HOSTS.includes(host)) {
            expect(scrubbed).not.toContain('?')
            expect(scrubbed).not.toContain('#')
            expect(scrubbed.startsWith(`https://${host}`)).toBe(true)
          } else {
            expect(scrubbed).toBe(url)
          }
        }
      )
    )
  })
})

describe('Address suggestions (#663)', () => {
  const feature = fc.record({
    type: fc.constantFrom('housenumber', 'locality', 'street', 'municipality'),
    label: fc.stringMatching(/^[A-Za-z0-9 ]{1,20}$/),
    lon: fc.double({ min: -5, max: 9, noNaN: true }),
    lat: fc.double({ min: 41, max: 51, noNaN: true }),
  })

  const realFetch = global.fetch

  afterEach(() => {
    global.fetch = realFetch
    jest.restoreAllMocks()
  })

  it('offers the first precise addresses the geocoder knows, up to the cap', async () => {
    await fc.assert(
      fc.asyncProperty(fc.array(feature, { maxLength: 15 }), async features => {
        global.fetch = jest.fn(async (input: RequestInfo | URL) => {
          const limit = Number(new URL(String(input)).searchParams.get('limit'))
          const body = {
            features: features.slice(0, limit).map(f => ({
              geometry: { type: 'Point', coordinates: [f.lon, f.lat] },
              properties: { label: f.label, context: '', type: f.type },
            })),
          }
          return { ok: true, json: async () => body } as Response
        }) as typeof fetch
        const suggestions = await searchAddresses('8 boulevard du port')
        const expected = features
          .filter(f => PRECISE_TYPES.has(f.type))
          .slice(0, MAX_SUGGESTIONS)
          .map(f => f.label)
        expect(suggestions.map(s => s.label)).toEqual(expected)
      })
    )
  })
})
