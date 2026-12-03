import { publicView, type R4Data } from '../../src/data/r4.js'
import { clearCookie, clearFails, clientIp, issueToken, lockedFor, noteFail, PIN_RE, pinMatches, readCookie, readPin, sessionCookie, tokenValid } from './auth.js'
import { pickStore, StaleError } from './store.js'

/**
 * R4 Management API — one handler for the Vite dev server and the Vercel function.
 *
 *   GET  /api/r4                → { data, canEdit, storage }   (notes stripped unless signed in)
 *   PUT  /api/r4                body R4Data, If-Match: <revision>  → { data } | 401 | 409
 *   POST /api/r4?action=login   body { pin }  → 204 + session cookie | 401 | 429 | 503
 *   POST /api/r4?action=logout  → 204, cookie cleared
 */
const json = (body: unknown, status = 200, extra: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...extra } })

const MAX_BODY = 512 * 1024

/** Shape check — enough to refuse garbage, not a full schema. */
function looksLikeData(x: unknown): x is R4Data {
  const d = x as R4Data
  return (
    !!d &&
    typeof d === 'object' &&
    Number.isInteger(d.revision) &&
    Array.isArray(d.members) &&
    Array.isArray(d.duties) &&
    Array.isArray(d.assignments) &&
    (d.messages === undefined || Array.isArray(d.messages))
  )
}

async function readJson(req: Request): Promise<unknown> {
  const text = await req.text()
  if (text.length > MAX_BODY) throw new Error('too large')
  return JSON.parse(text)
}

export async function handleR4(req: Request): Promise<Response> {
  const url = new URL(req.url)
  const action = url.searchParams.get('action')
  const store = pickStore()
  const pin = await readPin()
  const authed = tokenValid(readCookie(req), pin)

  try {
    if (req.method === 'GET') {
      const data = await store.read()
      return json({ data: authed ? data : publicView(data), canEdit: authed && store.kind !== 'none', storage: store.kind })
    }

    if (req.method === 'POST' && action === 'login') {
      if (!pin) return json({ error: 'pin-not-set' }, 503)
      const ip = clientIp(req)
      const wait = lockedFor(ip)
      if (wait) return json({ error: 'locked', retryAfter: wait }, 429, { 'Retry-After': String(wait) })
      const body = (await readJson(req).catch(() => ({}))) as { pin?: unknown }
      const typed = typeof body.pin === 'string' ? body.pin : ''
      if (PIN_RE.test(typed) && pinMatches(typed, pin)) {
        clearFails(ip)
        return new Response(null, { status: 204, headers: { 'Set-Cookie': sessionCookie(req, issueToken(pin)), 'Cache-Control': 'no-store' } })
      }
      const left = noteFail(ip)
      await new Promise((r) => setTimeout(r, 400)) // slow down guessing
      return left > 0 ? json({ error: 'wrong', left }, 401) : json({ error: 'locked', retryAfter: lockedFor(ip) }, 429)
    }

    if (req.method === 'POST' && action === 'logout') {
      return new Response(null, { status: 204, headers: { 'Set-Cookie': clearCookie(req), 'Cache-Control': 'no-store' } })
    }

    if (req.method === 'PUT') {
      if (!authed) return json({ error: 'not-signed-in' }, 401)
      if (store.kind === 'none') return json({ error: 'no-storage' }, 503)
      const body = await readJson(req).catch(() => null)
      if (!looksLikeData(body)) return json({ error: 'bad-data' }, 400)
      const expected = Number(req.headers.get('if-match') ?? body.revision)
      if (!Number.isInteger(expected) || expected !== body.revision) return json({ error: 'bad-revision' }, 400)
      const next: R4Data = { ...body, revision: expected + 1, updatedAt: new Date().toISOString() }
      await store.write(next, expected)
      return json({ data: next })
    }

    return json({ error: 'not-found' }, 404)
  } catch (e) {
    if (e instanceof StaleError) return json({ error: 'conflict' }, 409)
    console.error('[r4]', e)
    return json({ error: 'server' }, 500)
  }
}
