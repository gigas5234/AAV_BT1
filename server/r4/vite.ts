import type { IncomingMessage, ServerResponse } from 'node:http'
import type { Connect, Plugin } from 'vite'
import { handleR4 } from './handler.js'

/** Serves /api/r4 from `npm run dev` and `npm run preview`, same handler as the Vercel function. */
async function toRequest(req: IncomingMessage): Promise<Request> {
  const chunks: Buffer[] = []
  if (req.method !== 'GET' && req.method !== 'HEAD') for await (const c of req) chunks.push(c as Buffer)
  const headers = new Headers()
  for (const [k, v] of Object.entries(req.headers)) if (v !== undefined) headers.set(k, Array.isArray(v) ? v.join(', ') : v)
  return new Request(`http://${req.headers.host ?? 'localhost'}${req.url}`, { method: req.method, headers, body: chunks.length ? Buffer.concat(chunks) : undefined })
}

const middleware: Connect.NextHandleFunction = (req, res: ServerResponse, next) => {
  if (!req.url?.startsWith('/api/r4')) return next()
  toRequest(req)
    .then(handleR4)
    .then(async (r) => {
      res.statusCode = r.status
      r.headers.forEach((v, k) => res.setHeader(k, v))
      res.end(Buffer.from(await r.arrayBuffer()))
    })
    .catch((e) => {
      console.error('[r4 dev api]', e)
      res.statusCode = 500
      res.end()
    })
}

export const r4Api = (): Plugin => ({
  name: 'r4-api',
  configureServer: (server) => void server.middlewares.use(middleware),
  configurePreviewServer: (server) => void server.middlewares.use(middleware),
})
