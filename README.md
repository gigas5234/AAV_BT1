# AAV BT1 · Bear Trap Rally Planner

Mobile-first web app for the Kingshot Bear Trap (Pitfall) event: pick today's
roster, auto-split into two staggered waves (main + support rallies), and
simulate placement on a snap grid around the trap.

Design notes and the operating philosophy live in [`CLAUDE.md`](./CLAUDE.md).

## Stack

React + TypeScript + Vite + Tailwind CSS v4. Local state only, except R4 Management (`/api/r4`, see below).
Selection, edited capacities, placement, and settings persist in `localStorage`.

## Develop

```bash
npm install
npm run dev        # http://localhost:5173
npm run typecheck  # tsc --noEmit
npm run build      # outputs static site to dist/
npm run preview    # serve the production build locally
```

## Deploy (static hosting)

Deployed on Vercel at the site root. `vite.config.ts` sets `base: '/'` and
`vercel.json` rewrites every path to `index.html`, so `/event` (the temporary
event page) loads directly and survives a refresh. Hosting under a sub-path
would need `base` changed to match.

## R4 Management (`/management`): data JSON and edit PIN

Everyone can view. **편집 (Edit)** asks for the R4 PIN on a number pad; the
server checks it and keeps the browser signed in for 12 hours (HttpOnly cookie,
🔒 button signs out). Staff notes (전달사항) and editing are only visible while
signed in. Code: `server/r4/` (API), `api/r4.ts` (Vercel Function), `src/data/r4Store.ts` (client).

**PIN** — one number (4–8 digits, 6+ recommended) for all R4:

- Local: put it on the first line of `r4-pin.local` in the project root. The file is
  gitignored, so it never reaches GitHub. The server re-reads it on every login.
- Production (Vercel): Settings → Environment Variables → `R4_EDIT_PIN` = the same number,
  then redeploy. Changing the PIN signs everyone out.
- 5 wrong tries from one IP lock it for 5 minutes.

**Data** — one JSON document:

- Local (`npm run dev` / `npm run preview`): `data/r4.json` (gitignored), created on first save.
- Production: Vercel functions can't keep files, so the server saves `r4.json` on a
  data-only branch **`r4-data`** of this repo (created on the first save, with its own
  `vercel.json` that turns deployments off). You can read or hand-edit it on GitHub.
  Needs Vercel env `R4_GITHUB_TOKEN`: a fine-grained GitHub token for this repo only,
  permission **Contents: Read and write**. Without it the page is view-only.
  Note: the repo is public, so that JSON (including staff notes) is public on GitHub.
- Optional env: `R4_GITHUB_REPO` (default: the deployed repo), `R4_GITHUB_BRANCH` (`r4-data`),
  `R4_DATA_FILE`, `R4_PIN_FILE`, `R4_SESSION_SECRET`.

## Temporary event page (`/event`)

- Video: `src/assets/promo/intro.mp4` (optional still: `promo/poster.webp`)
- Text and end date: `src/data/promo.ts` (`PROMO_TEXT`, `PROMO.until`)
- While live it shows as a banner on the home screen; after `until` the banner
  hides and `/event` falls back to home. `PROMO.enabled = false` turns it off.

First load is ~230 KB (JS + CSS + hero image), all cached afterwards.

## Layout

- `src/data/members.ts` — roster seed (level, rally capacity, priority, trap coord)
- `src/data/settings.ts` — default settings
- `src/logic/buildPlan.ts` — wave split, coverage, cycle model, warnings
- `src/components/` — Landing, BottomNav, Roster, Plan, Placement, Guide, Slots
- `src/storage.ts` — localStorage persistence
