import { useEffect, useMemo, useState } from 'react'
import { EVENTS, type EventId, type EventMeta, BEARTRAP_SECTIONS } from '../events'
import { SOON_WINDOW_MS, countdownLabel, eventStatus } from '../data/schedule'
import { LANGS, useT, type Lang } from '../i18n'
import beartrapImg from '../assets/events/beartrap.webp'
import deploySimImg from '../assets/events/deploy-sim.webp'
import championshipImg from '../assets/events/championship.webp'
import vikingImg from '../assets/events/viking.webp'
import mysticImg from '../assets/events/mystic.webp'
import swordlandImg from '../assets/events/swordland.webp'
import eternityImg from '../assets/events/eternity.webp'
import governorImg from '../assets/events/governor.webp'
import brawlImg from '../assets/events/brawl.webp'
import triclashImg from '../assets/events/triclash.webp'
import { KVK_ACCENT } from './KvkCastle'
import { PROMO, PROMO_BANNER, PROMO_FACTS, PROMO_RESULT, PROMO_TEXT, promoLive } from '../data/promo'

// Event artwork (banners). Events without art fall back to an accent gradient.
const EVENT_IMG: Partial<Record<EventId, string>> = {
  governor: governorImg,
  championship: championshipImg,
  viking: vikingImg,
  mystic: mysticImg,
  brawl: brawlImg,
  triclash: triclashImg,
  eternity: eternityImg,
  swordland: swordlandImg,
}

const EVENT_ICON: Record<EventId, JSX.Element> = {
  governor: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M4 8l3.5 3L12 5l4.5 6L20 8l-1.5 10h-13z" strokeLinejoin="round" />
      <path d="M5.5 21h13" strokeLinecap="round" />
    </svg>
  ),
  championship: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M7 4h10v5a5 5 0 0 1-10 0z" strokeLinejoin="round" />
      <path d="M7 6H4.5v1A3 3 0 0 0 7 10M17 6h2.5v1a3 3 0 0 1-2.5 3M9.5 14.5h5M12 14v3.5M8.5 20h7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  viking: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M14 3l7 7-3 3-2-2-7 7-4 1 1-4 7-7-2-2z" strokeLinejoin="round" />
    </svg>
  ),
  mystic: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M12 3l1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8zM18 15l.9 2.1L21 18l-2.1.9L18 21l-.9-2.1L15 18l2.1-.9z" strokeLinejoin="round" />
    </svg>
  ),
  brawl: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M4 15c2-1 3.5-2.5 5-5l2 1.5c1.5-2.5 3-4 5-5l3 3c-1 2-2.5 3.5-5 5L12.5 13c-2.5 1.5-4 3-5 5z" strokeLinejoin="round" />
      <path d="M3 20h18" strokeLinecap="round" />
    </svg>
  ),
  // three banners meeting in the middle — one per alliance
  triclash: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M12 3.5 4.5 8v8L12 20.5 19.5 16V8z" strokeLinejoin="round" />
      <path d="M12 3.5v6M12 9.5 6 13M12 9.5l6 3.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  eternity: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <circle cx="12" cy="12" r="9" />
      <path d="M15 9l-1.5 4.5L9 15l1.5-4.5z" strokeLinejoin="round" />
    </svg>
  ),
  swordland: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
      <path d="M14.5 3H20v5.5l-9 9-2 .5.5-2zM6 15l3 3M4.5 17.5 3 21l3.5-1.5z" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
}

// Subtle marker for the spot the real event image will occupy.
function ImgHint() {
  return (
    <span className="absolute right-2.5 top-2.5 text-white/25">
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
        <rect x="3" y="4" width="18" height="16" rx="2.5" />
        <circle cx="8.5" cy="9.5" r="1.5" />
        <path d="M4 17l5-4 4 3 3-2 4 3" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  )
}

export default function EventHome({
  lang,
  onSetLang,
  onBearTrap,
  onDeploy,
  onKvkCastle,
  onPromo,
  onOpenEvent,
  onR4,
}: {
  lang: Lang
  onSetLang: (l: Lang) => void
  onBearTrap: () => void
  onDeploy: () => void
  onKvkCastle: () => void
  onPromo: () => void
  onOpenEvent: (id: EventId) => void
  onR4?: () => void
}) {
  const t = useT()

  // Re-check every minute so a label flips on its own while the hub is open.
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 60_000)
    return () => clearInterval(id)
  }, [])

  const status = (e: EventMeta) => eventStatus(e.schedule, now)

  // Live events float to the top, then the ones starting soonest; the rest keep their order.
  const ordered = useMemo(() => {
    const rank = (e: EventMeta) => {
      const st = eventStatus(e.schedule, now)
      if (st?.live) return 0
      if (st && st.startMs - now <= SOON_WINDOW_MS) return 1
      if (!st && e.hot) return 0
      if (!st && e.soon) return 1
      return 2
    }
    return EVENTS.map((e, i) => ({ e, i })).sort((a, b) => rank(a.e) - rank(b.e) || a.i - b.i).map((x) => x.e)
  }, [now])

  return (
    <div className="mx-auto max-w-[480px] px-4 pb-12 pt-6">
      <div className="popin flex items-start justify-between gap-3" style={{ animationDelay: '0ms' }}>
        <div className="min-w-0">
          <h1 className="flex items-center gap-1.5 text-xl font-bold text-white">
            <span className="text-amber-300">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
                <path d="M5 4h14v4a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4z" strokeLinejoin="round" />
                <path d="M5 6H3v1a2.5 2.5 0 0 0 2.5 2.5M19 6h2v1a2.5 2.5 0 0 1-2.5 2.5M9 16h6M12 12v4M8 20h8" strokeLinecap="round" />
              </svg>
            </span>
            {t('home.title')}
          </h1>
          <p className="mt-0.5 text-sm text-slate-400">{t('home.sub')}</p>
        </div>
        {/* R4 Management — the staff page, reachable from the top of the hub */}
        {onR4 && (
          <button
            onClick={onR4}
            title={t('r4.homeSub')}
            className="flex shrink-0 items-center gap-1.5 rounded-xl border border-white/15 bg-white/[0.05] px-2.5 py-2 text-[12.5px] font-semibold text-slate-100 transition-colors hover:border-amber-400/50 hover:bg-white/10 active:scale-[0.97]"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" className="h-4 w-4 text-amber-300" aria-hidden="true">
              <circle cx="9" cy="8" r="3.2" />
              <path d="M3.5 19c.6-3.2 2.8-5 5.5-5s4.9 1.8 5.5 5" strokeLinecap="round" />
              <path d="M15.5 5.2a3 3 0 0 1 0 5.6M17.5 14.3c1.7.6 2.8 2.2 3 4.7" strokeLinecap="round" />
            </svg>
            {t('r4.title')}
          </button>
        )}
      </div>

      {/* language — its own full-width row so nobody has to hunt for it */}
      <div className="popin mt-3 flex items-center gap-2 rounded-2xl border border-white/15 bg-white/[0.05] p-1.5" style={{ animationDelay: '30ms' }}>
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 text-slate-200" aria-hidden="true">
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
            <circle cx="12" cy="12" r="9" />
            <path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z" strokeLinejoin="round" />
          </svg>
        </span>
        <div className="grid flex-1 grid-cols-3 gap-1" role="group" aria-label="Language">
          {LANGS.map(({ id, label }) => (
            <button
              key={id}
              onClick={() => onSetLang(id)}
              aria-pressed={lang === id}
              className={`rounded-xl py-2 text-[13.5px] font-semibold transition-colors ${
                lang === id ? 'bg-amber-400 text-[#3a2600] shadow-md shadow-amber-500/25' : 'text-slate-200 active:bg-white/10'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* the event page (/event) — the poster banner, shown while the event is live */}
      {promoLive(now) && (
        <button
          onClick={onPromo}
          className="popin group relative mt-4 block w-full cursor-pointer overflow-hidden rounded-3xl border-2 text-left transition-all duration-200 hover:-translate-y-0.5 hover:shadow-xl hover:shadow-amber-500/20 active:scale-[0.98]"
          style={{ animationDelay: '50ms', borderColor: `${PROMO.accent}aa`, background: '#0d1320', boxShadow: `0 0 0 1px ${PROMO.accent}33, 0 10px 30px -10px ${PROMO.accent}66` }}
        >
          {/* 16:9 card: the (taller) poster sits whole in the middle, a blurred copy fills the sides */}
          <div className="relative aspect-video w-full overflow-hidden">
            {PROMO_BANNER && (
              <>
                <img src={PROMO_BANNER} alt="" aria-hidden="true" className="absolute inset-0 h-full w-full scale-125 object-cover opacity-60 blur-lg" />
                <img src={PROMO_BANNER} alt={PROMO_TEXT[lang].title} className="relative mx-auto h-full w-auto object-contain transition-transform duration-300 group-hover:scale-[1.02]" />
              </>
            )}
          </div>
          <span
            className="absolute left-3 top-3 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold tracking-wide text-[#3a2600] shadow-md ring-1 ring-amber-200/60"
            style={{ background: PROMO.accent }}
          >
            {PROMO_RESULT
              ? t('home.winner', { name: PROMO_RESULT.winner })
              : PROMO_FACTS.dateTime
                ? `${t('promo.badge')} · ${t('home.hot')}`
                : t('promo.special')}
          </span>
          <span className="absolute right-3 top-3 flex items-center gap-1.5 rounded-full bg-black/60 py-1.5 pl-3 pr-2 text-[12.5px] font-bold text-white ring-1 ring-white/30 backdrop-blur-sm transition-all group-hover:bg-amber-400 group-hover:text-[#3a2600]">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true">
              <path d="M8 5.5v13l10.5-6.5z" />
            </svg>
            {PROMO_RESULT ? t('home.results') : t('promo.watch')}
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.6" aria-hidden="true">
              <path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </span>
        </button>
      )}

      {/* Bear Trap — big hero banner (16:9). Image goes in the background layer. */}
      <button
        onClick={onBearTrap}
        className="popin group relative mt-4 block aspect-video w-full cursor-pointer overflow-hidden rounded-3xl border border-amber-400/25 text-left ring-0 ring-amber-400/0 transition-all duration-200 hover:-translate-y-0.5 hover:border-amber-400/60 hover:shadow-xl hover:shadow-amber-500/15 hover:ring-2 hover:ring-amber-400/30 active:scale-[0.98]"
        style={{ animationDelay: '70ms' }}
      >
        <img src={beartrapImg} alt="" className="absolute inset-0 h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]" />
        <span className="absolute left-3.5 top-3.5 rounded-full bg-amber-400 px-2.5 py-0.5 text-[11px] font-bold text-[#3a2600] shadow">{t('home.main')}</span>
        <span className="absolute bottom-4 right-4 z-10 flex h-9 w-9 items-center justify-center rounded-full bg-white/15 text-white ring-1 ring-white/25 backdrop-blur-sm transition-all group-hover:translate-x-0.5 group-hover:bg-amber-400 group-hover:text-[#3a2600] group-active:scale-90">
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2.4"><path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" /></svg>
        </span>
        <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-[#0b1220] via-[#0b1220]/25 to-transparent p-4">
          <h2 className="text-2xl font-bold text-white drop-shadow">{t('home.beartrap')}</h2>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {BEARTRAP_SECTIONS.map((s) => (
              <span key={s} className="rounded-md bg-white/15 px-2 py-0.5 text-[11px] font-medium text-white backdrop-blur-sm">
                {t(`tab.${s}`)}
              </span>
            ))}
          </div>
        </div>
      </button>

      {/* Deployment simulator — sits with Bear Trap, not inside it */}
      <button
        onClick={onDeploy}
        className="popin group relative mt-3 flex w-full cursor-pointer items-end overflow-hidden rounded-2xl border border-white/10 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-amber-400/50 hover:shadow-lg hover:shadow-black/30 active:scale-[0.98]"
        style={{ animationDelay: '105ms', aspectRatio: '5 / 2', background: '#0d1320' }}
      >
        <img src={deploySimImg} alt="" className="absolute inset-0 h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.04]" />
        <span className="absolute left-2.5 top-2.5 z-10 rounded-full bg-amber-400 px-2.5 py-0.5 text-[10px] font-extrabold tracking-wide text-[#3a2600] shadow-md ring-1 ring-amber-200/50">
          {t('home.deployBadge')}
        </span>
        <div className="relative z-10 flex w-full items-center gap-2.5 bg-gradient-to-t from-black/90 via-black/45 to-transparent p-3.5 pt-7">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-black/55 text-amber-400 ring-1 ring-white/15">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.9">
              <path d="M4 20V5M4 5l9 2.5L4 10" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M14 20v-9M14 11l6 1.6-6 1.9" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </span>
          <h3 className="text-[17px] font-bold text-white drop-shadow">{t('home.deploy')}</h3>
          <span className="ml-auto flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-black/40 text-white ring-1 ring-white/20 transition-all group-hover:translate-x-0.5 group-hover:bg-white/25">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4"><path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </span>
        </div>
      </button>

      {/* KvK Castle Battle — strategy page; no art yet, so an accent gradient + picture hint */}
      <button
        onClick={onKvkCastle}
        className="popin group relative mt-3 flex w-full cursor-pointer items-end overflow-hidden rounded-2xl border border-white/10 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-rose-400/50 hover:shadow-lg hover:shadow-black/30 active:scale-[0.98]"
        style={{
          animationDelay: '120ms',
          aspectRatio: '5 / 2',
          background: `radial-gradient(110% 130% at 84% 0%, ${KVK_ACCENT}55, rgba(11,18,32,0) 60%), linear-gradient(160deg, #1a2232, #0d1320)`,
        }}
      >
        <ImgHint />
        <span className="absolute left-2.5 top-2.5 z-10 rounded-full px-2.5 py-0.5 text-[10px] font-extrabold tracking-wide text-white shadow-md ring-1 ring-rose-200/40" style={{ background: KVK_ACCENT }}>
          {t('home.kvkCastleBadge')}
        </span>
        <div className="relative z-10 flex w-full items-center gap-2.5 bg-gradient-to-t from-black/80 via-black/35 to-transparent p-3.5 pt-7">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-black/55 ring-1 ring-white/15" style={{ color: KVK_ACCENT }}>
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.9" aria-hidden="true">
              <path d="M4 21V9h3V6h2v3h2V4h2v5h2V6h2v3h3v12z" strokeLinejoin="round" />
              <path d="M10 21v-4a2 2 0 0 1 4 0v4" strokeLinejoin="round" />
            </svg>
          </span>
          <h3 className="text-[17px] font-bold text-white drop-shadow">{t('home.kvkCastle')}</h3>
          <span className="ml-auto flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-black/40 text-white ring-1 ring-white/20 transition-all group-hover:translate-x-0.5 group-hover:bg-white/25">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4"><path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </span>
        </div>
      </button>

      <p className="popin mb-2.5 mt-6 px-1 text-[12px] font-medium text-slate-400" style={{ animationDelay: '140ms' }}>
        {t('home.otherEvents')}
      </p>

      {/* Other events — vertical list of banners (5:2), about half the hero's height */}
      <div className="space-y-3">
        {ordered.map((e, i) => {
          const img = EVENT_IMG[e.id]
          const st = status(e)
          // a schedule, when present, decides the labels; otherwise the manual flags do
          const isHot = st ? st.live : !!e.hot
          const until = st && !st.live ? st.startMs - now : null
          const isSoon = st ? until !== null && until <= SOON_WINDOW_MS : !!e.soon
          return (
          <button
            key={e.id}
            onClick={() => onOpenEvent(e.id)}
            className="popin group relative flex w-full cursor-pointer items-end overflow-hidden rounded-2xl border border-white/10 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-white/25 hover:shadow-lg hover:shadow-black/30 active:scale-[0.98]"
            style={{
              animationDelay: `${190 + i * 60}ms`,
              aspectRatio: '5 / 2',
              background: img ? '#0d1320' : `radial-gradient(110% 130% at 84% 0%, ${e.accent}42, rgba(11,18,32,0) 60%), linear-gradient(160deg, #1a2232, #0d1320)`,
            }}
          >
            {img ? (
              <img src={img} alt="" className="absolute inset-0 h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.04]" />
            ) : (
              <ImgHint />
            )}
            {isHot && (
              <span className="absolute left-2.5 top-2.5 z-10 rounded-full bg-red-500 px-2 py-0.5 text-[10px] font-extrabold tracking-wide text-white shadow-md ring-1 ring-red-300/50">
                {t('home.hot')}
              </span>
            )}
            <span className="absolute right-2.5 top-2.5 z-10">
              {isSoon ? (
                <span className="flex items-center gap-1 rounded-full bg-sky-500 px-2 py-0.5 text-[9px] font-extrabold tracking-wide text-white shadow-md ring-1 ring-sky-300/50">
                  {t('home.comingSoon')}
                  {until !== null && <span className="rounded bg-black/25 px-1">{countdownLabel(until, lang)}</span>}
                </span>
              ) : e.ready ? (
                <span className="rounded-full px-2 py-0.5 text-[9px] font-bold shadow" style={{ background: e.accent, color: '#1a1200' }}>{t('home.ready')}</span>
              ) : (
                <span className="rounded-full bg-black/50 px-2 py-0.5 text-[9px] font-semibold text-amber-100 ring-1 ring-white/10">{t('events.soon')}</span>
              )}
            </span>
            <div className="relative z-10 flex w-full items-center gap-2.5 bg-gradient-to-t from-black/90 via-black/45 to-transparent p-3.5 pt-7">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-black/55 ring-1 ring-white/15" style={{ color: e.accent }}>
                {EVENT_ICON[e.id]}
              </span>
              <span className="text-[15px] font-bold text-white" style={{ textShadow: '0 1px 4px rgba(0,0,0,0.8)' }}>
                {t(`events.${e.id}`)}
              </span>
              <span className="ml-auto flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-black/40 text-white ring-1 ring-white/20 transition-all group-hover:translate-x-0.5 group-hover:bg-white/25">
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4"><path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" /></svg>
              </span>
            </div>
          </button>
          )
        })}
      </div>
    </div>
  )
}
