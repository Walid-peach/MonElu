import { DAILY_REVALIDATE_SECONDS, WINDOWED_REVALIDATE_SECONDS } from '@/lib/cachePolicy'
import {
  AGENDA_TAG,
  DEPUTIES_TAG,
  HEALTH_REVALIDATE_SECONDS,
  HEALTH_TAG,
  MARTS_TAG,
  POSITIONS_TAG,
  VOTES_TAG,
  VOTE_SUMMARIES_TAG,
  deputyTag,
  voteTag,
} from '@/lib/cacheTags'
import type { components } from '@/lib/api-schema.generated'

/**
 * Origin of the MonÉlu REST API.
 *
 * Exported because `/donnees` prints the full `GET <base><path>` line for each
 * CSV export and `@/lib/seo` builds the matching JSON-LD url templates from the
 * same value - a second copy of the origin is a second thing to change on a
 * host move.
 */
export const API_BASE = process.env.NEXT_PUBLIC_API_URL
  || 'https://monelu-production.up.railway.app'

type Schemas = components['schemas']

export type Deputy = Schemas['DeputyDetail']
export type DeputyListItem = Schemas['DeputyListItem']
export type DeputyListResponse = Schemas['DeputyListResponse']
export type Seat = Schemas['Seat']
export type LocateResponse = Schemas['LocateResponse']
export type AbroadSeat = Schemas['AbroadSeat']
export type Scorecard = Schemas['DeputyScorecard']
export type ScorecardRow = Schemas['DeputyScorecardRow']
export type ScorecardListResponse = Schemas['DeputyScorecardListResponse']
export type Vote = Schemas['VoteSummary']
export type VoteListResponse = Schemas['VoteListResponse']
export type VoteDossierRef = Schemas['VoteDossierRef']
export type VoteParticipation = Schemas['VoteParticipation']
export type VoteDetail = Schemas['VoteDetail']
export type DeputyStats = Schemas['DeputyStats']
export type Alignment = Schemas['DeputyAlignment']
export type DissidentVoteItem = Schemas['DissidentVoteItem']
export type DissidentVotesResponse = Schemas['DeputyDissidentVotesResponse']
export type DivergingVoteItem = Schemas['DivergingVoteItem']
export type DivergingVotesResponse = Schemas['DeputyDivergingVotesResponse']
export type DeputyVoteItem = Schemas['DeputyVoteItem']
export type DeputyVotesResponse = Schemas['DeputyVotesResponse']
export type DepartmentDeputy = Schemas['DepartmentDeputy']
export type DepartmentSplitVote = Schemas['DepartmentSplitVote']
export type DepartmentDetail = Schemas['DepartmentDetail']
export type GroupMember = Schemas['GroupMember']
export type GroupVoteBreakdown = Schemas['GroupVoteBreakdown']
export type GroupDetail = Schemas['GroupDetail']
export type ThemeVoteItem = Schemas['ThemeVoteItem']
export type ThemePartyPosition = Schemas['ThemePartyPosition']
export type ThemeMostDividedVote = Schemas['ThemeMostDividedVote']
export type ThemeDetail = Schemas['ThemeDetail']
export type AgendaItem = Schemas['AgendaItem']
export type AgendaDay = Schemas['AgendaDay']
export type AgendaResponse = Schemas['AgendaResponse']
export type SearchResult = Schemas['SearchResponse']
export type VerifyCitation = Schemas['CitationItem']
export type VerifyResult = Schemas['VerifyResponse']
export type ChatShareResult = Schemas['ShareResponse']
export type FeedbackResponse = Schemas['FeedbackResponse']
export type QuizQuestion = Schemas['QuizQuestion']
export type QuizQuestionsResponse = Schemas['QuizQuestionsResponse']
export type QuizWeeklyQuestion = Schemas['QuizWeeklyQuestion']
export type QuizAnswer = Schemas['QuizAnswer']
export type QuizAnswerPosition = QuizAnswer['position']
export type QuizVoteDetail = Schemas['QuizVoteDetail']
export type QuizDeputyMatch = Schemas['QuizDeputyMatch']
export type QuizGroupAlignment = Schemas['QuizGroupAlignment']
export type QuizDepartmentResult = Schemas['QuizDepartmentResult']
export type QuizThemeSummary = Schemas['QuizThemeSummary']
export type QuizMatchResponse = Schemas['QuizMatchResponse']
export type QuizShareResult = Schemas['QuizShareResponse']
export type LoiScrutin = Schemas['LoiScrutin']
export type LoiAmendementScrutin = Schemas['LoiAmendementScrutin']
export type LoiActe = Schemas['LoiActe']
export type LoiDetail = Schemas['LoiDetail']
export type LoiListItem = Schemas['LoiListItem']
export type LoiListResponse = Schemas['LoiListResponse']
export type LoiAmendementsResponse = Schemas['LoiAmendementsResponse']

/**
 * Carries the HTTP status through, so a caller can tell "this resource does
 * not exist" apart from "the API is unwell" (MON-275). Before this, every
 * detail page did `.catch(() => null)` and then `notFound()`, which turned a
 * rate-limited or 5xx-ing API into a site-wide 404 - and, with ISR, a 404
 * cached for up to `revalidate` seconds.
 */
export class ApiError extends Error {
  constructor(readonly status: number, path: string) {
    super(`API error: ${status} (${path})`)
    this.name = 'ApiError'
  }
}


/**
 * `.catch(nullIfMissing)` on a detail page's primary fetch: the resource is
 * genuinely absent, so the page should call `notFound()`. Anything else -
 * 429 after the retries below, 5xx, a network failure - is rethrown and
 * surfaces as a server error rather than masquerading as a missing page.
 *
 * 422 counts as missing: FastAPI rejects a path param that cannot name a real
 * row (a non-UUID share id) before the handler runs, so `/quiz/s/garbage` is a
 * missing page, not a bad request the visitor can act on.
 */
export function nullIfMissing(error: unknown): null {
  if (error instanceof ApiError && (error.status === 404 || error.status === 422)) return null
  throw error
}

// `revalidate` is required, with no default: each call states its own
// fallback, justified against `@/lib/cachePolicy` (GH #352).
type FetchOpts = { revalidate: number; tags?: string[] }

/**
 * Retry ladders, split by phase (MON-275).
 *
 * During `next build` nobody is waiting and a failed prerender is fatal, so
 * the ladders are patient: long waits let the API's 30 req/min window reset
 * and let its connection pool drain, and build time is the only cost.
 *
 * At request time a visitor is waiting, so both ladders are short. Two
 * measurements drove that:
 *
 * 1. A 100-page cold sweep at concurrency 20 produced ten HTTP 500s that each
 *    took **49 s** to surface - the patient ladder's full 47 s of sleeps in
 *    front of a failure that was never going to clear.
 * 2. Those ten paths hit the network exactly **twice** each, not six times.
 *    Next dedupes identical `fetch` calls within a render pass, so the later
 *    rungs are sleeps, not extra attempts. Waiting longer buys nothing here.
 *
 * Failing fast is also cheap: the route is ISR-backed, so nothing is cached
 * and the next request re-renders. The same ten URLs served 200 in ~17 ms
 * immediately afterwards.
 */
const IS_BUILD = process.env.NEXT_PHASE === 'phase-production-build'

const SERVER_ERROR_DELAYS_MS = IS_BUILD ? [200, 400, 2_000, 15_000, 30_000] : [200, 400]
const RATE_LIMIT_DELAYS_MS = IS_BUILD ? [2_000, 15_000, 30_000, 61_000] : [500, 2_000]

async function apiFetch<T>(path: string, opts: FetchOpts): Promise<T> {
  let lastStatus = 0
  let serverErrorAttempt = 0
  let rateLimitAttempt = 0
  for (;;) {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      next: { revalidate: opts.revalidate, tags: opts.tags },
    })
    if (res.ok) return res.json()
    lastStatus = res.status
    if (res.status === 429 && rateLimitAttempt < RATE_LIMIT_DELAYS_MS.length) {
      await new Promise(r => setTimeout(r, RATE_LIMIT_DELAYS_MS[rateLimitAttempt++]))
      continue
    }
    if (res.status >= 500 && serverErrorAttempt < SERVER_ERROR_DELAYS_MS.length) {
      await new Promise(r => setTimeout(r, SERVER_ERROR_DELAYS_MS[serverErrorAttempt++]))
      continue
    }
    break
  }
  throw new ApiError(lastStatus, path)
}

// Same retry policy as apiFetch, but a 404 means "nothing to show" rather
// than an error — used by endpoints with a genuine empty state, like
// /quiz/weekly on a recess week with no qualifying scrutin (MON-185).
async function apiFetchOptional<T>(path: string, opts: FetchOpts): Promise<T | null> {
  let lastStatus = 0
  let serverErrorAttempt = 0
  let rateLimitAttempt = 0
  for (;;) {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      next: { revalidate: opts.revalidate, tags: opts.tags },
    })
    if (res.ok) return res.json()
    if (res.status === 404) return null
    lastStatus = res.status
    if (res.status === 429 && rateLimitAttempt < RATE_LIMIT_DELAYS_MS.length) {
      await new Promise(r => setTimeout(r, RATE_LIMIT_DELAYS_MS[rateLimitAttempt++]))
      continue
    }
    if (res.status >= 500 && serverErrorAttempt < SERVER_ERROR_DELAYS_MS.length) {
      await new Promise(r => setTimeout(r, SERVER_ERROR_DELAYS_MS[serverErrorAttempt++]))
      continue
    }
    break
  }
  throw new ApiError(lastStatus, path)
}

async function apiPost<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  if (!res.ok) throw new ApiError(res.status, path)
  return res.json()
}

export const api = {
  deputies: {
    list: (params?: { search?: string; party?: string; department?: string; limit?: number; offset?: number }) => {
      const q = new URLSearchParams()
      if (params?.search) q.set('search', params.search)
      if (params?.party) q.set('party', params.party)
      if (params?.department) q.set('department', params.department)
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.offset) q.set('offset', String(params.offset))
      return apiFetch<DeputyListResponse>(
        `/deputies/?${q}`,
        { revalidate: DAILY_REVALIDATE_SECONDS, tags: [DEPUTIES_TAG] }
      )
    },
    get: (id: string) =>
      apiFetch<Deputy>(`/deputies/${id}/`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [DEPUTIES_TAG, deputyTag(id)],
      }),
    scorecard: (id: string) =>
      apiFetch<Scorecard>(`/deputies/${id}/scorecard/`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [MARTS_TAG, deputyTag(id)],
      }),
    scorecards: () =>
      apiFetch<ScorecardListResponse>('/deputies/scorecards', {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [MARTS_TAG],
      }),
    stats: (party?: string) => {
      const q = new URLSearchParams()
      if (party) q.set('party', party)
      const qs = q.toString()
      return apiFetch<DeputyStats>(`/deputies/stats/${qs ? `?${qs}` : ''}`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [MARTS_TAG],
      })
    },
    votes: (id: string, limit = 10, since?: string) => {
      const q = new URLSearchParams({ limit: String(limit) })
      if (since) q.set('since', since)
      // No VOTE_SUMMARIES_TAG: see the deliberate gap documented in @/lib/cacheTags.
      return apiFetch<DeputyVotesResponse>(`/deputies/${id}/votes/?${q}`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [POSITIONS_TAG, deputyTag(id)],
      })
    },
    alignment: (id: string) =>
      apiFetch<Alignment>(`/deputies/${id}/alignment/`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [MARTS_TAG, deputyTag(id)],
      }),
    dissidentVotes: (id: string, limit = 10) =>
      apiFetch<DissidentVotesResponse>(`/deputies/${id}/dissident-votes/?limit=${limit}`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [MARTS_TAG, POSITIONS_TAG, deputyTag(id)],
      }),
    divergingVotes: (id: string, otherId: string, limit = 10) =>
      apiFetch<DivergingVotesResponse>(
        `/deputies/${id}/diverging-votes/?other_deputy_id=${encodeURIComponent(otherId)}&limit=${limit}`,
        {
          revalidate: DAILY_REVALIDATE_SECONDS,
          tags: [POSITIONS_TAG, deputyTag(id), deputyTag(otherId)],
        }
      ),
  },
  departments: {
    get: (code: string) =>
      apiFetch<DepartmentDetail>(`/departments/${encodeURIComponent(code)}`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [DEPUTIES_TAG, MARTS_TAG, POSITIONS_TAG],
      }),
  },
  circonscriptions: {
    // ADR-047: only the point goes to MonÉlu, in a POST body, never in a URL.
    locate: (point: Schemas['LocateRequest'], signal?: AbortSignal) =>
      apiPost<LocateResponse>('/circonscriptions/locate', point, signal),
    abroad: () =>
      apiFetch<AbroadSeat[]>('/circonscriptions/abroad', {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [DEPUTIES_TAG],
      }),
  },
  lois: {
    // A bill page reads the parcours (dossier ingestion) and its scrutins and
    // summaries, so it rides the families that change with them.
    list: () =>
      apiFetch<LoiListResponse>('/lois?limit=200', {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [VOTES_TAG, VOTE_SUMMARIES_TAG, MARTS_TAG],
      }),
    get: (uid: string) =>
      apiFetch<LoiDetail>(`/lois/${encodeURIComponent(uid)}`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [VOTES_TAG, VOTE_SUMMARIES_TAG, MARTS_TAG],
      }),
  },
  groups: {
    get: (slug: string) =>
      apiFetch<GroupDetail>(`/groups/${encodeURIComponent(slug)}`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [DEPUTIES_TAG, MARTS_TAG, POSITIONS_TAG],
      }),
  },
  themes: {
    get: (slug: string, params?: { limit?: number; offset?: number }) => {
      const q = new URLSearchParams()
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.offset) q.set('offset', String(params.offset))
      const qs = q.toString()
      return apiFetch<ThemeDetail>(
        `/themes/${encodeURIComponent(slug)}${qs ? `?${qs}` : ''}`,
        {
          revalidate: DAILY_REVALIDATE_SECONDS,
          tags: [VOTES_TAG, VOTE_SUMMARIES_TAG, POSITIONS_TAG],
        }
      )
    },
  },
  agenda: {
    // The ordre du jour is rewritten constantly upstream (ADR-030), but this
    // table only moves when `ingest_agenda.py` runs - and that run POSTs
    // /api/revalidate, which invalidates `/agenda` and `/`. So the interval is
    // a fallback, not the refresh mechanism (GH #352) - but the no-argument
    // call gets the windowed one: it asks for the *current ISO week*, so its
    // URL is identical either side of the Monday rollover and a daily entry
    // would keep serving last week. `/` passes explicit `from`/`to` dates, so
    // its URL changes with the day and it re-fetches on its own.
    get: (params?: { from?: string; to?: string }) => {
      const q = new URLSearchParams()
      if (params?.from) q.set('from', params.from)
      if (params?.to) q.set('to', params.to)
      const qs = q.toString()
      // VOTES_TAG as well as AGENDA_TAG: an item carries `vote_id`/`result`
      // once a scrutin exists for its dossier, so a new vote changes this
      // payload without the agenda table moving (ADR-030).
      return apiFetch<AgendaResponse>(`/agenda${qs ? `?${qs}` : ''}`, {
        revalidate: qs ? DAILY_REVALIDATE_SECONDS : WINDOWED_REVALIDATE_SECONDS,
        tags: [AGENDA_TAG, VOTES_TAG],
      })
    },
  },
  votes: {
    list: (params?: { result?: string; theme?: string; search?: string; limit?: number; offset?: number; before?: string }) => {
      const q = new URLSearchParams()
      if (params?.result) q.set('result', params.result)
      if (params?.theme)  q.set('theme',  params.theme)
      if (params?.search) q.set('search', params.search)
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.offset) q.set('offset', String(params.offset))
      if (params?.before) q.set('before', params.before)
      return apiFetch<VoteListResponse>(
        `/votes/?${q}`,
        { revalidate: DAILY_REVALIDATE_SECONDS, tags: [VOTES_TAG, VOTE_SUMMARIES_TAG] }
      )
    },
    latest: () =>
      apiFetch<Vote[]>('/votes/latest/', {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [VOTES_TAG, VOTE_SUMMARIES_TAG],
      }),
    // Entity tag only: one corrected scrutin or one retried summary purges
    // this page without touching the other ~5 100 vote pages. The family
    // tags belong on the *lists*, which genuinely change when any vote does.
    get: (id: string) =>
      apiFetch<VoteDetail>(`/votes/${id}/`, {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [voteTag(id)],
      }),
  },
  quiz: {
    // The question set is a versioned repo file server-side (ADR-025) — it only
    // changes by deploy, so cache it as aggressively as immutable snapshots.
    questions: () =>
      apiFetch<QuizQuestionsResponse>('/quiz/questions', {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [VOTES_TAG],
      }),
    // Same qualifying scrutin all week (MON-185); null on a recess week with
    // no qualifying scrutin — the homepage widget renders nothing then.
    weekly: () =>
      apiFetchOptional<QuizWeeklyQuestion>('/quiz/weekly', {
        revalidate: DAILY_REVALIDATE_SECONDS,
        tags: [VOTES_TAG],
      }),
    match: (
      answers: QuizAnswer[],
      department?: string,
      focusDeputyId?: string
    ) =>
      apiPost<QuizMatchResponse>('/quiz/match', {
        answers,
        ...(department ? { department } : {}),
        ...(focusDeputyId ? { focus_deputy_id: focusDeputyId } : {}),
      }),
    // Sends the answers, not the result: the server recomputes before storing
    // (ADR-025) so a share can never carry client-forged percentages.
    // `includeAnswers` is opt-in, default off (ADR-028, MON-184) — it stores
    // the answers themselves so a later visitor can run a friend comparison.
    share: (
      answers: QuizAnswer[],
      department?: string,
      includeAnswers?: boolean
    ) =>
      apiPost<QuizShareResult>('/quiz/share', {
        answers,
        ...(department ? { department } : {}),
        ...(includeAnswers ? { include_answers: true } : {}),
      }),
    // Immutable snapshots — cache like chat shares / verifications.
    getShare: (id: string) => apiFetch<QuizShareResult>(`/quiz/share/${id}`, { revalidate: DAILY_REVALIDATE_SECONDS }),
  },
  search: (question: string, signal?: AbortSignal) =>
    apiPost<SearchResult>('/search/', { question }, signal),
  verify: (claim: string, signal?: AbortSignal) =>
    apiPost<VerifyResult>('/verify/', { claim }, signal),
  // Verdicts are immutable snapshots (ADR-022) — cache aggressively.
  verification: (id: string) => apiFetch<VerifyResult>(`/verify/${id}`, { revalidate: DAILY_REVALIDATE_SECONDS }),
  // Chat shares are immutable snapshots too (ADR-024) — same caching approach.
  shareAnswer: (result: SearchResult) =>
    apiPost<ChatShareResult>('/search/share', {
      question: result.question,
      answer: result.answer,
      sources: result.sources,
      confidence: result.confidence,
      data_source: result.data_source,
      caveat: result.caveat,
    }),
  chatShare: (id: string) => apiFetch<ChatShareResult>(`/search/share/${id}`, { revalidate: DAILY_REVALIDATE_SECONDS }),
  feedback: {
    chat: (vote: 'up' | 'down', question: string, answer: string, sources: SearchResult['sources']) =>
      apiPost<FeedbackResponse>('/feedback/chat', { vote, question, answer, sources }),
    report: (report: Schemas['ErrorReportRequest']) => apiPost<FeedbackResponse>('/feedback/report', report),
  },
  health: () =>
    apiFetch<Record<string, unknown>>('/health/', {
      revalidate: HEALTH_REVALIDATE_SECONDS,
      tags: [HEALTH_TAG],
    }),
}

// CSV export download URLs (MON-97) — plain hrefs, the browser downloads
// straight from the API (Content-Disposition: attachment).
export const csvUrl = {
  scorecard: () => `${API_BASE}/deputies/scorecard.csv`,
  deputyVotes: (id: string) => `${API_BASE}/deputies/${encodeURIComponent(id)}/votes.csv`,
  votePositions: (id: string) => `${API_BASE}/votes/${encodeURIComponent(id)}/positions.csv`,
}
