import { ImageResponse } from 'next/og'
import { api } from '@/lib/api'
import { TALLY_MISSING_LABEL, voteOutcome, voteTally, type OutcomeTone } from '@/lib/voteOutcome'

export const runtime = 'edge'
export const alt = 'Résultat du scrutin - MonÉlu'
export const size = { width: 1200, height: 630 }
export const contentType = 'image/png'

export const revalidate = 86400

const BADGE: Record<OutcomeTone, { background: string; color: string }> = {
  adopted: { background: 'rgba(31,138,91,0.18)', color: '#3FCB8D' },
  rejected: { background: 'rgba(201,48,42,0.18)', color: '#F0837C' },
  unknown: { background: 'rgba(255,255,255,0.12)', color: 'rgba(255,255,255,0.85)' },
}

export default async function OGImage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const vote = await api.votes.get(id).catch(() => null)

  const outcome = voteOutcome(vote?.result)
  const tally = vote ? voteTally(vote) : null
  const title = vote ? (vote.vote_title.length > 90 ? vote.vote_title.slice(0, 90) + '…' : vote.vote_title) : 'Scrutin introuvable'

  return new ImageResponse(
    (
      <div
        style={{
          background: '#0D1F3C',
          width: '100%',
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          padding: '80px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 28 }}>
          <div
            style={{
              display: 'flex',
              padding: '8px 20px',
              borderRadius: 999,
              ...BADGE[outcome.tone],
              fontSize: 22,
              fontWeight: 700,
              fontFamily: 'sans-serif',
              textTransform: 'uppercase',
              letterSpacing: '0.08em',
            }}
          >
            {vote ? outcome.label : 'Scrutin'}
          </div>
          {vote?.voted_at && (
            <span style={{ color: 'rgba(255,255,255,0.45)', fontSize: 18, fontFamily: 'sans-serif' }}>
              {new Date(vote.voted_at).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })}
            </span>
          )}
        </div>

        <div
          style={{
            display: 'flex',
            color: '#ffffff',
            fontSize: 46,
            lineHeight: 1.25,
            fontFamily: 'serif',
            maxWidth: 1020,
            marginBottom: 44,
          }}
        >
          {title}
        </div>

        {vote && !tally && (
          <span style={{ color: 'rgba(255,255,255,0.85)', fontSize: 22, fontFamily: 'sans-serif' }}>{TALLY_MISSING_LABEL}</span>
        )}

        {tally && (
          <div style={{ display: 'flex', flexDirection: 'column', width: '100%', maxWidth: 1020 }}>
            <div style={{ display: 'flex', height: 22, borderRadius: 999, overflow: 'hidden', width: '100%' }}>
              <div style={{ width: `${tally.pourPct}%`, background: '#1F8A5B', height: '100%' }} />
              <div style={{ width: `${tally.contrePct}%`, background: '#C9302C', height: '100%' }} />
              <div style={{ width: `${tally.abstPct}%`, background: 'rgba(255,255,255,0.3)', height: '100%' }} />
            </div>
            <div style={{ display: 'flex', gap: 40, marginTop: 20 }}>
              <span style={{ color: 'rgba(255,255,255,0.85)', fontSize: 22, fontFamily: 'sans-serif' }}>
                Pour <span style={{ color: '#3FCB8D', fontWeight: 700 }}>{tally.pourPct}%</span>
              </span>
              <span style={{ color: 'rgba(255,255,255,0.85)', fontSize: 22, fontFamily: 'sans-serif' }}>
                Contre <span style={{ color: '#F0837C', fontWeight: 700 }}>{tally.contrePct}%</span>
              </span>
              <span style={{ color: 'rgba(255,255,255,0.85)', fontSize: 22, fontFamily: 'sans-serif' }}>
                Abstention <span style={{ color: 'rgba(255,255,255,0.9)', fontWeight: 700 }}>{tally.abstPct}%</span>
              </span>
            </div>
          </div>
        )}

        <div
          style={{
            position: 'absolute',
            bottom: 60,
            right: 80,
            width: 8,
            height: 200,
            background: '#C9302C',
            borderRadius: 4,
          }}
        />
      </div>
    ),
    { ...size }
  )
}
