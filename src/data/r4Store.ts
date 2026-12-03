import { emptyData, publicView, withSeed, type R4Data } from './r4'

/**
 * Where R4 Management reads and saves its data: the /api/r4 server
 * (server/r4/handler.ts — the Vite dev server locally, a Vercel Function in
 * production). The data is one JSON document; see server/r4/store.ts for where
 * that JSON lives.
 *
 * Everyone can read. Saving needs the R4 PIN: the server checks it and answers
 * with an HttpOnly session cookie. No PIN or key ever ships in this bundle.
 */

export class ConflictError extends Error {
  constructor() {
    super('conflict')
  }
}
export class AuthError extends Error {
  constructor() {
    super('auth')
  }
}

/** file = JSON on the dev machine · github = data branch · none = server has nowhere to save · offline = no server reachable */
export type StorageKind = 'file' | 'github' | 'none' | 'offline'
export type Loaded = { data: R4Data; canEdit: boolean; storage: StorageKind }
export type LoginResult = { ok: true } | { ok: false; reason: 'wrong'; left: number } | { ok: false; reason: 'locked'; retryAfter: number } | { ok: false; reason: 'unset' | 'error' }

export interface R4Repository {
  load(): Promise<Loaded>
  /** Saves the whole snapshot. ConflictError if someone saved since `data.revision`, AuthError if the session ended. */
  save(data: R4Data): Promise<R4Data>
  login(pin: string): Promise<LoginResult>
  logout(): Promise<void>
}

export function httpRepo(base: string): R4Repository {
  const opts: RequestInit = { credentials: 'same-origin', cache: 'no-store' }
  return {
    async load() {
      const offline: Loaded = { data: publicView(withSeed(emptyData())), canEdit: false, storage: 'offline' }
      const r = await fetch(base, opts).catch(() => null)
      if (!r) throw new Error('network')
      if (r.status >= 500) throw new Error(`load failed (${r.status})`)
      // static hosting without the function (404, or index.html from an old deploy): read-only seed, never a fake save
      if (!r.ok || !(r.headers.get('content-type') ?? '').includes('json')) return offline
      const j = (await r.json()) as Loaded
      return { data: withSeed(j.data), canEdit: !!j.canEdit, storage: j.storage }
    },
    async save(data) {
      const r = await fetch(base, {
        ...opts,
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', 'If-Match': String(data.revision) },
        body: JSON.stringify(data),
      })
      if (r.status === 409) throw new ConflictError()
      if (r.status === 401) throw new AuthError()
      if (!r.ok) throw new Error(`save failed (${r.status})`)
      return ((await r.json()) as { data: R4Data }).data
    },
    async login(pin) {
      try {
        const r = await fetch(`${base}?action=login`, { ...opts, method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pin }) })
        if (r.status === 204) return { ok: true }
        const j = (await r.json().catch(() => ({}))) as { error?: string; left?: number; retryAfter?: number }
        if (r.status === 401) return { ok: false, reason: 'wrong', left: j.left ?? 0 }
        if (r.status === 429) return { ok: false, reason: 'locked', retryAfter: j.retryAfter ?? 60 }
        if (j.error === 'pin-not-set') return { ok: false, reason: 'unset' }
        return { ok: false, reason: 'error' }
      } catch {
        return { ok: false, reason: 'error' }
      }
    },
    async logout() {
      await fetch(`${base}?action=logout`, { ...opts, method: 'POST' }).catch(() => undefined)
    },
  }
}

const API = (import.meta.env.VITE_R4_API_URL as string | undefined) || '/api/r4'
export const r4Repo: R4Repository = httpRepo(API)
