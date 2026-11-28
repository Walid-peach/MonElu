import { render } from '@testing-library/react'
import fc from 'fast-check'

import { JsonLd } from '@/components/JsonLd'

describe('JSON-LD script content', () => {
  it('can never close its <script> early, and still parses to the same data', () => {
    fc.assert(
      fc.property(fc.dictionary(fc.string(), fc.oneof(fc.string(), fc.integer(), fc.boolean())), data => {
        const { container, unmount } = render(<JsonLd data={data} />)
        const script = container.querySelector('script[type="application/ld+json"]')!
        expect(script.innerHTML).not.toContain('<')
        expect(JSON.parse(script.innerHTML)).toEqual(data)
        unmount()
      }),
      { numRuns: 200 }
    )
  })
})
