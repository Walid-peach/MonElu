import type { QuizMatchResponse, QuizQuestion, QuizShareResult } from '@/lib/api'
import type { ResolvedDepartment } from '@/lib/postal'
import { initialQuizFlow, MIN_ANSWERS, reduce, type QuizFlowEvent, type QuizFlowState } from '@/lib/quizFlow'

const RESULT = { top_matches: [], groups: [] } as unknown as QuizMatchResponse
const GIRONDE: ResolvedDepartment = { code: '33', nom: 'Gironde' } as ResolvedDepartment
const LANDES: ResolvedDepartment = { code: '40', nom: 'Landes' } as ResolvedDepartment
const SHARE = {
  id: 'abc',
  result: { version: 'v1', answers: [{ vote_id: 'V1', position: 'pour' }] },
} as unknown as QuizShareResult

function questions(n: number): QuizQuestion[] {
  return Array.from({ length: n }, (_, i) => ({ vote_id: `V${i}` }) as QuizQuestion)
}

function alphabet(n: number): QuizFlowEvent[] {
  return [
    { type: 'questionsLoaded', questions: questions(n), version: 'v1' },
    { type: 'questionsFailed' },
    { type: 'focusDeputyLoaded', deputyId: 'PA1', name: 'Alice' },
    { type: 'focusDeputyLoaded', deputyId: 'PA9', name: 'Other' },
    { type: 'compareShareLoaded', compareId: 'abc', share: SHARE },
    { type: 'started' },
    { type: 'advanced' },
    { type: 'wentBack' },
    { type: 'groupAnswered', group: 'RN', answeredCount: MIN_ANSWERS },
    { type: 'groupAnswered', group: null, answeredCount: MIN_ANSWERS - 1 },
    { type: 'resumed' },
    { type: 'postalLookupStarted' },
    { type: 'postalLookupResolved', departments: [] },
    { type: 'postalLookupResolved', departments: [GIRONDE] },
    { type: 'postalLookupResolved', departments: [GIRONDE, LANDES] },
    { type: 'postalInputChanged' },
    { type: 'matchRequested', department: null },
    { type: 'matchRequested', department: LANDES, addressDeputyId: 'PA2' },
    { type: 'matchSucceeded', result: RESULT },
    { type: 'matchFailed' },
    { type: 'restarted' },
  ]
}

type Graph = {
  states: Map<string, QuizFlowState>
  edges: Map<string, Set<string>>
  identityViolations: string[]
}

function key(state: QuizFlowState): string {
  return JSON.stringify(state)
}

function explore(n: number, entry: { deputyId?: string; compareId?: string }): Graph {
  const events = alphabet(n)
  const start = initialQuizFlow(entry)
  const states = new Map([[key(start), start]])
  const edges = new Map<string, Set<string>>()
  const identityViolations: string[] = []
  const queue = [start]
  while (queue.length > 0) {
    const state = queue.shift()!
    const from = key(state)
    const out = new Set<string>()
    for (const event of events) {
      const next = reduce(state, event)
      const to = key(next)
      const entryReply = event.type === 'focusDeputyLoaded' || event.type === 'compareShareLoaded'
      if (to === from && next !== state && !entryReply) {
        identityViolations.push(`${state.step.name} + ${event.type}`)
      }
      out.add(to)
      if (!states.has(to)) {
        states.set(to, next)
        queue.push(next)
      }
    }
    edges.set(from, out)
    if (states.size > 5000) throw new Error('state space did not close')
  }
  return { states, edges, identityViolations }
}

function canReach(graph: Graph, from: string, goal: (s: QuizFlowState) => boolean): boolean {
  const seen = new Set([from])
  const queue = [from]
  while (queue.length > 0) {
    const current = queue.shift()!
    if (goal(graph.states.get(current)!)) return true
    for (const next of graph.edges.get(current) ?? []) {
      if (!seen.has(next)) {
        seen.add(next)
        queue.push(next)
      }
    }
  }
  return false
}

const ENTRIES = [{}, { deputyId: 'PA1' }, { compareId: 'abc' }]

describe.each([1, 2, 3, 10])('the quiz flow with %i questions, every reachable state', n => {
  describe.each(ENTRIES)('entered with %o', entry => {
    const graph = explore(n, entry)

    it('keeps the question index inside the question set', () => {
      for (const state of graph.states.values()) {
        if (state.step.name !== 'questions') continue
        expect(state.step.index).toBeGreaterThanOrEqual(0)
        expect(state.step.index).toBeLessThan(state.questions!.length)
      }
    })

    it('has the question set from the intro on', () => {
      for (const state of graph.states.values()) {
        const before = state.step.name === 'loading' || state.step.name === 'loadFailed'
        expect(state.questions === null).toBe(before)
      }
    })

    it('can still reach a result, unless the question set failed to load', () => {
      for (const [id, state] of graph.states) {
        if (state.step.name === 'loadFailed') continue
        expect(canReach(graph, id, s => s.step.name === 'results')).toBe(true)
      }
    })

    it('returns the same object for every event that changes nothing', () => {
      expect(graph.identityViolations).toEqual([])
    })

    it('shows a result computed for the department that was sent', () => {
      for (const [id, state] of graph.states) {
        if (state.step.name !== 'matching') continue
        const request = state.step.request
        for (const next of graph.edges.get(id)!) {
          const after = graph.states.get(next)!
          if (after.step.name === 'results') expect(after.step.department).toBe(request.department)
        }
      }
    })

    it('sends a focus deputy only once that deputy is known', () => {
      for (const state of graph.states.values()) {
        if (state.step.name !== 'matching') continue
        const sent = state.step.request.focusDeputyId
        if (sent !== undefined && sent !== 'PA2') {
          expect(state.focus?.name).toBeTruthy()
          expect(sent).toBe(state.focus?.deputyId)
        }
      }
    })
  })
})
