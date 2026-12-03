import { createHash, createHmac, timingSafeEqual } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

/**
 * R4 edit PIN — one shared number for every R4.
 *
 * Where the server reads it (first match wins):
 *   1. env `R4_EDIT_PIN`            — production (Vercel → Settings → Environment Variables)
 *   2. file `r4-pin.local`          — local dev; gitignored (`*.local`), first line = the PIN
 *
 * The PIN never ships in the client bundle: the browser only ever sends what the
 * user typed, and the server answers with an HttpOnly session cookie.
 */

export const PIN_RE = /^\d{4,8}$/

export async function readPin(): Promise<string | null> {
  const env = process.env.R4_EDIT_PIN?.trim()
  if (env) return PIN_RE.test(env) ? env : null
  try {
    const first = (await readFile(resolve(process.cwd(), process.env.R4_PIN_FILE || 'r4-pin.local'), 'utf8')).split(/\r?\n/)[0].trim()
    return PIN_RE.test(first) ? first : null
  } catch {
    return null
  }
}

const sha = (s: string) => createHash('sha256').update(s).digest()
const same = (a: string, b: string) => {
  const x = sha(a)
  const y = sha(b)
  return timingSafeEqual(x, y)
}
export const pinMatches = (typed: string, pin: string) => same(typed, pin)

// ── session cookie ────────────────────────────────────────────────────────────
// token = "<expiry ms>.<hmac>" signed with a key derived from the PIN, so changing
// the PIN signs everyone out. R4_SESSION_SECRET (optional) adds a server-only salt.
export const COOKIE = 'r4s'
export const SESSION_MS = 12 * 60 * 60 * 1000

const keyOf = (pin: string) => sha(`aav-r4-session|${process.env.R4_SESSION_SECRET ?? ''}|${pin}`)
const mac = (pin: string, exp: number) => createHmac('sha256', keyOf(pin)).update(`r4|${exp}`).digest('base64url')

export const issueToken = (pin: string, now = Date.now()) => {
  const exp = now + SESSION_MS
  return `${exp}.${mac(pin, exp)}`
}

export function tokenValid(token: string | undefined, pin: string | null, now = Date.now()) {
  if (!token || !pin) return false
  const [expRaw, sig] = token.split('.')
  const exp = Number(expRaw)
  if (!Number.isFinite(exp) || exp < now || !sig) return false
  return same(sig, mac(pin, exp))
}

export function readCookie(req: Request, name = COOKIE) {
  const raw = req.headers.get('cookie') ?? ''
  for (const part of raw.split(';')) {
    const [k, ...v] = part.trim().split('=')
    if (k === name) return decodeURIComponent(v.join('='))
  }
  return undefined
}

const secure = (req: Request) => new URL(req.url).protocol === 'https:' || req.headers.get('x-forwarded-proto') === 'https'
export const sessionCookie = (req: Request, token: string) =>
  `${COOKIE}=${token}; Path=/api/r4; HttpOnly; SameSite=Strict; Max-Age=${SESSION_MS / 1000}${secure(req) ? '; Secure' : ''}`
export const clearCookie = (req: Request) => `${COOKIE}=; Path=/api/r4; HttpOnly; SameSite=Strict; Max-Age=0${secure(req) ? '; Secure' : ''}`

// ── brute-force guard ─────────────────────────────────────────────────────────
// Per client IP: 5 wrong PINs → locked for 5 minutes. In-memory, so it is per
// server instance — a speed bump, not a vault. Use 6+ digits for a real margin.
const MAX_FAILS = 5
const LOCK_MS = 5 * 60 * 1000
const fails = new Map<string, { n: number; until: number }>()

export const clientIp = (req: Request) => (req.headers.get('x-forwarded-for') ?? '').split(',')[0].trim() || req.headers.get('x-real-ip') || 'local'

export function lockedFor(ip: string, now = Date.now()) {
  const f = fails.get(ip)
  return f && f.until > now ? Math.ceil((f.until - now) / 1000) : 0
}
export function noteFail(ip: string, now = Date.now()) {
  const f = fails.get(ip)
  const n = (f && f.until <= now && f.n >= MAX_FAILS ? 0 : (f?.n ?? 0)) + 1
  fails.set(ip, { n, until: n >= MAX_FAILS ? now + LOCK_MS : 0 })
  if (fails.size > 5000) fails.clear()
  return MAX_FAILS - n
}
export const clearFails = (ip: string) => fails.delete(ip)
