export const RESULT_MISSING_LABEL = 'Résultat non renseigné'
export const TALLY_MISSING_LABEL = 'Décompte non renseigné'
export const DATE_MISSING_LABEL = 'Date non renseignée'

export type OutcomeTone = 'adopted' | 'rejected' | 'unknown'

export type VoteOutcome = { tone: OutcomeTone; label: string }

export function voteOutcome(result: string | null | undefined): VoteOutcome {
  if (result === 'adopté') return { tone: 'adopted', label: 'Adopté' }
  if (result === 'rejeté') return { tone: 'rejected', label: 'Rejeté' }
  return { tone: 'unknown', label: result || RESULT_MISSING_LABEL }
}

export const OUTCOME_COLORS: Record<OutcomeTone, { background: string; color: string }> = {
  adopted: { background: 'var(--dp-badge-pos-bg)', color: 'var(--dp-badge-pos-text)' },
  rejected: { background: 'var(--dp-badge-neg-bg)', color: 'var(--dp-badge-neg-text)' },
  unknown: { background: 'var(--dp-track-bg)', color: 'var(--dp-text-secondary)' },
}

export type TallyCounts = {
  votes_for?: number | null
  votes_against?: number | null
  abstentions?: number | null
  total_voters?: number | null
}

export type VoteTally = {
  pour: number
  contre: number
  abstention: number
  pourPct: number
  contrePct: number
  abstPct: number
}

export function voteTally(counts: TallyCounts): VoteTally | null {
  const { votes_for: pour, votes_against: contre, abstentions: abstention } = counts
  if (pour == null || contre == null || abstention == null) return null
  const denominator = counts.total_voters || pour + contre + abstention || 1
  const share = (count: number) => Math.round((count / denominator) * 100)
  return {
    pour,
    contre,
    abstention,
    pourPct: share(pour),
    contrePct: share(contre),
    abstPct: share(abstention),
  }
}
