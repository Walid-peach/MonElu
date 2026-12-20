import { groupArcs, groupRank, layoutSeats, ringDistribution, type HemicycleDeputy } from '@/lib/hemicycle'

const PARTIES = ['LFI', 'GDR', 'ECS', 'SOC', 'LIOT', 'DEM', 'EPR', 'HOR', 'DR', 'UDR', 'RN', 'NI', null, 'XYZ']
const POSITIONS = ['pour', 'contre', 'abstention', 'nonVotant', null, 'bogus']

function chamber(size: number): HemicycleDeputy[] {
  return Array.from({ length: size }, (_, i) => ({
    deputy_id: `PA${i}`,
    full_name: `Député ${(i * 7919) % 1009}`,
    party: PARTIES[(i * 31) % PARTIES.length]!,
    position: POSITIONS[(i * 17) % POSITIONS.length]!,
  }))
}

const SIZES = Array.from({ length: 700 }, (_, i) => i + 1)

describe('ringDistribution', () => {
  it('hands out exactly the seats asked for, none negative, outer rings never thinner', () => {
    for (const total of SIZES) {
      for (let rings = 3; rings <= 11; rings++) {
        const counts = ringDistribution(total, rings)
        expect(counts.reduce((a, b) => a + b, 0)).toBe(total)
        expect(counts.every(c => c >= 0)).toBe(true)
        for (let i = 1; i < counts.length; i++) expect(counts[i]!).toBeGreaterThanOrEqual(counts[i - 1]!)
      }
    }
  })
})

describe('layoutSeats on every chamber size up to 700', () => {
  it('gives each deputy exactly one seat, and no two seats the same spot', () => {
    for (const size of SIZES) {
      const seats = layoutSeats(chamber(size))
      expect(seats).toHaveLength(size)
      expect(new Set(seats.map(s => s.deputy.deputy_id)).size).toBe(size)
      expect(new Set(seats.map(s => `${s.x},${s.y}`)).size).toBe(size)
    }
  })

  it('keeps every group in one contiguous run from left to right', () => {
    for (const size of [1, 2, 13, 100, 576, 577, 578]) {
      const ranks = layoutSeats(chamber(size)).map(s => groupRank(s.deputy.party))
      expect(ranks).toEqual([...ranks].sort((a, b) => a - b))
    }
  })

  it('gives the group arcs the whole half-disc, one seat per deputy', () => {
    for (const size of SIZES) {
      const arcs = groupArcs(chamber(size))
      expect(arcs.reduce((n, a) => n + a.seatCount, 0)).toBe(size)
      expect(arcs[0]!.startAngle).toBe(Math.PI)
      expect(arcs[arcs.length - 1]!.endAngle).toBeCloseTo(0, 9)
      for (const arc of arcs) {
        expect(Object.values(arc.counts).reduce((a, b) => a + b, 0)).toBe(arc.seatCount)
      }
    }
  })
})
