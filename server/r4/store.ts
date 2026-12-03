import { mkdir, readFile, rename, writeFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { emptyData, type R4Data } from '../../src/data/r4.js'

/**
 * Where the R4 data JSON lives. One JSON document, saved whole.
 *
 *  - `file`   — a JSON file on disk (local dev: `data/r4.json`, gitignored).
 *  - `github` — `r4.json` on a data-only branch (`r4-data`) of this repo, written
 *               through the GitHub API. Used on Vercel, whose function disk is
 *               read-only/ephemeral. Needs env `R4_GITHUB_TOKEN`.
 *  - `none`   — on Vercel without a token: read-only, nothing to save to.
 */
export class StaleError extends Error {
  constructor() {
    super('stale')
  }
}

export interface Store {
  readonly kind: 'file' | 'github' | 'none'
  read(): Promise<R4Data>
  /** Writes `next` only if the stored revision is still `expected`; throws StaleError otherwise. */
  write(next: R4Data, expected: number): Promise<void>
}

// ── file ─────────────────────────────────────────────────────────────────────
export function fileStore(path: string): Store {
  const abs = resolve(process.cwd(), path)
  let queue: Promise<unknown> = Promise.resolve()
  const read = async (): Promise<R4Data> => {
    try {
      return JSON.parse(await readFile(abs, 'utf8')) as R4Data
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code === 'ENOENT') return emptyData()
      throw e
    }
  }
  return {
    kind: 'file',
    read,
    write(next, expected) {
      // serialize writes so the revision check and the write can't interleave
      const run = queue.then(async () => {
        const cur = await read()
        if (cur.revision !== expected) throw new StaleError()
        await mkdir(dirname(abs), { recursive: true })
        const tmp = `${abs}.tmp`
        await writeFile(tmp, `${JSON.stringify(next, null, 2)}\n`, 'utf8')
        await rename(tmp, abs)
      })
      queue = run.catch(() => undefined)
      return run
    },
  }
}

// ── github ───────────────────────────────────────────────────────────────────
type GhOpts = { token: string; repo: string; branch: string; path: string }

export function githubStore({ token, repo, branch, path }: GhOpts): Store {
  const api = `https://api.github.com/repos/${repo}`
  const headers = {
    Authorization: `Bearer ${token}`,
    Accept: 'application/vnd.github+json',
    'X-GitHub-Api-Version': '2022-11-28',
    'User-Agent': 'aav-r4-admin',
  }
  const gh = (url: string, init?: RequestInit) => fetch(url, { ...init, headers: { ...headers, ...(init?.body ? { 'Content-Type': 'application/json' } : {}) } })
  const b64 = (s: string) => Buffer.from(s, 'utf8').toString('base64')

  // short per-instance cache: page views don't each cost a GitHub call
  let cache: { at: number; data: R4Data; sha: string | null } | null = null
  const TTL = 5000

  async function fetchCurrent(): Promise<{ data: R4Data; sha: string | null }> {
    const r = await gh(`${api}/contents/${encodeURI(path)}?ref=${encodeURIComponent(branch)}`)
    if (r.status === 404) return { data: emptyData(), sha: null }
    if (!r.ok) throw new Error(`github read ${r.status}`)
    const j = (await r.json()) as { content: string; sha: string }
    return { data: JSON.parse(Buffer.from(j.content, 'base64').toString('utf8')) as R4Data, sha: j.sha }
  }

  /**
   * First save: create the data branch as an orphan holding only the JSON plus a
   * vercel.json that turns deployments off for it (Vercel reads the pushed
   * branch's own vercel.json), so a save never triggers a build.
   */
  async function createBranch(json: string) {
    const noDeploy = `${JSON.stringify({ git: { deploymentEnabled: false } }, null, 2)}\n`
    const tree = await gh(`${api}/git/trees`, {
      method: 'POST',
      body: JSON.stringify({
        tree: [
          { path, mode: '100644', type: 'blob', content: json },
          { path: 'vercel.json', mode: '100644', type: 'blob', content: noDeploy },
        ],
      }),
    })
    if (!tree.ok) throw new Error(`github tree ${tree.status}`)
    const commit = await gh(`${api}/git/commits`, { method: 'POST', body: JSON.stringify({ message: 'R4 data: first save', tree: ((await tree.json()) as { sha: string }).sha, parents: [] }) })
    if (!commit.ok) throw new Error(`github commit ${commit.status}`)
    const ref = await gh(`${api}/git/refs`, { method: 'POST', body: JSON.stringify({ ref: `refs/heads/${branch}`, sha: ((await commit.json()) as { sha: string }).sha }) })
    if (ref.status === 422) throw new StaleError() // someone created it first
    if (!ref.ok) throw new Error(`github ref ${ref.status}`)
  }

  return {
    kind: 'github',
    async read() {
      if (cache && Date.now() - cache.at < TTL) return cache.data
      const cur = await fetchCurrent()
      cache = { at: Date.now(), ...cur }
      return cur.data
    },
    async write(next, expected) {
      const cur = await fetchCurrent()
      if (cur.data.revision !== expected) throw new StaleError()
      const json = `${JSON.stringify(next, null, 2)}\n`
      const branchMissing = !cur.sha && (await gh(`${api}/branches/${encodeURIComponent(branch)}`)).status === 404
      if (branchMissing) {
        await createBranch(json)
      } else {
        const r = await gh(`${api}/contents/${encodeURI(path)}`, {
          method: 'PUT',
          body: JSON.stringify({ message: `R4 data: revision ${next.revision}`, content: b64(json), branch, ...(cur.sha ? { sha: cur.sha } : {}) }),
        })
        if (r.status === 409 || r.status === 422) throw new StaleError() // sha moved under us
        if (!r.ok) throw new Error(`github write ${r.status}`)
      }
      cache = { at: Date.now(), data: next, sha: null }
    },
  }
}

// ── none ─────────────────────────────────────────────────────────────────────
const noneStore: Store = {
  kind: 'none',
  read: async () => emptyData(),
  write: async () => {
    throw new Error('no storage configured')
  },
}

let picked: Store | null = null
export function pickStore(): Store {
  if (picked) return picked
  const env = process.env
  const repo = env.R4_GITHUB_REPO || (env.VERCEL_GIT_REPO_OWNER && env.VERCEL_GIT_REPO_SLUG ? `${env.VERCEL_GIT_REPO_OWNER}/${env.VERCEL_GIT_REPO_SLUG}` : '')
  if (env.R4_GITHUB_TOKEN && repo) {
    picked = githubStore({ token: env.R4_GITHUB_TOKEN, repo, branch: env.R4_GITHUB_BRANCH || 'r4-data', path: env.R4_GITHUB_PATH || 'r4.json' })
  } else if (env.VERCEL) {
    picked = noneStore
  } else {
    picked = fileStore(env.R4_DATA_FILE || 'data/r4.json')
  }
  return picked
}
