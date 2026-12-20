import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { api, nullIfMissing } from '@/lib/api'
import { SITE_URL } from '@/lib/seo'
import { TALLY_MISSING_LABEL, voteOutcome, voteTally, type OutcomeTone } from '@/lib/voteOutcome'

export const dynamicParams = true
export const revalidate = 86400

const NAVY = '#1B2B50'
const LINE = '#E4E6EA'
const RED = '#C9302A'

const BADGE: Record<OutcomeTone, { color: string; background: string }> = {
  adopted: { color: '#1F8A5B', background: 'rgba(31,138,91,0.1)' },
  rejected: { color: RED, background: 'rgba(201,48,42,0.1)' },
  unknown: { color: '#4B5563', background: 'rgba(75,85,99,0.1)' },
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params
  const vote = await api.votes.get(id).catch(() => null)
  if (!vote) return {}
  return { title: `${vote.vote_title} - MonÉlu`, robots: { index: false, follow: true } }
}

export default async function EmbedVotePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const vote = await api.votes.get(id).catch(nullIfMissing)
  if (!vote) notFound()

  const tally = voteTally(vote)
  const outcome = voteOutcome(vote.result)
  const voteUrl = `${SITE_URL}/votes/${id}`

  return (
    // dp-light: the widget is white wherever it is embedded, so its text tokens stay light (#559).
    <div className="dp-light" style={{ background: '#fff', fontFamily: 'sans-serif', padding: 20, maxWidth: 560 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 }}>
        <span
          style={{
            display: 'inline-flex', padding: '3px 12px', borderRadius: 999, fontSize: 12, fontWeight: 700,
            textTransform: 'uppercase', letterSpacing: '0.06em',
            ...BADGE[outcome.tone],
          }}
        >
          {outcome.label}
        </span>
        <span style={{ fontSize: 12, color: 'var(--dp-text-muted)' }}>
          {vote.voted_at && new Date(vote.voted_at).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })}
        </span>
      </div>

      <a
        href={voteUrl}
        target="_top"
        rel="noopener noreferrer"
        style={{ display: 'block', fontSize: 17, lineHeight: 1.35, color: NAVY, fontWeight: 600, textDecoration: 'none', marginBottom: 16 }}
      >
        {vote.vote_title}
      </a>

      {tally ? (
        <>
          <div style={{ display: 'flex', height: 12, borderRadius: 999, overflow: 'hidden', marginBottom: 10 }}>
            <div style={{ width: `${tally.pourPct}%`, background: '#1F8A5B' }} />
            <div style={{ width: `${tally.contrePct}%`, background: RED }} />
            <div style={{ width: `${tally.abstPct}%`, background: '#D1D5DB' }} />
          </div>
          <div style={{ display: 'flex', gap: 16, fontSize: 13, color: '#374151', marginBottom: 18 }}>
            <span>Pour <strong>{tally.pourPct}%</strong> ({tally.pour})</span>
            <span>Contre <strong>{tally.contrePct}%</strong> ({tally.contre})</span>
            <span>Abst. <strong>{tally.abstPct}%</strong> ({tally.abstention})</span>
          </div>
        </>
      ) : (
        <div style={{ fontSize: 13, color: '#374151', marginBottom: 18 }}>{TALLY_MISSING_LABEL}.</div>
      )}

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: 14, borderTop: `1px solid ${LINE}` }}>
        <span style={{ fontSize: 11.5, color: 'var(--dp-text-muted)' }}>
          Données Assemblée nationale · <strong style={{ color: NAVY }}>MonÉlu</strong>
        </span>
        <a href={voteUrl} target="_top" rel="noopener noreferrer" style={{ fontSize: 12, fontWeight: 600, color: RED, textDecoration: 'none' }}>
          Voir la fiche complète →
        </a>
      </div>
    </div>
  )
}
