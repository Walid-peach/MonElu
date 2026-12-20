import type { Metadata } from 'next'
import { Suspense } from 'react'
import { VotesClient } from '../VotesClient'
import { api } from '@/lib/api'
import { canonicalUrl } from '@/lib/site'

// The `(liste)` route group exists only to scope this page's `loading.tsx`
// (MON-275). A `loading.tsx` wraps every route *nested* under its segment, so
// while it sat at `votes/` it also wrapped `votes/[id]` - and a
// streaming Suspense boundary flushes HTTP 200 before the page body runs, so
// the `notFound()` in the detail route could never set a 404. The group keeps
// the skeleton on this page and takes the boundary off the detail route.
// Route groups do not appear in the URL: this is still /votes.

export const metadata: Metadata = {
  alternates: { canonical: canonicalUrl('/votes'), types: { 'application/rss+xml': canonicalUrl('/flux.xml') } },
}

export const revalidate = 86400

export default async function VotesPage() {
  const initial = await api.votes.list({ limit: 50 })

  // Compute hero stats from a larger sample
  const sample = await api.votes.list({ limit: 200 }).catch(() => initial)
  const adoptedCount = sample.items.filter(v => v.result === 'adopté').length
  const adoptionRate = sample.items.length > 0
    ? Math.round(adoptedCount / sample.items.length * 100)
    : 0
  const turnouts = sample.items.flatMap(v => (v.total_voters == null ? [] : [v.total_voters / 577]))
  const avgParticipation = turnouts.length > 0
    ? Math.round(turnouts.reduce((s, t) => s + t, 0) / turnouts.length * 100)
    : 0

  const heroStats = [
    { value: initial.total.toLocaleString('fr-FR'), label: 'scrutins XVIIᵉ législature' },
    { value: `${adoptionRate} %`, label: "taux d'adoption" },
    { value: `${avgParticipation} %`, label: 'participation moyenne' },
    { value: '17ᵉ', label: 'législature · depuis 2024' },
  ]

  return (
    <Suspense fallback={<div className="text-[color:var(--dp-text-muted)] text-sm p-8">Chargement...</div>}>
      <VotesClient initial={initial} heroStats={heroStats} />
    </Suspense>
  )
}
