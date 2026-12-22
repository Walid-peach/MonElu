import { apiOrigin } from '@/config/api'

describe('apiOrigin', () => {
  it('uses the configured origin', () => {
    expect(apiOrigin('https://api.example.test')).toBe('https://api.example.test')
  })

  it('drops a trailing slash so paths join cleanly', () => {
    expect(apiOrigin('https://api.example.test/')).toBe('https://api.example.test')
  })

  it('falls back to the default when unset or blank', () => {
    expect(apiOrigin(undefined)).toBe(apiOrigin(''))
    expect(apiOrigin('  ')).toBe(apiOrigin(undefined))
    expect(apiOrigin(undefined)).toMatch(/^https:\/\/[^/]+$/)
  })
})
