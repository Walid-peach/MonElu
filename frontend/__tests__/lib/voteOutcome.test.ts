import { RESULT_MISSING_LABEL, voteOutcome, voteTally } from '@/lib/voteOutcome'

describe('voteOutcome', () => {
  it('names an adopted and a rejected scrutin', () => {
    expect(voteOutcome('adopté')).toEqual({ tone: 'adopted', label: 'Adopté' })
    expect(voteOutcome('rejeté')).toEqual({ tone: 'rejected', label: 'Rejeté' })
  })

  it('never reads a missing result as rejected', () => {
    expect(voteOutcome(null)).toEqual({ tone: 'unknown', label: RESULT_MISSING_LABEL })
    expect(voteOutcome(undefined)).toEqual({ tone: 'unknown', label: RESULT_MISSING_LABEL })
    expect(voteOutcome('')).toEqual({ tone: 'unknown', label: RESULT_MISSING_LABEL })
  })

  it('shows a result it does not know as the API wrote it, in the neutral tone', () => {
    expect(voteOutcome('retiré')).toEqual({ tone: 'unknown', label: 'retiré' })
  })
})

describe('voteTally', () => {
  it('keeps genuine zero counts', () => {
    expect(voteTally({ votes_for: 0, votes_against: 12, abstentions: 0, total_voters: 12 })).toEqual({
      pour: 0,
      contre: 12,
      abstention: 0,
      pourPct: 0,
      contrePct: 100,
      abstPct: 0,
    })
  })

  it('is null when any count is null or absent, rather than counting it as zero', () => {
    expect(voteTally({ votes_for: null, votes_against: 12, abstentions: 0, total_voters: 12 })).toBeNull()
    expect(voteTally({ votes_for: 3, abstentions: 0, total_voters: 12 })).toBeNull()
    expect(voteTally({})).toBeNull()
  })

  it('shares out of the recorded voters, or out of the counts when that total is missing', () => {
    expect(voteTally({ votes_for: 30, votes_against: 10, abstentions: 10, total_voters: 100 })?.pourPct).toBe(30)
    expect(voteTally({ votes_for: 30, votes_against: 10, abstentions: 10 })?.pourPct).toBe(60)
  })
})
