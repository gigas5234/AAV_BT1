import { useState } from 'react'
import { FORMATIONS, HERO_NAME, KVK_HERO_IMAGE, effectText, kvkCastleContent, type KvkContent, type KvkSection, type Side } from '../data/kvkCastle'
import { cardImg, type HeroClass } from '../data/simHeroes'
import { useLang, useT, type Lang } from '../i18n'
import { CLASSES, CLASS_COLOR, ClassIcon } from './DeployDialogs'

export const KVK_ACCENT = '#f43f5e'
/** Attack = red, defense = blue — the one thing to tell apart at a glance. */
const SIDE_COLOR: Record<Side, string> = { attack: '#ef4444', defense: '#3b82f6' }

const heroName = (id: string, lang: Lang) => HERO_NAME[id]?.[lang] ?? id

/** Hero portrait: card art when we have it, otherwise the class-coloured initial. */
function Portrait({ id, cls, lang, className }: { id: string; cls?: HeroClass; lang: Lang; className: string }) {
  const img = cardImg(id)
  const color = cls ? CLASS_COLOR[cls] : '#94a3b8'
  return img ? (
    <img src={img} alt="" className={`${className} object-cover object-top`} />
  ) : (
    <span className={`${className} flex items-center justify-center text-[18px] font-black`} style={{ background: `${color}2e`, color }}>
      {heroName(id, lang).slice(0, 1)}
    </span>
  )
}

function Block({ title, color, children }: { title: string; color: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-3.5">
      <h4 className="mb-2.5 flex items-center gap-2 text-[13.5px] font-bold text-white">
        <span className="h-3.5 w-1 rounded-full" style={{ background: color }} />
        {title}
      </h4>
      {children}
    </section>
  )
}

function SidePanel({ side, c, lang }: { side: Side; c: KvkContent; lang: Lang }) {
  const f = FORMATIONS[side]
  const s = c.side[side]
  const color = SIDE_COLOR[side]
  // the 4 joiner skill slots, in order (e.g. Chenko, Chenko, Amane, Amane)
  const slots = f.joiners.flatMap((j) => Array.from({ length: j.count }, () => j.hero))
  return (
    <div className="space-y-3">
      {/* side header */}
      <div className="flex items-center gap-3 rounded-2xl border-2 px-4 py-3" style={{ borderColor: `${color}99`, background: `linear-gradient(135deg, ${color}33, ${color}0d)` }}>
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-white" style={{ background: color }}>
          {side === 'attack' ? (
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M14.5 3H20v5.5l-9 9-2 .5.5-2zM6 15l3 3M4.5 17.5 3 21l3.5-1.5z" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          ) : (
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z" strokeLinejoin="round" />
            </svg>
          )}
        </span>
        <div className="min-w-0">
          <h3 className="text-[18px] font-extrabold leading-tight text-white">{s.title}</h3>
          <p className="text-[11.5px] font-medium" style={{ color }}>{s.sub}</p>
        </div>
      </div>

      {/* leader: one hero per class */}
      <Block title={s.leaderTitle} color={color}>
        <div className="grid grid-cols-3 gap-2">
          {f.leader.map((l) => (
            <div key={l.cls} className="overflow-hidden rounded-xl border border-white/10 bg-black/20">
              <div className="flex items-center justify-center gap-1 py-1 text-[11px] font-bold" style={{ background: `${CLASS_COLOR[l.cls]}26`, color: CLASS_COLOR[l.cls] }}>
                <ClassIcon cls={l.cls} className="h-3.5 w-3.5" />
                {c.cls[l.cls]}
              </div>
              <Portrait id={l.hero} cls={l.cls} lang={lang} className="block aspect-[4/5] w-full" />
              <p className="truncate px-1 py-1.5 text-center text-[13px] font-bold text-white">{heroName(l.hero, lang)}</p>
            </div>
          ))}
        </div>
        {s.leaderNote && (
          <p className="mt-2.5 rounded-xl px-3 py-2 text-[12.5px] font-semibold leading-relaxed" style={{ background: `${color}1f`, color: '#fff' }}>
            {s.leaderNote}
          </p>
        )}
      </Block>

      {/* joiners: who, how many, what the skill does */}
      <Block title={s.joinerTitle} color={color}>
        <div className="mb-3 grid grid-cols-4 gap-1.5">
          {slots.map((h, i) => (
            <div key={i} className="relative overflow-hidden rounded-lg border" style={{ borderColor: `${color}66` }}>
              <Portrait id={h} lang={lang} className="block aspect-square w-full" />
              <span className="absolute left-1 top-1 rounded bg-black/70 px-1 font-mono text-[9.5px] font-bold text-white">{i + 1}</span>
              <span className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-black/90 to-transparent px-1 pb-0.5 pt-3 text-center text-[10.5px] font-bold text-white">{heroName(h, lang)}</span>
            </div>
          ))}
        </div>
        <div className="divide-y divide-white/5 overflow-hidden rounded-xl border border-white/10">
          {f.joiners.map((j) => (
            <div key={j.hero} className="flex items-center gap-2.5 px-3 py-2">
              <span className="min-w-0 flex-1 truncate text-[14px] font-bold text-white">{heroName(j.hero, lang)}</span>
              <span className="shrink-0 rounded-md px-1.5 py-0.5 font-mono text-[12px] font-bold text-white" style={{ background: color }}>
                {c.people(j.count)}
              </span>
              <span className="flex shrink-0 flex-col items-end gap-0.5">
                {j.effects.map((e) => (
                  <span key={e.stat} className={`text-[12px] font-semibold ${e.pct < 0 ? 'text-sky-300' : 'text-emerald-300'}`}>
                    {effectText(c, e)}
                  </span>
                ))}
              </span>
            </div>
          ))}
        </div>
        <p className="mt-2 text-[11.5px] leading-relaxed text-slate-400">{s.joinerNote}</p>
      </Block>

      {/* troop ratio */}
      <Block title={s.ratioTitle} color={color}>
        <p className="text-center font-mono text-[28px] font-extrabold tracking-tight text-white">{f.ratio.join(' / ')}</p>
        <div className="mt-2 flex h-3 overflow-hidden rounded-full bg-white/10">
          {CLASSES.map((cls, i) => (f.ratio[i] ? <span key={cls} style={{ width: `${f.ratio[i]}%`, background: CLASS_COLOR[cls] }} /> : null))}
        </div>
        <div className="mt-2.5 grid grid-cols-3 gap-1.5">
          {CLASSES.map((cls, i) => (
            <div key={cls} className={`rounded-lg px-2 py-1.5 text-center ${f.ratio[i] ? 'bg-white/[0.05]' : 'bg-white/[0.02] opacity-50'}`}>
              <p className="flex items-center justify-center gap-1 text-[11px] font-semibold" style={{ color: CLASS_COLOR[cls] }}>
                <ClassIcon cls={cls} className="h-3 w-3" />
                {c.cls[cls]}
              </p>
              <p className="font-mono text-[15px] font-bold text-white">{f.ratio[i]}%</p>
            </div>
          ))}
        </div>
        <p className="mt-2 text-[11.5px] leading-relaxed text-slate-400">{s.ratioNote}</p>
      </Block>

      {/* key rules for this side */}
      <ul className="space-y-1.5 rounded-2xl border-2 px-4 py-3" style={{ borderColor: `${color}80`, background: `${color}14` }}>
        {s.tips.map((tip, i) => (
          <li key={i} className="flex gap-2 text-[13px] font-medium leading-relaxed text-white">
            <span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: color }} />
            {tip}
          </li>
        ))}
      </ul>
    </div>
  )
}

function Section({ s, n }: { s: KvkSection; n: number }) {
  const t = useT()
  const empty = !s.body && !s.points.length && !s.note && !s.warn && !s.image
  return (
    <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <h3 className="flex items-center gap-2 text-[15px] font-bold text-white">
        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg text-[12px] font-bold" style={{ background: `${KVK_ACCENT}22`, color: KVK_ACCENT }}>
          {n + 1}
        </span>
        {s.title}
      </h3>
      {s.image && <img src={s.image} alt={s.imageAlt ?? s.title} className="mt-3 w-full rounded-xl border border-white/10" />}
      {s.body && <p className="mt-2 whitespace-pre-line text-[13px] leading-relaxed text-slate-300">{s.body}</p>}
      {s.points.length > 0 && (
        <ul className="mt-2 space-y-1.5">
          {s.points.map((p, i) => (
            <li key={i} className="flex gap-2 text-[13px] leading-relaxed text-slate-200">
              <span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: KVK_ACCENT }} />
              <span className="whitespace-pre-line">{p}</span>
            </li>
          ))}
        </ul>
      )}
      {s.note && <p className="mt-3 rounded-xl border-2 border-amber-300 bg-amber-400 px-3 py-2 text-[13px] font-semibold leading-relaxed text-[#3a2600]">{s.note}</p>}
      {s.warn && <p className="mt-3 rounded-xl border-2 border-red-500 bg-red-500/[0.1] px-3 py-2 text-[13px] font-medium leading-relaxed text-red-50">{s.warn}</p>}
      {empty && <p className="mt-2 text-[12px] text-slate-500">{t('kvk.writing')}</p>}
    </section>
  )
}

/** KvK Castle Battle — attack rally / defense garrison formations. Content: src/data/kvkCastle.ts. */
export default function KvkCastle() {
  const t = useT()
  const lang = useLang()
  const c = kvkCastleContent(lang)
  const [side, setSide] = useState<Side>('attack')
  return (
    <div className="pb-24">
      <div className="px-4 pt-5">
        <span className="rounded-full px-2.5 py-0.5 text-[10px] font-extrabold tracking-wide text-white" style={{ background: KVK_ACCENT }}>
          {t('home.kvkCastleBadge')}
        </span>
        <h2 className="mt-2 text-xl font-bold text-white">{c.title}</h2>
        <p className="mt-1 text-[13px] leading-relaxed text-slate-300">{c.intro}</p>
        {KVK_HERO_IMAGE && <img src={KVK_HERO_IMAGE} alt={c.title} className="mt-3 w-full rounded-2xl border border-white/10" />}
      </div>

      {/* attack / defense switch — stays on top while scrolling */}
      <div className="sticky top-0 z-20 bg-[#0b1220]/95 px-4 pb-2.5 pt-3 backdrop-blur">
        <div className="grid grid-cols-2 gap-1.5 rounded-2xl border border-white/10 bg-white/[0.04] p-1.5" role="tablist">
          {(['attack', 'defense'] as Side[]).map((k) => {
            const on = side === k
            return (
              <button
                key={k}
                role="tab"
                aria-selected={on}
                onClick={() => setSide(k)}
                className={`rounded-xl py-2.5 text-[14px] font-bold transition-all active:scale-[0.97] ${on ? 'text-white shadow-lg' : 'text-slate-400'}`}
                style={on ? { background: SIDE_COLOR[k], boxShadow: `0 6px 18px -8px ${SIDE_COLOR[k]}` } : undefined}
              >
                {c.side[k].tab}
              </button>
            )
          })}
        </div>
      </div>

      <div key={side} className="tabfade space-y-3 px-4 pt-1">
        <SidePanel side={side} c={c} lang={lang} />
        {c.sections.map((s, i) => (
          <Section key={s.id} s={s} n={i} />
        ))}
      </div>
    </div>
  )
}
