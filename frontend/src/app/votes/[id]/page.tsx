import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { Suspense } from 'react'
import { api, nullIfMissing } from '@/lib/api'
import { getInitials, groupVotesByParty, partyHex, partyShort } from '@/lib/utils'
import { VoteDetailClient } from './VoteDetailClient'
import { JsonLd } from '@/components/JsonLd'
import { SITE_URL, buildVoteJsonLd, buildBreadcrumbJsonLd } from '@/lib/seo'
import { canonicalUrl } from '@/lib/site'
import { oembedDiscoveryUrl } from '@/lib/oembed'

export const dynamicParams = true
export const revalidate = 86400

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params
  // The canonical is derived from the URL alone, so it survives a failed
  // metadata fetch - the build's prerender burst can trip the API's rate
  // limit, and a page that renders anyway must still state its own identity.
  // `types` carries two independent discovery links, both derived from the
  // URL alone so they survive a failed metadata fetch: the oEmbed link
  // (MON-266) Notion/Slack/Substack/Ghost/WordPress read before calling the
  // embed endpoint, and the Markdown twin (MON-271) at `/votes/{id}.md`.
  const alternates = {
    canonical: canonicalUrl(`/votes/${id}`),
    types: {
      'application/json+oembed': oembedDiscoveryUrl(`/votes/${id}`),
      'text/markdown': canonicalUrl(`/votes/${id}.md`),
    },
  }
  const vote = await api.votes.get(id).catch(() => null)
  if (!vote) return { alternates }
  const result = vote.result === 'adopté' ? 'Adopté' : 'Rejeté'
  const shortTitle = vote.vote_title.length > 80 ? vote.vote_title.slice(0, 80) + '…' : vote.vote_title
  const description = `${result} · ${vote.votes_for} pour · ${vote.votes_against} contre · ${vote.abstentions} abstentions.`
  return {
    title: `${result} - ${shortTitle} - MonÉlu`,
    description,
    alternates,
    openGraph: { title: `${result} - ${shortTitle} - MonÉlu`, description, url: `${SITE_URL}/votes/${id}` },
    twitter: { card: 'summary_large_image', title: `${result} - ${shortTitle} - MonÉlu`, description },
  }
}

// No `generateStaticParams` (MON-275). It used to prerender the 100 most
// recent votes, which meant ~200 API calls from one IP inside a build - enough
// to exhaust the API's DB connections, and the failures came back as 500s on
// votes that serve 200 on every manual request. Two CI builds in a row died on
// a different vote each time, so retries alone do not survive the burst.
//
// It was worse before this branch: the page swallowed that 500 into
// `notFound()`, so a transient failure baked a prerendered "Page introuvable"
// into the build for a real vote - and `revalidate = 86400` served it for a
// day. With `dynamicParams = true` the route renders on demand and ISR-caches
// the result, so dropping the prerender costs the first visitor one render and
// removes the burst, the flaky build and the false 404 together.

export default async function VoteDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const vote = await api.votes.get(id).catch(nullIfMissing)
  if (!vote) notFound()

  const votesFor = vote.votes_for ?? 0
  const votesAgainst = vote.votes_against ?? 0
  const abstentions = vote.abstentions ?? 0
  const pourPct   = Math.round(votesFor     / (vote.total_voters || 1) * 100)
  const contrePct = Math.round(votesAgainst / (vote.total_voters || 1) * 100)
  const abstPct   = Math.round(abstentions  / (vote.total_voters || 1) * 100)

  // Each group's turnout, keyed the way groupVotesByParty keys its rows (#627).
  const membersByParty: Record<string, number> = {}
  for (const g of vote.participation?.groups ?? []) {
    const name = g.party_short || 'Non inscrit'
    membersByParty[name] = (membersByParty[name] ?? 0) + g.members
  }

  // Build group rows. Pour/contre/abstention shares divide by the expressed
  // positions only: nonVotant is presence, not an opinion (ADR-019).
  const partyMap = groupVotesByParty(vote.positions ?? [])
  const groups = Object.entries(partyMap)
    .map(([name, counts]) => {
      const expressed = counts.pour + counts.contre + counts.abstention
      const forPct  = Math.round(counts.pour       / (expressed || 1) * 100)
      const agtPct  = Math.round(counts.contre     / (expressed || 1) * 100)
      const abstPct = Math.round(counts.abstention / (expressed || 1) * 100)
      const position: 'Pour' | 'Contre' | 'Partagé' =
        counts.pour > counts.contre ? 'Pour' : counts.contre > counts.pour ? 'Contre' : 'Partagé'
      const participants = expressed + counts.nonVotant
      const members = membersByParty[name] ?? null
      const participationPct = members ? Math.round(Math.min(1, participants / members) * 100) : null
      return {
        name, color: partyHex(name), pour: counts.pour, contre: counts.contre, abst: counts.abstention, nonVotant: counts.nonVotant,
        position, forPct, agtPct, abstPct, participants, members, participationPct,
      }
    })
    .sort((a, b) => (b.pour + b.contre + b.abst + b.nonVotant) - (a.pour + a.contre + a.abst + a.nonVotant))

  // Compute dissidents (deputies who voted against their party majority)
  const dissidents: {
    deputy_id: string; full_name: string; initials: string; party: string
    avatarColor: string; vote: string; note: string
  }[] = []

  if (vote.positions && vote.positions.length > 0) {
    const majorityByParty: Record<string, string> = {}
    for (const [party, counts] of Object.entries(partyMap)) {
      const entries = Object.entries(counts).filter(([k]) => k !== 'nonVotant')
      const majority = entries.reduce((a, b) => (b[1] > a[1] ? b : a))[0]
      majorityByParty[party] = majority
    }
    for (const pos of vote.positions) {
      if (pos.position === 'nonVotant') continue
      const party = pos.party_short || 'Non inscrit'
      const majority = majorityByParty[party]
      if (majority && pos.position !== majority && dissidents.length < 4) {
        dissidents.push({
          deputy_id: pos.deputy_id,
          full_name: pos.full_name,
          initials: getInitials(pos.full_name),
          party,
          avatarColor: partyHex(party),
          vote: pos.position,
          note: 'Dissident · contre son groupe',
        })
      }
    }
  }

  // Related votes (same theme)
  let related: { vote_id: string; vote_title: string; voted_at: string | null; result: string | null }[] = []
  if (vote.theme) {
    try {
      const rel = await api.votes.list({ theme: vote.theme, limit: 4 })
      related = rel.items
        .filter(v => v.vote_id !== vote.vote_id)
        .slice(0, 3)
        .map(v => ({ vote_id: v.vote_id, vote_title: v.vote_title, voted_at: v.voted_at ?? null, result: v.result ?? null }))
    } catch { /* skip */ }
  }

  const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? 'https://monelu-production.up.railway.app'

  // One seat per recorded position (pour/contre/abstention/nonVotant) for the
  // hemicycle chart (MON-104). Absent deputies have no vote_positions row and
  // are deliberately not seated - the /deputies roster has no active-mandate
  // filter, so padding with roster entries would seat ex-deputies.
  const hemicycleDeputies = (vote.positions ?? []).map(p => ({
    deputy_id: p.deputy_id,
    full_name: p.full_name,
    party: p.party_short || null,
    position: p.position,
  }))

  // Full deputy roster (paginated — /deputies caps limit at 200) so "how did my
  // deputy vote?" can surface an explicit "absent / non enregistré" state for
  // deputies with no recorded position on this vote, not just an empty result.
  // These 3 URLs are identical across every vote page, so Next's fetch data
  // cache dedupes them to 3 real network calls per revalidate window rather
  // than 3 × (number of statically generated vote pages) — relevant if this
  // ever hits the API's 30 req/min limiter; failures degrade to an empty
  // roster (via .catch) rather than failing the build.
  const rosterPages = await Promise.all(
    [0, 200, 400].map(offset => api.deputies.list({ limit: 200, offset }).catch(() => ({ items: [] })))
  )
  const positionByDeputy = new Map(vote.positions?.map(p => [p.deputy_id, p]) ?? [])
  const deputyLookup = rosterPages.flatMap(page => page.items).map(d => {
    const pos = positionByDeputy.get(d.deputy_id)
    return {
      deputy_id: d.deputy_id,
      full_name: d.full_name,
      // Always a short code, whether it comes from the recorded position or is
      // derived from the deputy's full party name — keeps the lookup card and
      // suggestion list visually consistent regardless of whether the deputy
      // voted on this scrutin.
      party: pos?.party_short || partyShort(d.party),
      department: d.department ?? null,
      position: pos?.position ?? null,
    }
  })

  return (
    <>
      <JsonLd data={buildVoteJsonLd(vote)} />
      <JsonLd data={buildBreadcrumbJsonLd([
        { name: 'Accueil', url: SITE_URL },
        { name: 'Votes', url: `${SITE_URL}/votes` },
        { name: vote.vote_title, url: `${SITE_URL}/votes/${vote.vote_id}` },
      ])} />
      <Suspense fallback={<div style={{ padding: '48px 32px', color: 'var(--dp-text-muted)', fontSize: 14 }}>Chargement…</div>}>
        <VoteDetailClient
          voteId={vote.vote_id}
          voteTitle={vote.vote_title}
          result={vote.result ?? null}
          votedAt={vote.voted_at ?? null}
          summary={vote.summary_plain ?? null}
          summaryBasis={vote.summary_basis ?? null}
          dossierId={vote.dossier_id ?? null}
          dossier={vote.dossier ?? null}
          theme={vote.theme ?? null}
          votesFor={votesFor}
          votesAgainst={votesAgainst}
          abstentions={abstentions}
          majorityRequired={vote.majority_required ?? null}
          participation={vote.participation ?? null}
          voteType={vote.vote_type ?? null}
          pourPct={pourPct}
          contrePct={contrePct}
          abstPct={abstPct}
          groups={groups}
          dissidents={dissidents}
          related={related}
          apiUrl={apiUrl}
          deputyLookup={deputyLookup}
          hemicycleDeputies={hemicycleDeputies}
        />
      </Suspense>
    </>
  )
}
