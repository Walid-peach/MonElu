import type { Metadata } from 'next'
import Image from 'next/image'
import Link from 'next/link'
import { JsonLd } from '@/components/JsonLd'
import { A_PROPOS_FAQ } from '@/lib/faq'
import { api } from '@/lib/api'
import { EMBEDDING_MODEL, LLM_MODEL, LLM_PROVIDER } from '@/lib/aiModels'
import { buildFaqJsonLd } from '@/lib/seo'
import { canonicalUrl } from '@/lib/site'

export const metadata: Metadata = {
  title: 'À propos - MonÉlu',
  description:
    "Comment MonÉlu collecte, transforme et publie les données de vote de l'Assemblée Nationale française.",
  alternates: { canonical: canonicalUrl('/a-propos') },
}

// One day, like every ISR interval (GH #352); the figures come from /health,
// whose tag the post-ingestion webhook purges.
export const revalidate = 86400

function count(value: unknown): string | null {
  return typeof value === 'number' ? value.toLocaleString('fr-FR') : null
}

/** Every figure comes from the API; a figure written here goes stale (#635). */
function heroStats(health: Record<string, unknown> | null) {
  return [
    { label: 'Sièges de députés', value: '577' },
    { label: 'Scrutins publics enregistrés', value: count(health?.votes) },
    { label: 'Positions de vote enregistrées', value: count(health?.positions) },
    { label: 'Mise à jour', value: 'Chaque jour ouvré' },
  ].filter((s): s is { label: string; value: string } => s.value !== null)
}

const valeurs = [
  {
    title: 'Chaque vote renvoie à sa source',
    desc: "Chaque scrutin renvoie vers sa page officielle sur le site de l'Assemblée nationale, et chaque fiche indique la date de la dernière mise à jour.",
    icon: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
  },
  {
    title: 'Sources officielles uniquement',
    desc: "Aucune donnée issue de scraping non autorisé. Flux XML de l'Assemblée nationale, portail open data officiel.",
    icon: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
  },
  {
    title: 'Mise à jour chaque jour ouvré',
    desc: "Les données de l'Assemblée sont relues chaque jour ouvré à 6 h UTC, et le site se met à jour dans la foulée.",
    icon: '<polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>',
  },
  {
    title: 'Open data & open source',
    desc: 'Code source public sur GitHub. Données redistribuées sous licence Etalab 2.0. Réutilisation libre, attribution requise.',
    icon: '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M6 9v6"/><path d="M9 6h6"/><path d="m15 15 2.1 2.1"/>',
  },
  {
    title: 'Les résumés sont signalés',
    desc: "Les votes viennent de l'Assemblée. Les résumés sont générés par IA à partir du texte officiel et signalés comme tels ; seul le scrutin officiel fait foi.",
    icon: '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
  },
  {
    title: 'Trois façons de lire les données',
    desc: "Le site, une API REST documentée et des exports CSV. Le niveau d'accessibilité du site est détaillé dans sa déclaration d'accessibilité.",
    icon: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  },
]

const pipeline = [
  {
    step: '01 · Ingest',
    title: 'Collecte',
    desc: "Scripts Python téléchargent les exports ZIP de l'AN et insèrent les données via des upserts idempotents.",
    tags: ['Python', 'GitHub Actions', 'XML'],
  },
  {
    step: '02 · Store',
    title: 'Stockage',
    desc: 'PostgreSQL géré via Supabase avec pgvector pour la recherche sémantique. Idempotent, sans suppression.',
    tags: ['Supabase', 'PostgreSQL', 'pgvector'],
  },
  {
    step: '03 · Transform',
    title: 'Transformation',
    desc: 'Les tables brutes alimentent un projet dbt (staging → intermédiaire → marts), testé automatiquement à chaque PR.',
    tags: ['dbt', 'SQL', 'Marts'],
  },
  {
    step: '04 · Serve',
    title: 'Exposition',
    desc: 'API REST FastAPI avec requêtes SQL directes, rate-limiting et CORS. Déployée sur Railway.',
    tags: ['FastAPI', 'Railway', 'OpenAPI'],
  },
  {
    step: '05 · UI',
    title: 'Interface',
    desc: `Application Next.js. Les questions en langage naturel passent par une recherche sémantique et le modèle ${LLM_MODEL} (${LLM_PROVIDER}).`,
    tags: ['Next.js', 'RAG', 'Groq'],
  },
]

const techCards = [
  { cat: 'Ingestion', name: 'Python scripts', desc: "Fetch + upsert quotidien des ZIPs officiels de l'AN avec retry exponentiel." },
  { cat: 'Transformation', name: 'dbt Core', desc: 'Modèles SQL documentés, tests de qualité, lignage de données complet.' },
  { cat: 'Recherche IA', name: `${LLM_PROVIDER} ${LLM_MODEL}`, desc: 'Répond aux questions à partir des votes retrouvés, et cite ses sources.' },
  { cat: 'Embeddings', name: `OpenAI ${EMBEDDING_MODEL}`, desc: 'Vecteurs de 1 536 dimensions, recalculés chaque jour ouvré.' },
  { cat: 'API', name: 'FastAPI', desc: 'API asynchrone, OpenAPI 3.1, psycopg2 direct, rate-limiting slowapi.' },
  { cat: 'Hébergement', name: 'Railway + Supabase', desc: 'Déploiement automatique sur push master. Postgres 15 géré avec pgvector.' },
  { cat: 'CI/CD', name: 'GitHub Actions', desc: 'Ruff, pytest, dbt compile + test sur chaque PR. Ingestion cron quotidienne.' },
  { cat: 'Frontend', name: 'Next.js App Router', desc: 'SSR + streaming, Tailwind, Newsreader/DM Serif, déployé sur Vercel.' },
]

// Only what an ingestion script actually reads (scripts/ingest_*.py).
const sources = [
  {
    name: 'Assemblée nationale - scrutins et députés',
    desc: 'Scrutins publics, positions de chaque député, mandats et groupes',
    status: 'Chaque jour ouvré',
    icon: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>',
  },
  {
    name: 'Assemblée nationale - dossiers législatifs',
    desc: 'Parcours des textes, amendements et articles votés',
    status: 'Chaque jour ouvré',
    icon: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
  },
  {
    name: 'Assemblée nationale - ordre du jour',
    desc: 'Points inscrits aux séances publiques à venir',
    status: 'Chaque jour ouvré',
    icon: '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
  },
]

const freshness = [
  { label: 'Votes en séance', cadence: 'Quotidien' },
  { label: 'Fiches députés', cadence: 'Quotidien' },
  { label: 'Index de recherche', cadence: 'Quotidien' },
  { label: 'Dossiers législatifs', cadence: 'Quotidien' },
  { label: 'Ordre du jour', cadence: 'Quotidien' },
]

const apiFeatures = [
  'Accès complet à 577 fiches de députés avec historique de votes',
  'Les scrutins publics depuis le 1ᵉʳ juillet 2025, filtrables par thème et par résultat',
  'Ventilation des votes par groupe parlementaire',
  'Recherche sémantique en langage naturel sur le corpus législatif',
  'Rate-limiting transparent · 1 200 req/min en lecture · documentation OpenAPI',
]

export default async function AProposPage() {
  const health = await api.health().catch(() => null)
  const stats = heroStats(health)
  return (
    <div style={{ background: 'var(--dp-page-bg)', minHeight: '100vh' }}>
      <JsonLd data={buildFaqJsonLd(A_PROPOS_FAQ)} />

      {/* ====== HERO ====== */}
      <div className="px-5 pb-12 pt-10 md:px-14 md:pb-16 md:pt-[72px]" style={{ background: 'linear-gradient(180deg,var(--dp-card-bg) 0%,var(--dp-page-bg) 100%)', borderBottom: '1px solid var(--dp-border-subtle)' }}>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-[1fr_400px] md:gap-[80px]" style={{ maxWidth: '1180px', margin: '0 auto', alignItems: 'center' }}>
          <div>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-5">Notre mission</div>
            <h1 className="font-newsreader text-[40px] md:text-headline" style={{ fontWeight: 600, lineHeight: 1.06, letterSpacing: '-0.02em', color: 'var(--dp-text)', margin: '0 0 22px', maxWidth: '600px' }}>
              La démocratie mérite<br />des données <em>en clair</em>.
            </h1>
            <p style={{ fontSize: '18px', lineHeight: 1.65, color: 'var(--dp-text-secondary)', maxWidth: '500px', margin: '0 0 32px' }}>
              MonÉlu publie les votes de l&apos;Assemblée nationale en clair, gratuitement et sans compte : qui a voté quoi, sur quel texte, avec quel résultat.
            </p>
            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
              <Link href="/deputes" style={{ background: 'var(--dp-active-bg)', color: '#fff', padding: '13px 26px', borderRadius: '8px', fontWeight: 600, fontSize: '15px', textDecoration: 'none' }}>
                Explorer les données
              </Link>
              <a
                href="https://monelu-production.up.railway.app/docs"
                target="_blank"
                rel="noopener noreferrer"
                style={{ border: '1.5px solid var(--dp-border)', color: 'var(--dp-text-secondary)', padding: '13px 26px', borderRadius: '8px', fontWeight: 600, fontSize: '15px', background: 'var(--dp-card-bg)', textDecoration: 'none' }}
              >
                Documentation API
              </a>
            </div>
          </div>

          {/* Stats card */}
          <div style={{ background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', borderRadius: '14px', padding: '32px', boxShadow: '0 4px 16px var(--dp-avatar-shadow)' }}>
            <div style={{ fontWeight: 700, fontSize: '11px', letterSpacing: '0.14em', textTransform: 'uppercase', color: 'var(--dp-text-muted)', marginBottom: '24px' }}>
              Plateforme en chiffres
            </div>
            {stats.map((s) => (
              <div key={s.label} style={{ padding: '16px 0', borderBottom: '1px solid var(--dp-track-bg)', display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: '16px' }}>
                <span style={{ fontSize: '14px', color: 'var(--dp-text-secondary)', lineHeight: 1.35 }}>{s.label}</span>
                <span className="font-newsreader text-[28px]" style={{ fontWeight: 600, color: 'var(--dp-text)', letterSpacing: '-0.02em', whiteSpace: 'nowrap' }}>{s.value}</span>
              </div>
            ))}
            <div className="font-mono" style={{ paddingTop: '16px', fontSize: '11.5px', color: 'var(--dp-text-muted)' }}>
              Données ouvertes de l&apos;Assemblée nationale
            </div>
          </div>
        </div>
      </div>

      {/* ====== MANIFESTE ====== */}
      <div className="px-5 py-12 md:px-14 md:py-20" style={{ borderBottom: '1px solid var(--dp-border-subtle)', background: 'var(--dp-page-bg)' }}>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-[280px_1fr] md:gap-[80px]" style={{ maxWidth: '1180px', margin: '0 auto', alignItems: 'start' }}>
          <div>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-4">Pourquoi MonÉlu</div>
            <div style={{ width: '40px', height: '3px', background: 'var(--dp-text)', borderRadius: '2px' }} />
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '28px' }}>
            <p className="font-newsreader text-[26px]" style={{ fontWeight: 500, lineHeight: 1.5, color: 'var(--dp-text)', margin: 0 }}>
              &laquo;&nbsp;Les votes des députés sont publics, mais répartis entre des milliers de fichiers que presque personne ne lit.&nbsp;&raquo;
            </p>
            <p style={{ fontSize: '16px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: 0 }}>
              MonÉlu est né de ce constat. Le site relit chaque jour ouvré les exports de l&apos;Assemblée nationale et les présente vote par vote, député par député, pour les citoyens, les journalistes et les chercheurs.
            </p>
            <p style={{ fontSize: '16px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: 0 }}>
              Chaque vote renvoie vers le scrutin officiel. Les résumés en langage clair sont écrits par IA à partir du texte voté et signalés comme tels ; la méthode de chaque indicateur est décrite sur la page Méthodologie.
            </p>
          </div>
        </div>
      </div>

      {/* ====== VALEURS ====== */}
      <div className="px-5 py-12 md:px-14 md:py-20" style={{ borderBottom: '1px solid var(--dp-border-subtle)', background: 'var(--dp-card-bg)' }}>
        <div style={{ maxWidth: '1180px', margin: '0 auto' }}>
          <div style={{ marginBottom: '48px' }}>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-3">Nos engagements</div>
            <h2 className="font-newsreader text-section" style={{ fontWeight: 600, color: 'var(--dp-text)', margin: 0, letterSpacing: '-0.015em' }}>Ce qui nous guide</h2>
          </div>
          <div className="grid grid-cols-1 gap-[24px] md:grid-cols-3">
            {valeurs.map((v) => (
              <div key={v.title} style={{ background: 'var(--dp-page-bg)', border: '1px solid var(--dp-border-subtle)', borderRadius: '12px', padding: '28px 24px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--dp-text)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" dangerouslySetInnerHTML={{ __html: v.icon }} />
                </div>
                <div style={{ fontWeight: 700, fontSize: '15.5px', color: 'var(--dp-text)' }}>{v.title}</div>
                <div style={{ fontSize: '14px', lineHeight: 1.6, color: 'var(--dp-text-secondary)' }}>{v.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ====== STACK TECHNIQUE ====== */}
      {/* dp-dark: the navy sections stay navy in both themes, so their text tokens stay dark (#559). */}
      <div className="dp-dark px-5 py-12 md:px-14 md:py-20" style={{ borderBottom: '1px solid #ECE7DC', background: '#111C35' }}>
        <div style={{ maxWidth: '1180px', margin: '0 auto' }}>
          <div className="flex-wrap gap-4 md:flex-nowrap" style={{ marginBottom: '52px', display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
            <div>
              <div style={{ fontWeight: 700, fontSize: '12px', letterSpacing: '0.18em', textTransform: 'uppercase', color: '#E0786E', marginBottom: '14px' }}>Architecture</div>
              <h2 className="font-newsreader text-section" style={{ fontWeight: 600, color: '#fff', margin: 0, letterSpacing: '-0.015em' }}>
                Une infrastructure de production,<br />pas un prototype.
              </h2>
            </div>
            <div className="md:text-right" style={{ fontSize: '13.5px', color: 'var(--dp-text-secondary)', maxWidth: '320px', lineHeight: 1.6 }}>
              Code source public · aucun compte requis pour consulter
            </div>
          </div>

          {/* Pipeline flow */}
          <div className="flex-col md:flex-row" style={{ display: 'flex', alignItems: 'stretch', marginBottom: '48px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '14px', overflow: 'hidden' }}>
            {pipeline.map((pl, i) => (
              <div
                key={pl.step}
                className={i < pipeline.length - 1 ? 'border-b border-white/[0.07] md:border-b-0 md:border-r' : undefined}
                style={{ flex: 1, padding: '28px 22px' }}
              >
                <div className="font-mono" style={{ fontWeight: 700, fontSize: '10px', letterSpacing: '0.2em', textTransform: 'uppercase', color: '#E0786E', marginBottom: '14px' }}>{pl.step}</div>
                <div style={{ fontWeight: 700, fontSize: '16px', color: '#fff', marginBottom: '8px' }}>{pl.title}</div>
                <div style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--dp-text-secondary)' }}>{pl.desc}</div>
                <div style={{ marginTop: '16px', display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                  {pl.tags.map((tag) => (
                    <span key={tag} className="font-mono" style={{ fontSize: '11px', padding: '3px 9px', borderRadius: '4px', background: 'rgba(255,255,255,0.07)', color: 'var(--dp-text-muted)', border: '1px solid rgba(255,255,255,0.08)' }}>{tag}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Tech grid */}
          <div className="grid grid-cols-2 gap-[16px] md:grid-cols-4">
            {techCards.map((tc) => (
              <div key={tc.name} style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '10px', padding: '20px 18px' }}>
                <div className="font-mono" style={{ fontSize: '11px', letterSpacing: '0.12em', textTransform: 'uppercase', color: '#E0786E', marginBottom: '10px' }}>{tc.cat}</div>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#fff', marginBottom: '6px' }}>{tc.name}</div>
                <div style={{ fontSize: '13px', color: 'var(--dp-text-secondary)', lineHeight: 1.5 }}>{tc.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ====== SOURCES & TRANSPARENCE ====== */}
      <div className="px-5 py-12 md:px-14 md:py-20" style={{ borderBottom: '1px solid var(--dp-border-subtle)', background: 'var(--dp-page-bg)' }}>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-[1fr_420px] md:gap-[72px]" style={{ maxWidth: '1180px', margin: '0 auto', alignItems: 'start' }}>
          <div>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-3">Transparence des données</div>
            <h2 className="font-newsreader text-section" style={{ fontWeight: 600, color: 'var(--dp-text)', margin: '0 0 22px', letterSpacing: '-0.015em' }}>D&apos;où viennent les données&nbsp;?</h2>
            <p style={{ fontSize: '16px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: '0 0 36px' }}>
              Les votes, les députés et les textes affichés sur MonÉlu viennent des données ouvertes de l&apos;Assemblée nationale. MonÉlu les met en forme, calcule les indicateurs décrits dans la méthodologie et ajoute des résumés signalés.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {sources.map((src) => (
                <div key={src.name} style={{ background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', borderRadius: '10px', padding: '20px 22px', display: 'flex', alignItems: 'center', gap: '18px', boxShadow: '0 1px 3px var(--dp-shadow-sm)' }}>
                  <div style={{ width: '44px', height: '44px', flexShrink: 0, borderRadius: '10px', background: 'var(--dp-page-bg)', border: '1px solid var(--dp-border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--dp-text)" strokeWidth="1.8" strokeLinecap="round" dangerouslySetInnerHTML={{ __html: src.icon }} />
                  </div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 600, fontSize: '15px', color: 'var(--dp-text)' }}>{src.name}</div>
                    <div style={{ fontSize: '13px', color: 'var(--dp-text-muted)', marginTop: '3px' }}>{src.desc}</div>
                  </div>
                  <div className="font-mono" style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'var(--dp-badge-pos-text)', background: 'var(--dp-badge-pos-bg)', padding: '5px 11px', borderRadius: '999px', whiteSpace: 'nowrap' }}>
                    <span style={{ width: '6px', height: '6px', borderRadius: '999px', background: 'var(--dp-green)', flexShrink: 0, display: 'inline-block' }} />
                    {src.status}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Freshness + license card */}
          <div style={{ position: 'sticky', top: '100px' }}>
            <div style={{ background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', borderRadius: '14px', padding: '28px', boxShadow: '0 4px 12px var(--dp-shadow-sm)', marginBottom: '16px' }}>
              <div style={{ fontWeight: 700, fontSize: '11px', letterSpacing: '0.14em', textTransform: 'uppercase', color: 'var(--dp-text-muted)', marginBottom: '20px' }}>Fraîcheur des données</div>
              {freshness.map((fr) => (
                <div key={fr.label} style={{ padding: '14px 0', borderBottom: '1px solid var(--dp-track-bg)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
                  <span style={{ fontSize: '13.5px', color: 'var(--dp-text-secondary)' }}>{fr.label}</span>
                  <span className="font-mono" style={{ fontSize: '12px', color: 'var(--dp-text-secondary)' }}>{fr.cadence}</span>
                </div>
              ))}
              <div style={{ paddingTop: '18px', fontSize: '12.5px', lineHeight: 1.6, color: 'var(--dp-text-muted)' }}>
                Pipeline actif tous les jours ouvrés :<br />
                <span style={{ color: 'var(--dp-text)', fontWeight: 600 }}>06h00 UTC · GitHub Actions cron</span>
              </div>
            </div>
            <div style={{ background: 'var(--dp-badge-pos-bg)', border: '1px solid var(--dp-border-subtle)', borderRadius: '10px', padding: '16px 18px', fontSize: '13.5px', lineHeight: 1.6, color: 'var(--dp-badge-pos-text)' }}>
              <span style={{ fontWeight: 700 }}>Licence ouverte Etalab 2.0</span><br />
              Toutes les données redistribuées sont sous licence ouverte. Réutilisation libre, attribution requise.
            </div>
          </div>
        </div>
      </div>

      {/* ====== API ====== */}
      <div className="px-5 py-12 md:px-14 md:py-20" style={{ borderBottom: '1px solid var(--dp-border-subtle)', background: 'var(--dp-card-bg)' }}>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-[1fr_540px] md:gap-[80px]" style={{ maxWidth: '1180px', margin: '0 auto', alignItems: 'center' }}>
          <div>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-3">Pour les développeurs</div>
            <h2 className="font-newsreader text-section" style={{ fontWeight: 600, color: 'var(--dp-text)', margin: '0 0 20px', letterSpacing: '-0.015em' }}>
              Une API REST pensée pour être utilisée.
            </h2>
            <p style={{ fontSize: '16px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: '0 0 32px' }}>
              Les mêmes données que le site, par programme : députés, scrutins et positions, avec une documentation OpenAPI.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '36px' }}>
              {apiFeatures.map((af) => (
                <div key={af} style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--dp-green)" strokeWidth="2.2" strokeLinecap="round" style={{ flexShrink: 0, marginTop: '2px' }}>
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  <span style={{ fontSize: '15px', color: 'var(--dp-text-secondary)' }}>{af}</span>
                </div>
              ))}
            </div>
            <a
              href="https://monelu-production.up.railway.app/docs"
              target="_blank"
              rel="noopener noreferrer"
              style={{ background: '#C9302C', color: '#fff', padding: '13px 26px', borderRadius: '8px', fontWeight: 600, fontSize: '15px', textDecoration: 'none', display: 'inline-block' }}
            >
              Documentation complète →
            </a>
          </div>

          {/* Code block */}
          <div className="dp-dark" style={{ background: '#111C35', borderRadius: '14px', overflow: 'hidden', boxShadow: '0 8px 24px rgba(0,0,0,0.14)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '14px 20px', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
              <span style={{ width: '11px', height: '11px', borderRadius: '999px', background: '#FF5F57', display: 'inline-block' }} />
              <span style={{ width: '11px', height: '11px', borderRadius: '999px', background: '#FEBC2E', display: 'inline-block' }} />
              <span style={{ width: '11px', height: '11px', borderRadius: '999px', background: '#28C840', display: 'inline-block' }} />
              <span className="font-mono" style={{ fontSize: '12px', color: 'var(--dp-text-muted)', marginLeft: '8px' }}>Terminal</span>
            </div>
            <div className="font-mono" style={{ padding: '24px 24px 28px', fontSize: '13.5px', lineHeight: 2, color: '#E4E6EA', overflowX: 'auto' }}>
              <div><span style={{ color: 'var(--dp-text-muted)' }}># Votes d&apos;un député</span></div>
              <div style={{ marginTop: '8px' }}>
                <span style={{ color: '#E0786E' }}>GET</span>
                <span style={{ color: '#fff' }}> /deputies/PA722990/votes</span>
              </div>
              <div style={{ marginTop: '16px', color: 'var(--dp-text-muted)' }}>{'{'}</div>
              <div style={{ paddingLeft: '20px' }}>
                <span style={{ color: '#E0786E' }}>&quot;total&quot;</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>: </span>
                <span style={{ color: '#1F8A5B' }}>1248</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>,</span>
              </div>
              <div style={{ paddingLeft: '20px' }}>
                <span style={{ color: '#E0786E' }}>&quot;pour&quot;</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>: </span>
                <span style={{ color: '#1F8A5B' }}>892</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>,</span>
              </div>
              <div style={{ paddingLeft: '20px' }}>
                <span style={{ color: '#E0786E' }}>&quot;contre&quot;</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>: </span>
                <span style={{ color: '#1F8A5B' }}>198</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>,</span>
              </div>
              <div style={{ paddingLeft: '20px' }}>
                <span style={{ color: '#E0786E' }}>&quot;derniere_sync&quot;</span>
                <span style={{ color: 'var(--dp-text-muted)' }}>: </span>
                <span style={{ color: '#E0786E' }}>&quot;2025-06-25T06:14:00Z&quot;</span>
              </div>
              <div style={{ color: 'var(--dp-text-muted)' }}>{'}'}</div>
            </div>
          </div>
        </div>
      </div>

      {/* ====== FAQ ====== */}
      {/* Visible question/answer copy, and the source of this page's FAQPage
          JSON-LD (MON-268) - schema.org requires both halves to be readable
          here, so the markup and the section below cannot disagree. */}
      <div className="px-5 py-12 md:px-14 md:py-20" style={{ borderBottom: '1px solid var(--dp-border-subtle)', background: 'var(--dp-page-bg)' }}>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-[280px_1fr] md:gap-[80px]" style={{ maxWidth: '1180px', margin: '0 auto', alignItems: 'start' }}>
          <div>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-4">Questions fréquentes</div>
            <div style={{ width: '40px', height: '3px', background: 'var(--dp-text)', borderRadius: '2px', marginBottom: '20px' }} />
            <p style={{ fontSize: '15px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: 0 }}>
              L&apos;essentiel sur la plateforme, ses sources et ses conditions de réutilisation.
            </p>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '28px' }}>
            {A_PROPOS_FAQ.map((item) => (
              <div key={item.id} id={item.id} style={{ scrollMarginTop: '96px' }}>
                <h3 className="font-newsreader" style={{ fontWeight: 600, fontSize: '20px', color: 'var(--dp-text)', margin: '0 0 10px', letterSpacing: '-0.01em' }}>
                  {item.question}
                </h3>
                <p style={{ fontSize: '15.5px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: 0 }}>
                  {item.answer}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ====== CONTACT ====== */}
      <div className="px-5 py-12 md:px-14 md:py-16" style={{ borderBottom: '1px solid var(--dp-border-subtle)', background: 'var(--dp-card-bg)' }}>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-[280px_1fr] md:gap-[80px]" style={{ maxWidth: '1180px', margin: '0 auto', alignItems: 'start' }}>
          <div>
            <div className="text-red-civic font-semibold text-xs tracking-[0.18em] uppercase mb-4">Contact</div>
            <div style={{ width: '40px', height: '3px', background: 'var(--dp-text)', borderRadius: '2px', marginBottom: '20px' }} />
            <p style={{ fontSize: '15px', lineHeight: 1.7, color: 'var(--dp-text-secondary)', margin: 0 }}>
              Une question, un bug, une proposition de partenariat ? La page contact indique quoi écrire selon le cas, et à qui.
            </p>
          </div>

          <div className="flex-col items-start gap-5 p-5 md:flex-row md:items-center md:gap-8 md:p-8" style={{ background: 'var(--dp-page-bg)', border: '1px solid var(--dp-border-subtle)', borderRadius: '14px', display: 'flex' }}>
            <Image
              src="https://github.com/Walid-peach.png"
              alt="Walid Elkhoukh"
              width={72}
              height={72}
              style={{ borderRadius: '999px', flexShrink: 0, objectFit: 'cover' }}
            />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontWeight: 700, fontSize: '19px', color: 'var(--dp-text)', marginBottom: '4px' }}>Walid Elkhoukh</div>
              <div style={{ fontSize: '14px', color: 'var(--dp-text-muted)', marginBottom: '16px' }}>Data Engineer · responsable de la plateforme</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px' }}>
                <Link
                  href="/contact"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', color: 'var(--dp-text)', padding: '10px 18px', borderRadius: '8px', fontWeight: 600, fontSize: '14px', textDecoration: 'none' }}
                >
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                    <polyline points="22,6 12,13 2,6" />
                  </svg>
                  Nous écrire
                </Link>
                <a
                  href="https://github.com/Walid-peach"
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', color: 'var(--dp-text)', padding: '10px 18px', borderRadius: '8px', fontWeight: 600, fontSize: '14px', textDecoration: 'none' }}
                >
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                    <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22" />
                  </svg>
                  GitHub
                </a>
              </div>
            </div>
            <div style={{ flexShrink: 0, background: 'var(--dp-card-bg)', border: '1px solid var(--dp-border)', borderRadius: '10px', padding: '16px 20px', minWidth: '200px' }}>
              <div className="font-mono" style={{ fontWeight: 700, fontSize: '10px', letterSpacing: '0.14em', textTransform: 'uppercase', color: 'var(--dp-text-muted)', marginBottom: '12px' }}>Temps de réponse</div>
              <div style={{ fontSize: '14px', color: 'var(--dp-text-secondary)', lineHeight: 1.6 }}>
                Bugs &amp; questions techniques<br />
                <span style={{ fontWeight: 600, color: 'var(--dp-text)' }}>sous 48 h</span>
              </div>
              <div style={{ height: '1px', background: 'var(--dp-track-bg)', margin: '12px 0' }} />
              <div style={{ fontSize: '14px', color: 'var(--dp-text-secondary)', lineHeight: 1.6 }}>
                Partenariats<br />
                <span style={{ fontWeight: 600, color: 'var(--dp-text)' }}>sous une semaine</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ====== CTA FINAL ====== */}
      <div className="dp-dark px-5 py-12 md:px-14 md:py-20" style={{ background: '#1B2B50' }}>
        <div style={{ maxWidth: '1180px', margin: '0 auto', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '48px', flexWrap: 'wrap' }}>
          <div>
            <h2 className="font-newsreader text-section-lg" style={{ fontWeight: 600, color: '#fff', margin: '0 0 14px', letterSpacing: '-0.015em' }}>
              Prêt à explorer les données&nbsp;?
            </h2>
            <p style={{ fontSize: '16px', color: 'var(--dp-text-secondary)', margin: 0, lineHeight: 1.6 }}>
              Données ouvertes · API documentée · Code source public
            </p>
          </div>
          <div style={{ display: 'flex', gap: '14px', flexWrap: 'wrap' }}>
            <Link
              href="/deputes"
              style={{ background: 'var(--dp-cta-bg)', color: '#fff', padding: '14px 30px', borderRadius: '8px', fontWeight: 700, fontSize: '16px', textDecoration: 'none', boxShadow: '0 2px 12px var(--dp-cta-shadow)' }}
            >
              Commencer →
            </Link>
            <a
              href="https://github.com/Walid-peach"
              target="_blank"
              rel="noopener noreferrer"
              style={{ border: '1.5px solid rgba(255,255,255,0.2)', color: '#fff', padding: '14px 28px', borderRadius: '8px', fontWeight: 600, fontSize: '16px', textDecoration: 'none' }}
            >
              GitHub
            </a>
          </div>
        </div>
      </div>

    </div>
  )
}
