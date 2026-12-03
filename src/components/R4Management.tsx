import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { translate, useLang, useT, type Lang } from '../i18n'
import {
  LEGION_IDS,
  MESSAGE_GROUPS,
  activeDuties,
  activeMembers,
  addDuty,
  addMember,
  addNote,
  deleteNote,
  addMessage,
  deleteMessage,
  duplicateMessage,
  messageText,
  messageTiming,
  messageTitle,
  updateMessageText,
  messagesForDuty,
  messagesIn,
  moveMessage,
  updateMessage,
  changeCount,
  cleanNickname,
  codeTaken,
  copyText,
  deactivateMember,
  dutyStatus,
  itemsOf,
  kpis,
  loc,
  mainOf,
  maxSubsOf,
  moveDuty,
  nicknameTaken,
  reactivateMember,
  renameMember,
  roleIn,
  setDutyActive,
  setMain,
  setSubs,
  sortWorkloads,
  subsOf,
  toggleSub,
  tracksOf,
  updateDuty,
  workloadOf,
  workloads,
  type AlertMessage,
  type DutyDraft,
  type DutyNote,
  type MessageDraft,
  type MessageGroup,
  type DutyStatus,
  type EventDuty,
  type LocalizedText,
  type R4Data,
  type R4Member,
  type Role,
  type TrackId,
  type WorkloadSort,
} from '../data/r4'
import { AuthError, ConflictError, r4Repo, type StorageKind } from '../data/r4Store'

const ACCENT = '#f5b301'
type View = 'event' | 'r4' | 'msg'
type Filter = 'all' | 'unassigned' | 'assigned'
type PickTarget = { dutyId: string; track: TrackId; role: Role }

// ── look ─────────────────────────────────────────────────────────────────────
const ROLE_STYLE: Record<
  Role,
  {
    text: string
    soft: string
    filled: string
    bar: string
    chip: string
    dot: string
  }
> = {
  main: {
    text: 'text-amber-300',
    soft: 'text-amber-300/90',
    filled: 'bg-amber-400/[0.08] ring-1 ring-amber-400/40',
    bar: 'bg-amber-400',
    chip: 'bg-amber-400/15 text-amber-100',
    dot: '#f5b301',
  },
  sub: {
    text: 'text-sky-300',
    soft: 'text-sky-300/90',
    filled: 'bg-sky-400/[0.08] ring-1 ring-sky-400/40',
    bar: 'bg-sky-400',
    chip: 'bg-sky-400/15 text-sky-100',
    dot: '#38bdf8',
  },
}
const STATUS_BAR: Record<DutyStatus, string> = {
  assigned: 'bg-emerald-400/70',
  partial: 'bg-sky-400',
  unassigned: 'bg-amber-400',
}

const AVATAR_HUES = ['#f59e0b', '#38bdf8', '#a78bfa', '#34d399', '#fb7185', '#f97316', '#22d3ee', '#e879f9', '#a3e635', '#facc15']
function hueOf(name: string) {
  let h = 0
  for (const ch of name) h = (h * 31 + ch.codePointAt(0)!) >>> 0
  return AVATAR_HUES[h % AVATAR_HUES.length]
}

function Avatar({ name, size = 'sm' }: { name: string; size?: 'xs' | 'sm' | 'md' }) {
  const c = hueOf(name)
  const dim = size === 'xs' ? 'h-5 w-5 text-[10px]' : size === 'sm' ? 'h-7 w-7 text-[12px]' : 'h-9 w-9 text-[14px]'
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center rounded-full font-bold ${dim}`}
      style={{
        background: `${c}26`,
        color: c,
        boxShadow: `inset 0 0 0 1px ${c}55`,
      }}
    >
      {(Array.from(name)[0] ?? '?').toUpperCase()}
    </span>
  )
}

const btn = 'rounded-xl px-3 py-2 text-[13px] font-semibold transition-colors active:scale-[0.97] disabled:opacity-40'
const btnGhost = `${btn} border border-white/15 bg-white/[0.05] text-slate-200 hover:bg-white/10`
const btnGold = `${btn} bg-amber-400 text-[#3a2600] shadow-md shadow-amber-500/20 hover:brightness-105`
const field = 'w-full rounded-xl border border-white/15 bg-[#0e1526] px-3 py-2 text-[14px] text-white placeholder:text-slate-500 focus:border-amber-400/70 focus:outline-none'

const Chevron = ({ dir = 'down', className = 'h-4 w-4' }: { dir?: 'down' | 'right'; className?: string }) => (
  <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
    <path d={dir === 'down' ? 'M7 10l5 5 5-5' : 'M9 6l6 6-6 6'} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
)
const Plus = ({ className = 'h-3.5 w-3.5' }: { className?: string }) => (
  <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="2.6" aria-hidden="true">
    <path d="M12 5v14M5 12h14" strokeLinecap="round" />
  </svg>
)

/** Open sheets, newest last — Escape closes only the top one. */
const sheetStack: symbol[] = []

function Sheet({ title, head, onClose, children, footer }: { title: string; head?: ReactNode; onClose: () => void; children: ReactNode; footer?: ReactNode }) {
  const close = useRef(onClose)
  close.current = onClose
  useEffect(() => {
    const me = Symbol('sheet')
    sheetStack.push(me)
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && sheetStack[sheetStack.length - 1] === me && close.current()
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      sheetStack.splice(sheetStack.indexOf(me), 1)
    }
  }, [])
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center sm:px-4" onClick={onClose} role="dialog" aria-modal="true" aria-label={title}>
      <div className="absolute inset-0 bg-black/70" />
      <div
        className="popin relative flex max-h-[88dvh] w-full max-w-[440px] flex-col overflow-hidden rounded-t-3xl border border-white/15 bg-[#141d31] shadow-2xl shadow-black/60 sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mx-auto mt-2 h-1 w-10 rounded-full bg-white/20 sm:hidden" aria-hidden="true" />
        <div className="flex items-center justify-between gap-3 border-b border-white/10 px-4 py-3">
          {head ?? <h3 className="min-w-0 truncate text-[15px] font-bold text-white">{title}</h3>}
          <button onClick={onClose} aria-label="close" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/10 text-slate-300 active:scale-90">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4">
              <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
            </svg>
          </button>
        </div>
        <div className="scroll-dark flex-1 overflow-y-auto p-4">{children}</div>
        {footer && <div className="border-t border-white/10 p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">{footer}</div>}
      </div>
    </div>
  )
}

function StatusPill({ status }: { status: DutyStatus }) {
  const t = useT()
  if (status === 'assigned')
    return (
      <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-300 ring-1 ring-emerald-400/30">
        <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="3" aria-hidden="true">
          <path d="M5 12.5l4.5 4.5L19 7.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        {t('r4.status.assigned')}
      </span>
    )
  if (status === 'partial')
    return (
      <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-sky-500/15 px-2 py-0.5 text-[11px] font-semibold text-sky-200 ring-1 ring-sky-400/35">
        <svg viewBox="0 0 24 24" className="h-3 w-3" aria-hidden="true">
          <circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" strokeWidth="2.6" />
          <path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor" />
        </svg>
        {t('r4.status.partial')}
      </span>
    )
  return (
    <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-400/15 px-2 py-0.5 text-[11px] font-bold text-amber-300 ring-1 ring-amber-400/40">
      <svg viewBox="0 0 24 24" className="h-3 w-3" fill="currentColor" aria-hidden="true">
        <path d="M12 2 1 21h22z" />
        <path d="M12 9v5M12 17v.01" stroke="#3a2600" strokeWidth="2" strokeLinecap="round" />
      </svg>
      {t('r4.status.unassigned')}
    </span>
  )
}

function CodeBadge({ code, muted, small }: { code: string; muted?: boolean; small?: boolean }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-md font-extrabold tracking-wide ${
        small ? 'h-[22px] min-w-[34px] px-1.5 text-[11px]' : 'h-8 min-w-[46px] rounded-lg px-2 text-[12px]'
      }`}
      style={
        muted
          ? { background: 'rgba(255,255,255,0.06)', color: '#94a3b8' }
          : {
              background: `${ACCENT}1f`,
              color: ACCENT,
              boxShadow: `inset 0 0 0 1px ${ACCENT}40`,
            }
      }
    >
      {code}
    </span>
  )
}

function CycleIcon({ className = 'h-3.5 w-3.5' }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={`${className} shrink-0`} fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
      <path d="M20 12a8 8 0 1 1-2.3-5.6M20 4v4.5h-4.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function LoadLine({ main, sub }: { main: number; sub: number }) {
  const t = useT()
  const items: [Role, number][] = [
    ['main', main],
    ['sub', sub],
  ]
  return (
    <span className="flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-[11.5px] text-slate-400">
      {items.map(([r, n]) => (
        <span key={r} className={`inline-flex items-center gap-1 ${n ? '' : 'opacity-50'}`}>
          <span className="h-1.5 w-1.5 rounded-full" style={{ background: ROLE_STYLE[r].dot }} aria-hidden="true" />
          {t(`r4.role.${r}`)} <b className="font-mono font-semibold text-slate-200">{n}</b>
        </span>
      ))}
    </span>
  )
}

async function writeClipboard(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    try {
      const ta = document.createElement('textarea')
      ta.value = text
      ta.style.position = 'fixed'
      ta.style.opacity = '0'
      document.body.appendChild(ta)
      ta.select()
      const ok = document.execCommand('copy')
      document.body.removeChild(ta)
      return ok
    } catch {
      return false
    }
  }
}

const trackKey = (track: TrackId) => (track === 'all' ? '' : `r4.track.${track}`)

// ── page ─────────────────────────────────────────────────────────────────────
export default function R4Management({ onDirtyChange }: { onDirtyChange?: (dirty: boolean) => void }) {
  const t = useT()
  const lang = useLang()

  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  const [saved, setSaved] = useState<R4Data | null>(null)
  /** true = this browser holds a valid R4 session (the server said so) */
  const [canEdit, setCanEdit] = useState(false)
  const [storage, setStorage] = useState<StorageKind>('offline')
  const [pinFor, setPinFor] = useState<null | 'edit' | 'save'>(null)
  const [draft, setDraft] = useState<R4Data | null>(null)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<null | 'fail' | 'conflict' | 'auth'>(null)
  const [flash, setFlash] = useState<string | null>(null)

  const [view, setView] = useState<View>('event')
  const [filter, setFilter] = useState<Filter>('all')
  const [q, setQ] = useState('')
  const [sort, setSort] = useState<WorkloadSort>('name')

  const [openDuty, setOpenDuty] = useState<string | null>(null)
  const [rosterOpen, setRosterOpen] = useState(false)
  const [dutyForm, setDutyForm] = useState<null | { id?: string }>(null)
  const [picker, setPicker] = useState<PickTarget | null>(null)
  const [msgGroup, setMsgGroup] = useState<MessageGroup | 'all'>('all')
  const [msgForm, setMsgForm] = useState<null | { id?: string }>(null)
  const [confirm, setConfirm] = useState<null | {
    text: string
    items?: string[]
    onOk: () => void
  }>(null)

  const load = () => {
    setStatus('loading')
    r4Repo
      .load()
      .then(({ data, canEdit, storage }) => {
        setSaved(data)
        setCanEdit(canEdit)
        setStorage(storage)
        setStatus('ready')
      })
      .catch(() => setStatus('error'))
  }
  useEffect(load, [])

  const editing = draft !== null
  const data = draft ?? saved
  const changes = saved && draft ? changeCount(saved, draft) : 0
  const dirty = changes > 0

  useEffect(() => onDirtyChange?.(dirty), [dirty, onDirtyChange])
  useEffect(() => {
    if (!dirty) return
    const h = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = ''
    }
    window.addEventListener('beforeunload', h)
    return () => window.removeEventListener('beforeunload', h)
  }, [dirty])

  useEffect(() => {
    if (!flash) return
    const id = setTimeout(() => setFlash(null), 1800)
    return () => clearTimeout(id)
  }, [flash])

  if (status === 'loading' || !data)
    return (
      <div className="px-4 pt-10 text-center text-[13px] text-slate-400" role="status">
        {status === 'error' ? (
          <>
            <p className="text-red-300">{t('r4.loadFail')}</p>
            <button onClick={load} className={`${btnGhost} mt-3`}>
              {t('r4.retry')}
            </button>
          </>
        ) : (
          t('r4.loading')
        )}
      </div>
    )

  const k = kpis(data)
  const duties = activeDuties(data)
  const members = activeMembers(data)
  const edit = (fn: (d: R4Data) => R4Data) => setDraft((d) => (d ? fn(d) : d))
  const where = (duty: EventDuty, track: TrackId) => (track === 'all' ? duty.code : `${duty.code} · ${t(trackKey(track))}`)

  /** The server has somewhere to save → offer 편집 (PIN-gated). */
  const writable = storage === 'file' || storage === 'github'
  const startEdit = () => {
    setDraft(saved)
    setSaveError(null)
  }
  /** 편집: PIN first unless this browser already holds a session. */
  const requestEdit = () => (canEdit ? startEdit() : setPinFor('edit'))
  const afterLogin = async () => {
    const why = pinFor
    setPinFor(null)
    setCanEdit(true)
    if (why === 'save') return void save() // session ran out mid-edit: keep the draft, just save it
    // refetch: the signed-in copy includes staff notes, which the public copy leaves out
    try {
      const r = await r4Repo.load()
      setSaved(r.data)
      setStorage(r.storage)
      setCanEdit(r.canEdit)
      if (r.canEdit) {
        setDraft(r.data)
        setSaveError(null)
      }
    } catch {
      setFlash(t('r4.loadFail'))
    }
  }
  const lock = async () => {
    await r4Repo.logout()
    setCanEdit(false)
    setFlash(t('r4.locked'))
    load() // drop the staff-only copy from memory
  }
  const cancelEdit = () => {
    if (dirty && !window.confirm(t('r4.leave'))) return
    setDraft(null)
    setSaveError(null)
  }
  const save = async () => {
    if (!draft) return
    setSaving(true)
    setSaveError(null)
    try {
      const next = await r4Repo.save(draft)
      setSaved(next)
      setDraft(null)
      setFlash(t('r4.saved'))
    } catch (e) {
      if (e instanceof AuthError) setCanEdit(false)
      setSaveError(e instanceof ConflictError ? 'conflict' : e instanceof AuthError ? 'auth' : 'fail')
    } finally {
      setSaving(false)
    }
  }
  const loadLatest = () => {
    setDraft(null)
    setSaveError(null)
    load()
  }

  // ── filtering ──
  const needle = q.trim().toLocaleLowerCase()
  const matches = (d: EventDuty) => {
    const st = dutyStatus(data, d)
    if (filter === 'assigned' && st !== 'assigned') return false
    if (filter === 'unassigned' && st === 'assigned') return false
    if (!needle) return true
    const people = tracksOf(d).flatMap((tr) => [mainOf(data, d.id, tr), ...subsOf(data, d.id, tr)])
    const hay = [d.code, d.name.en, d.name.ko, d.name.es, d.detail?.en, d.detail?.ko, d.detail?.es, ...people.map((p) => p?.nickname)]
    return hay.some((h) => h?.toLocaleLowerCase().includes(needle))
  }
  const shown = duties.filter(matches)

  const copy = async (l: Lang) => {
    if (!saved) return
    const ok = await writeClipboard(copyText(saved, l))
    setFlash(ok ? t('r4.copied') : t('r4.copyFail'))
  }
  const copyMessage = async (text: string, example?: boolean) => {
    const ok = await writeClipboard(text)
    setFlash(ok ? t(example ? 'r4.msg.copiedExample' : 'r4.msg.copied') : t('r4.copyFail'))
  }
  const copyLink = async () => {
    const ok = await writeClipboard(`${location.origin}/management`)
    setFlash(ok ? t('r4.copied') : t('r4.copyFail'))
  }

  const updated = saved?.updatedAt
    ? new Date(saved.updatedAt).toLocaleString(lang === 'ko' ? 'ko-KR' : lang === 'es' ? 'es-ES' : 'en-US', { dateStyle: 'medium', timeStyle: 'short' })
    : null

  const sheetDuty = openDuty ? data.duties.find((d) => d.id === openDuty && d.isActive) : undefined
  const pickDuty = picker ? data.duties.find((d) => d.id === picker.dutyId) : undefined
  const sheetIndex = sheetDuty ? duties.findIndex((d) => d.id === sheetDuty.id) : -1

  return (
    <div className={`px-4 pt-5 ${editing ? 'pb-0' : 'pb-8'}`}>
      {/* header */}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="flex items-center gap-1.5 text-xl font-bold text-white">
            <span className="text-amber-300" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-5 w-5">
                <circle cx="9" cy="8" r="3.2" />
                <path d="M3.5 19c.6-3.2 2.8-5 5.5-5s4.9 1.8 5.5 5" strokeLinecap="round" />
                <path d="M15.5 5.2a3 3 0 0 1 0 5.6M17.5 14.3c1.7.6 2.8 2.2 3 4.7" strokeLinecap="round" />
              </svg>
            </span>
            {t('r4.headline')}
          </h1>
          <p className="mt-0.5 text-[13px] text-slate-400">{t('r4.sub')}</p>
        </div>
        {writable && !editing && (
          <div className="flex shrink-0 gap-1.5">
            {canEdit && (
              <button onClick={lock} aria-label={t('r4.lock')} title={t('r4.lock')} className={`${btnGhost} flex items-center px-2.5`}>
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                  <rect x="5" y="11" width="14" height="9" rx="2" />
                  <path d="M8 11V8a4 4 0 0 1 8 0v3" strokeLinecap="round" />
                </svg>
              </button>
            )}
            <button onClick={requestEdit} className={`${btnGold} flex shrink-0 items-center gap-1.5`}>
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <path d="M4 20h4L19 9l-4-4L4 16z" strokeLinejoin="round" />
              </svg>
              {t('r4.edit')}
            </button>
          </div>
        )}
      </div>

      {/* where the data lives — never pretend a local copy is shared */}
      {storage !== 'github' && (
        <p className="mt-3 flex items-start gap-2 rounded-xl border border-sky-400/25 bg-sky-500/[0.08] px-3 py-2 text-[11.5px] leading-relaxed text-sky-100/90">
          <svg viewBox="0 0 24 24" className="mt-px h-3.5 w-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 8v.01M11 11.5h1V16h1" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          {t(storage === 'file' ? 'r4.storage.file' : storage === 'none' ? 'r4.storage.none' : 'r4.storage.off')}
        </p>
      )}

      {/* summary — one compact card */}
      <div className="mt-3 rounded-2xl border border-white/10 bg-white/[0.04] px-3.5 py-3">
        <div className="flex items-end justify-between gap-3">
          <div>
            <p className="text-[11.5px] text-slate-400">{t('r4.progress')}</p>
            <p className="mt-0.5 leading-none">
              <span className="text-[26px] font-bold text-white">{k.assigned}</span>
              <span className="text-[15px] font-semibold text-slate-500">/{k.total}</span>
              <span className="ml-1.5 font-mono text-[12px] font-semibold text-amber-300">{k.pct}%</span>
            </p>
          </div>
          <div className="flex gap-1.5 text-center">
            <div className="rounded-lg bg-amber-400/10 px-2.5 py-1.5">
              <p className={`text-[15px] font-bold leading-none ${k.unassigned ? 'text-amber-300' : 'text-slate-300'}`}>{k.unassigned}</p>
              <p className="mt-1 text-[10px] text-slate-400">{t('r4.kpi.unassigned')}</p>
            </div>
          </div>
        </div>
        <div
          className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-white/10"
          role="progressbar"
          aria-valuenow={k.pct}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={t('r4.progress')}
        >
          <div className="h-full rounded-full bg-gradient-to-r from-amber-500 to-amber-300 transition-all duration-300" style={{ width: `${k.pct}%` }} />
        </div>

        {/* R4 at a glance — tap for the R4 view */}
        <button onClick={() => setView('r4')} className="group mt-3 block w-full border-t border-white/[0.07] pt-2.5 text-left">
          <span className="flex items-center gap-1.5 text-[11.5px] text-slate-400">
            {t('r4.kpi.r4')} <b className="font-mono font-semibold text-slate-200">{members.length}</b>
            <span className="ml-auto flex items-center gap-2.5 text-[10.5px]">
              <span className="inline-flex items-center gap-1">
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: ROLE_STYLE.main.dot }} aria-hidden="true" />
                {t('r4.role.main')}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: ROLE_STYLE.sub.dot }} aria-hidden="true" />
                {t('r4.role.sub')}
              </span>
              <Chevron dir="right" className="h-3.5 w-3.5 text-slate-600 group-hover:text-slate-300" />
            </span>
          </span>
          {members.length ? (
            <span className="mt-2 flex flex-wrap gap-1.5">
              {sortWorkloads(workloads(data), 'name').map((w) => (
                <span key={w.member.id} className="inline-flex max-w-full items-center gap-1.5 rounded-full bg-white/[0.06] py-0.5 pl-0.5 pr-2 ring-1 ring-white/[0.08]">
                  <Avatar name={w.member.nickname} size="xs" />
                  <span className="min-w-0 truncate text-[12px] font-semibold text-slate-100">{w.member.nickname}</span>
                  <span className="shrink-0 font-mono text-[10.5px] font-bold">
                    <span className={w.main ? ROLE_STYLE.main.text : 'text-slate-600'}>{w.main}</span>
                    <span className="text-slate-600">/</span>
                    <span className={w.sub ? ROLE_STYLE.sub.text : 'text-slate-600'}>{w.sub}</span>
                  </span>
                </span>
              ))}
            </span>
          ) : (
            <span className="mt-1.5 block text-[12px] text-slate-500">{t('r4.noMembers')}</span>
          )}
        </button>
      </div>

      {editing && (
        <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl border border-amber-400/40 bg-amber-400/10 px-3 py-2 text-[12px] text-amber-100">
          <span className="w-full md:w-auto md:flex-1">{t('r4.editing')}</span>
          <button onClick={() => setRosterOpen(true)} className={`${btnGhost} flex-1 py-1.5 text-[12px] md:flex-none`}>
            {t('r4.roster')} ({members.length})
          </button>
          {view === 'msg' ? (
            <button onClick={() => setMsgForm({})} className={`${btnGhost} flex-1 py-1.5 text-[12px] md:flex-none`}>
              + {t('r4.msg.add')}
            </button>
          ) : (
            <button onClick={() => setDutyForm({})} className={`${btnGhost} flex-1 py-1.5 text-[12px] md:flex-none`}>
              + {t('r4.addDuty')}
            </button>
          )}
        </div>
      )}

      {/* view switch — stays on screen while the list scrolls */}
      <div className="sticky top-0 z-30 -mx-4 mt-3 bg-[#0b1220]/90 px-4 py-2 backdrop-blur">
        <div className="grid grid-cols-3 gap-1 rounded-2xl border border-white/15 bg-white/[0.05] p-1" role="tablist">
          {(['event', 'r4', 'msg'] as View[]).map((v) => (
            <button
              key={v}
              role="tab"
              aria-selected={view === v}
              onClick={() => setView(v)}
              className={`whitespace-nowrap rounded-xl px-1 py-1.5 text-[13px] font-semibold transition-colors ${
                view === v ? 'bg-amber-400 text-[#3a2600] shadow-md shadow-amber-500/25' : 'text-slate-200 active:bg-white/10'
              }`}
            >
              {t(`r4.view.${v}`)}
            </button>
          ))}
        </div>
      </div>

      {view === 'event' ? (
        <div key="event" className="tabfade">
          {/* filter + search */}
          <div className="mt-1 flex flex-col gap-2 md:flex-row md:items-center">
            <div className="flex gap-1.5" role="group" aria-label={t('r4.filter')}>
              {(['all', 'unassigned', 'assigned'] as Filter[]).map((f) => {
                const n = f === 'all' ? k.total : f === 'assigned' ? k.assigned : k.unassigned
                return (
                  <button
                    key={f}
                    onClick={() => setFilter(f)}
                    aria-pressed={filter === f}
                    className={`rounded-full px-3 py-1.5 text-[12px] font-semibold ring-1 transition-colors ${
                      filter === f ? 'bg-white/15 text-white ring-white/30' : 'text-slate-400 ring-white/10 active:bg-white/10'
                    }`}
                  >
                    {t(`r4.filter.${f}`)} <span className="font-mono">{n}</span>
                  </button>
                )
              })}
            </div>
            <label className="relative md:ml-auto md:w-64">
              <span className="sr-only">{t('r4.search')}</span>
              <svg
                viewBox="0 0 24 24"
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                aria-hidden="true"
              >
                <circle cx="11" cy="11" r="6.5" />
                <path d="M16 16l4.5 4.5" strokeLinecap="round" />
              </svg>
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('r4.search')} className={`${field} py-1.5 pl-9 text-[13.5px]`} type="search" />
            </label>
          </div>

          <p className="mt-3 px-1 text-[11px] text-slate-500">{editing ? t('r4.tapToAssign') : t('r4.tapForDetails')}</p>
          {shown.length ? (
            <ul className="mt-1.5 divide-y divide-white/[0.06] overflow-hidden rounded-2xl border border-white/10 bg-white/[0.035]">
              {shown.map((d, i) => (
                <DutyRow key={d.id} duty={d} data={data} lang={lang} index={i} editing={editing} showNotes={editing} onOpen={() => setOpenDuty(d.id)} />
              ))}
            </ul>
          ) : (
            <p className="mt-1.5 rounded-xl border border-dashed border-white/15 px-4 py-6 text-center text-[13px] text-slate-500">{t('r4.noResults')}</p>
          )}

          {editing && <InactiveDuties data={data} lang={lang} onReactivate={(id) => edit((x) => setDutyActive(x, id, true))} />}
        </div>
      ) : view === 'r4' ? (
        <div key="r4" className="tabfade">
          <WorkloadView data={data} sort={sort} onSort={setSort} lang={lang} onOpenDuty={setOpenDuty} />
        </div>
      ) : (
        <div key="msg" className="tabfade">
          <MessagesView
            data={data}
            canEdit={editing}
            group={msgGroup}
            onGroup={setMsgGroup}
            onCopy={copyMessage}
            onAdd={() => setMsgForm({})}
            onEdit={(id) => setMsgForm({ id })}
            onSaveText={(id, text) => edit((x) => updateMessageText(x, id, text))}
            onDuplicate={(id) => edit((x) => duplicateMessage(x, id, translate('en', 'r4.msg.copySuffix')))}
            onMove={(id, dir) => edit((x) => moveMessage(x, id, dir))}
            onDelete={(m) =>
              setConfirm({
                text: t('r4.msg.deleteConfirm', { title: messageTitle(m) }),
                onOk: () => edit((x) => deleteMessage(x, m.id)),
              })
            }
          />
        </div>
      )}

      {/* share */}
      {!editing && view !== 'msg' && (
        <section className="mt-5 rounded-2xl border border-white/10 bg-white/[0.03] p-3">
          <div className="grid grid-cols-2 gap-2 md:flex">
            <button onClick={() => copy(lang)} className={`${btnGold} col-span-2 md:flex-1`}>
              {t('r4.copy')}
            </button>
            {lang !== 'en' && (
              <button onClick={() => copy('en')} className={`${btnGhost} whitespace-nowrap`}>
                {t('r4.copyEn')}
              </button>
            )}
            <button onClick={copyLink} className={`${btnGhost} whitespace-nowrap ${lang === 'en' ? 'col-span-2 md:col-auto' : ''}`}>
              {t('r4.shareLink')}
            </button>
          </div>
          <p className="mt-2 text-[11px] text-slate-500">{t('r4.copyNote')}</p>
          {updated && <p className="mt-1 text-[11px] text-slate-500">{t('r4.updated', { time: updated })}</p>}
        </section>
      )}

      {/* save bar */}
      {editing && (
        <div className="sticky bottom-0 z-40 -mx-2 mt-4 pb-3">
          <div className="rounded-2xl border border-white/15 bg-[#141d31]/95 p-3 shadow-2xl shadow-black/60 backdrop-blur">
            {saveError && (
              <div className="mb-2 rounded-xl border border-red-400/40 bg-red-500/10 px-3 py-2 text-[12px] leading-relaxed text-red-100" role="alert">
                {saveError === 'conflict' ? t('r4.conflict') : saveError === 'auth' ? t('r4.authExpired') : t('r4.saveFail')}
                {saveError === 'conflict' && (
                  <button onClick={loadLatest} className="ml-2 font-bold text-red-200 underline">
                    {t('r4.reload')}
                  </button>
                )}
                {saveError === 'auth' && (
                  <button onClick={() => setPinFor('save')} className="ml-2 font-bold text-red-200 underline">
                    {t('r4.pin.enter')}
                  </button>
                )}
              </div>
            )}
            <div className="flex items-center gap-2">
              <span className={`flex-1 text-[12.5px] ${dirty ? 'font-semibold text-amber-300' : 'text-slate-400'}`}>
                {dirty ? t('r4.changes', { n: changes }) : t('r4.noChanges')}
              </span>
              <button onClick={cancelEdit} disabled={saving} className={btnGhost}>
                {t('r4.cancel')}
              </button>
              <button onClick={save} disabled={!dirty || saving} className={btnGold}>
                {saving ? t('r4.saving') : saveError === 'fail' ? t('r4.retry') : t('r4.save')}
              </button>
            </div>
          </div>
        </div>
      )}

      {flash && (
        <div className="pointer-events-none fixed inset-x-0 top-6 z-[60] flex justify-center" role="status">
          <span className="popin rounded-full bg-black/80 px-4 py-2 text-[13px] font-semibold text-white ring-1 ring-white/20">{flash}</span>
        </div>
      )}

      {pinFor && <PinSheet onClose={() => setPinFor(null)} onSuccess={afterLogin} />}

      {sheetDuty && (
        <DutySheet
          duty={sheetDuty}
          data={data}
          lang={lang}
          editing={editing}
          isFirst={sheetIndex === 0}
          isLast={sheetIndex === duties.length - 1}
          onClose={() => setOpenDuty(null)}
          onPick={(track, role) => (members.length ? setPicker({ dutyId: sheetDuty.id, track, role }) : setRosterOpen(true))}
          onMove={(dir) => edit((x) => moveDuty(x, sheetDuty.id, dir))}
          onEditDuty={() => setDutyForm({ id: sheetDuty.id })}
          onCopyMessage={copyMessage}
          onOpenMessages={() => {
            setOpenDuty(null)
            setMsgGroup('all')
            setView('msg')
          }}
        />
      )}

      {msgForm && draft && (
        <MessageFormSheet
          data={data}
          msgId={msgForm.id}
          lang={lang}
          defaultGroup={msgGroup === 'all' ? 'event' : msgGroup}
          onClose={() => setMsgForm(null)}
          onSubmit={(x) => {
            edit((d) => (msgForm.id ? updateMessage(d, msgForm.id, x) : addMessage(d, x)))
            setMsgForm(null)
          }}
        />
      )}

      {picker && draft && pickDuty && (
        <PersonPicker
          data={draft}
          duty={pickDuty}
          track={picker.track}
          role={picker.role}
          title={t('r4.pick.title', {
            duty: where(pickDuty, picker.track),
            role: t(`r4.role.${picker.role}`),
          })}
          onClose={() => setPicker(null)}
          onSetMain={(id) => {
            edit((x) => setMain(x, picker.dutyId, picker.track, id))
            setPicker(null)
          }}
          onSetOneSub={(id) => {
            edit((x) => setSubs(x, picker.dutyId, picker.track, id ? [id] : []))
            setPicker(null)
          }}
          onToggleSub={(id) => edit((x) => toggleSub(x, picker.dutyId, picker.track, id))}
          onOpenRoster={() => {
            setPicker(null)
            setRosterOpen(true)
          }}
        />
      )}

      {rosterOpen && draft && (
        <RosterSheet
          data={draft}
          onClose={() => setRosterOpen(false)}
          onAdd={(n) => edit((x) => addMember(x, n))}
          onRename={(id, n) => edit((x) => renameMember(x, id, n))}
          onReactivate={(id) => edit((x) => reactivateMember(x, id))}
          onDeactivate={(id) => {
            const m = draft.members.find((x) => x.id === id)!
            const hit = itemsOf(draft, id)
            setConfirm({
              text: hit.length ? t('r4.deactivateR4', { name: m.nickname }) : t('r4.deactivateR4None', { name: m.nickname }),
              items: hit.map((it) => `${where(it.duty, it.track)} · ${loc(it.duty.name, lang)} (${t(`r4.role.${it.role}`)})`),
              onOk: () => edit((x) => deactivateMember(x, id)),
            })
          }}
        />
      )}

      {dutyForm && draft && (
        <DutyFormSheet
          data={draft}
          dutyId={dutyForm.id}
          lang={lang}
          onClose={() => setDutyForm(null)}
          onAddNote={(text) => dutyForm.id && edit((x) => addNote(x, dutyForm.id!, text))}
          onDeleteNote={(id) => dutyForm.id && edit((x) => deleteNote(x, dutyForm.id!, id))}
          onSubmit={(x) => {
            edit((d) => (dutyForm.id ? updateDuty(d, dutyForm.id, x) : addDuty(d, x)))
            setDutyForm(null)
          }}
          onDeactivate={(duty) =>
            setConfirm({
              text: t('r4.deactivateDuty', { code: duty.code }),
              onOk: () => {
                edit((d) => setDutyActive(d, duty.id, false))
                setDutyForm(null)
                setOpenDuty(null)
              },
            })
          }
        />
      )}

      {confirm && (
        <Sheet
          title={t('r4.confirm')}
          onClose={() => setConfirm(null)}
          footer={
            <div className="flex justify-end gap-2">
              <button onClick={() => setConfirm(null)} className={btnGhost}>
                {t('r4.cancel')}
              </button>
              <button
                onClick={() => {
                  confirm.onOk()
                  setConfirm(null)
                }}
                className={`${btn} bg-red-500 text-white hover:bg-red-400`}
              >
                {t('r4.confirm')}
              </button>
            </div>
          }
        >
          <p className="text-[13.5px] leading-relaxed text-slate-200">{confirm.text}</p>
          {!!confirm.items?.length && (
            <ul className="mt-2 space-y-1">
              {confirm.items.map((s) => (
                <li key={s} className="rounded-lg bg-white/[0.05] px-3 py-1.5 text-[13px] text-white">
                  {s}
                </li>
              ))}
            </ul>
          )}
        </Sheet>
      )}
    </div>
  )
}

// ── compact list row (event view) ───────────────────────────────────────────────
function DutyRow({
  duty: d,
  data,
  lang,
  index,
  editing,
  showNotes,
  onOpen,
}: {
  duty: EventDuty
  data: R4Data
  lang: Lang
  index: number
  editing: boolean
  showNotes: boolean
  onOpen: () => void
}) {
  const t = useT()
  const status = dutyStatus(data, d)
  const tracks = tracksOf(d)
  return (
    <li className="rise" style={{ animationDelay: `${Math.min(index, 14) * 18}ms` }}>
      <button
        onClick={onOpen}
        aria-haspopup="dialog"
        className="group flex w-full items-stretch gap-2.5 py-2.5 pl-2.5 pr-2 text-left transition-colors hover:bg-white/[0.04] active:bg-white/[0.07]"
      >
        <span className={`w-1 shrink-0 rounded-full ${STATUS_BAR[status]}`} aria-hidden="true" />
        <span className="min-w-0 flex-1">
          <span className="flex min-w-0 items-center gap-2">
            <CodeBadge code={d.code} small />
            <span className="min-w-0 truncate text-[14px] font-semibold text-slate-100">{loc(d.name, lang)}</span>
            {showNotes && !!d.notes?.length && (
              <span className="inline-flex shrink-0 items-center gap-0.5 rounded-full bg-violet-400/15 px-1.5 py-px text-[10.5px] font-bold text-violet-200" title={t('r4.notes')}>
                <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                  <path d="M4 5h16v11H9l-5 4z" strokeLinejoin="round" />
                </svg>
                {d.notes.length}
              </span>
            )}
            {d.cycle && (
              <span className="ml-auto flex min-w-0 max-w-[42%] shrink-0 items-center gap-1 text-[11px] text-slate-500">
                <CycleIcon className="h-3 w-3" />
                <span className="truncate">{loc(d.cycle, lang)}</span>
              </span>
            )}
          </span>
          {tracks.map((track) => (
            <PeopleLine key={track} data={data} duty={d} track={track} />
          ))}
          <span className="sr-only">{t(`r4.status.${status}`)}</span>
        </span>
        <span className={`flex shrink-0 items-center ${editing ? 'text-amber-300/80' : 'text-slate-600'} group-hover:text-slate-300`}>
          {editing ? (
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
              <path d="M4 20h4L19 9l-4-4L4 16z" strokeLinejoin="round" />
            </svg>
          ) : (
            <Chevron dir="right" />
          )}
        </span>
      </button>
    </li>
  )
}

/** "Main X · Sub Y, Z" on one line (one per track for split duties). */
function PeopleLine({ data, duty, track }: { data: R4Data; duty: EventDuty; track: TrackId }) {
  const t = useT()
  const main = mainOf(data, duty.id, track)
  const subs = subsOf(data, duty.id, track)
  return (
    <span className="mt-1 flex min-w-0 items-baseline gap-1.5 text-[12.5px]">
      {track !== 'all' && <span className="min-w-9 shrink-0 whitespace-nowrap pr-1 text-[10.5px] font-bold text-slate-400">{t(trackKey(track))}</span>}
      <span className={`shrink-0 text-[10.5px] font-bold ${ROLE_STYLE.main.soft}`}>{t('r4.role.main')}</span>
      <span className={`max-w-[45%] shrink-0 truncate font-semibold ${main ? 'text-white' : 'text-amber-300'}`}>{main?.nickname ?? t('r4.status.unassigned')}</span>
      <span className="shrink-0 text-slate-600" aria-hidden="true">
        ·
      </span>
      <span className={`shrink-0 text-[10.5px] font-bold ${ROLE_STYLE.sub.soft}`}>{t('r4.role.sub')}</span>
      <span className={`min-w-0 truncate ${subs.length ? 'text-slate-200' : 'text-slate-600'}`}>{subs.length ? subs.map((m) => m.nickname).join(', ') : '—'}</span>
    </span>
  )
}

// ── one duty, opened (details + assigning) ───────────────────────────────────────
function DutySheet({
  duty: d,
  data,
  lang,
  editing,
  isFirst,
  isLast,
  onClose,
  onPick,
  onMove,
  onEditDuty,
  onCopyMessage,
  onOpenMessages,
}: {
  duty: EventDuty
  data: R4Data
  lang: Lang
  editing: boolean
  isFirst: boolean
  isLast: boolean
  onClose: () => void
  onPick: (track: TrackId, role: Role) => void
  onMove: (dir: -1 | 1) => void
  onEditDuty: () => void
  onCopyMessage: (text: string, example?: boolean) => void
  onOpenMessages: () => void
}) {
  const t = useT()
  const status = dutyStatus(data, d)
  const linked = messagesForDuty(data, d.id)
  const isNotice = d.id === 'group_messages'
  const tool = 'flex h-9 items-center justify-center gap-1 rounded-xl bg-white/[0.06] px-3 text-[12.5px] text-slate-200 hover:bg-white/10 disabled:opacity-30'
  return (
    <Sheet
      title={`${d.code} · ${loc(d.name, lang)}`}
      onClose={onClose}
      head={
        <div className="flex min-w-0 items-center gap-2.5">
          <CodeBadge code={d.code} />
          <h3 className="min-w-0 truncate text-[15.5px] font-bold text-white">{loc(d.name, lang)}</h3>
        </div>
      }
      footer={
        editing ? (
          <div className="flex items-center gap-1.5">
            <button onClick={() => onMove(-1)} disabled={isFirst} aria-label={t('r4.moveUp')} className={`${tool} w-9 px-0`}>
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                <path d="M12 19V5M6 11l6-6 6 6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
            <button onClick={() => onMove(1)} disabled={isLast} aria-label={t('r4.moveDown')} className={`${tool} w-9 px-0`}>
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                <path d="M12 5v14M6 13l6 6 6-6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
            <button onClick={onEditDuty} className={tool}>
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <path d="M4 20h4L19 9l-4-4L4 16z" strokeLinejoin="round" />
              </svg>
              {t('r4.editDuty')}
            </button>
            <button onClick={onClose} className={`${btnGold} ml-auto px-5`}>
              {t('r4.done')}
            </button>
          </div>
        ) : undefined
      }
    >
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <StatusPill status={status} />
        {d.cycle && (
          <span className="inline-flex items-center gap-1 text-[12px] text-slate-300">
            <CycleIcon />
            {loc(d.cycle, lang)}
          </span>
        )}
      </div>
      {d.detail && <p className="mt-1.5 text-[12px] text-slate-400">{loc(d.detail, lang)}</p>}

      <div className="mt-3 space-y-2.5">
        {tracksOf(d).map((track) => (
          <TrackBlock key={track} data={data} duty={d} track={track} editing={editing} onPick={(role) => onPick(track, role)} />
        ))}
      </div>

      {d.responsibilities && (
        <div className="mt-2 rounded-xl bg-black/20 px-3 py-2.5 text-[12.5px] leading-relaxed">
          <p className="text-[11px] font-semibold text-slate-500">{t('r4.responsibilities')}</p>
          <p className="text-slate-200">{loc(d.responsibilities, lang)}</p>
        </div>
      )}
      {(linked.length > 0 || isNotice) && (
        <div className="mt-2 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2.5">
          <p className="text-[11px] font-semibold text-slate-500">{t('r4.msg.linked')}</p>
          {linked.length > 0 && (
            <ul className="mt-1.5 space-y-1.5">
              {linked.map((m) => (
                <li key={m.id} className="flex items-center gap-2">
                  <span className="min-w-0 flex-1 truncate text-[13px] font-semibold text-slate-100">{messageTitle(m)}</span>
                  <button onClick={() => onCopyMessage(messageText(m), m.example)} className={`${btnGhost} shrink-0 px-2.5 py-1 text-[12px]`}>
                    {t('r4.msg.copy')}
                  </button>
                </li>
              ))}
            </ul>
          )}
          {isNotice && (
            <button onClick={onOpenMessages} className="mt-2 w-full rounded-lg bg-amber-400/15 px-3 py-2 text-[12.5px] font-semibold text-amber-200 hover:bg-amber-400/25">
              {t('r4.msg.openAll')} →
            </button>
          )}
        </div>
      )}
    </Sheet>
  )
}

/** Main seat + Sub seat (which can hold several names) for one track. */
function TrackBlock({ data, duty, track, editing, onPick }: { data: R4Data; duty: EventDuty; track: TrackId; editing: boolean; onPick: (role: Role) => void }) {
  const t = useT()
  const main = mainOf(data, duty.id, track)
  const subs = subsOf(data, duty.id, track)
  const max = maxSubsOf(duty)
  const split = track !== 'all'
  const prefix = split ? `${duty.code} ${t(trackKey(track))}` : duty.code

  return (
    <div className={split ? 'rounded-xl bg-black/20 p-2.5 ring-1 ring-white/[0.06]' : ''}>
      {split && (
        <div className="mb-2 flex items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-md bg-white/10 px-2 py-0.5 text-[11.5px] font-bold text-white">
            {track === 'register' ? (
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <path d="M6 3h9l4 4v14H6z" strokeLinejoin="round" />
                <path d="M9 12h6M9 16h4" strokeLinecap="round" />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <path d="M14.5 3H20v5.5l-9 9-2 .5.5-2zM6 15l3 3M4.5 17.5 3 21l3.5-1.5z" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            )}
            {t(trackKey(track))}
          </span>
          {LEGION_IDS.has(duty.id) && <span className="min-w-0 truncate text-[11px] text-slate-500">{t(`${trackKey(track)}.hint`)}</span>}
        </div>
      )}
      <div className="grid grid-cols-2 gap-2">
        <Seat role="main" people={main ? [main] : []} max={1} editing={editing} onPick={() => onPick('main')} label={`${prefix} · ${t('r4.role.main')}`} />
        <Seat role="sub" people={subs} max={max} editing={editing} onPick={() => onPick('sub')} label={`${prefix} · ${t('r4.role.sub')}`} />
      </div>
    </div>
  )
}

/** A Main or Sub seat. A Sub seat may hold several names; while editing the whole seat is a button. */
function Seat({ role, people, max, editing, onPick, label }: { role: Role; people: R4Member[]; max: number; editing: boolean; onPick: () => void; label: string }) {
  const t = useT()
  const st = ROLE_STYLE[role]
  const room = people.length < max
  const body = (
    <>
      <span className={`flex items-baseline gap-1.5 text-[10.5px] font-bold uppercase tracking-wide ${st.text}`}>
        {t(`r4.role.${role}`)}
        {max > 1 && <span className="font-medium normal-case tracking-normal text-slate-500">{t('r4.subMax', { n: max })}</span>}
      </span>
      <span className="mt-1.5 flex flex-col gap-1.5">
        {people.map((m) => (
          <span key={m.id} className="flex min-w-0 items-center gap-1.5">
            <Avatar name={m.nickname} size="xs" />
            <span className="min-w-0 truncate text-[13.5px] font-semibold text-white">{m.nickname}</span>
          </span>
        ))}
        {editing && room && (
          <span className="flex items-center gap-1 text-[12.5px] font-semibold text-slate-300">
            <Plus />
            {people.length ? t('r4.subAdd') : t('r4.pick')}
          </span>
        )}
        {!editing &&
          !people.length &&
          (role === 'main' ? <span className="text-[13px] font-semibold text-amber-300">{t('r4.status.unassigned')}</span> : <span className="text-[13px] text-slate-600">—</span>)}
      </span>
    </>
  )
  const base = 'relative min-w-0 rounded-xl px-2.5 py-2 text-left'
  const look = people.length ? st.filled : editing ? 'border border-dashed border-white/20 bg-white/[0.02]' : 'bg-white/[0.02] ring-1 ring-white/[0.07]'
  if (!editing) return <div className={`${base} ${look}`}>{body}</div>
  return (
    <button
      onClick={onPick}
      aria-label={`${label}: ${people.map((p) => p.nickname).join(', ') || t('r4.status.unassigned')}`}
      aria-haspopup="dialog"
      className={`${base} ${look} pr-7 transition-colors hover:bg-white/[0.07] active:scale-[0.98]`}
    >
      {body}
      <span className="absolute right-2 top-2.5 text-slate-500">
        <Chevron />
      </span>
    </button>
  )
}

function InactiveDuties({ data, lang, onReactivate }: { data: R4Data; lang: Lang; onReactivate: (id: string) => void }) {
  const t = useT()
  const list = data.duties.filter((d) => !d.isActive)
  if (!list.length) return null
  return (
    <section className="mt-4">
      <p className="px-1 text-[12px] font-medium text-slate-400">{t('r4.inactiveDuties')}</p>
      <ul className="mt-2 space-y-1.5">
        {list.map((d) => (
          <li key={d.id} className="flex items-center gap-2.5 rounded-xl border border-dashed border-white/15 px-3 py-2">
            <CodeBadge code={d.code} muted small />
            <span className="flex-1 truncate text-[13px] text-slate-400">{loc(d.name, lang)}</span>
            <button onClick={() => onReactivate(d.id)} className={`${btnGhost} py-1 text-[12px]`}>
              {t('r4.reactivate')}
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

// ── member picker ──────────────────────────────────────────────────────────────
function PersonPicker({
  data,
  duty,
  track,
  role,
  title,
  onClose,
  onSetMain,
  onSetOneSub,
  onToggleSub,
  onOpenRoster,
}: {
  data: R4Data
  duty: EventDuty
  track: TrackId
  role: Role
  title: string
  onClose: () => void
  onSetMain: (id: string | null) => void
  onSetOneSub: (id: string | null) => void
  onToggleSub: (id: string) => void
  onOpenRoster: () => void
}) {
  const t = useT()
  const [q, setQ] = useState('')
  const max = role === 'sub' ? maxSubsOf(duty) : 1
  const multi = max > 1
  const members = activeMembers(data).sort((a, b) => a.nickname.localeCompare(b.nickname, undefined, { sensitivity: 'base' }))
  const chosen = role === 'main' ? [mainOf(data, duty.id, track)?.id].filter(Boolean) : subsOf(data, duty.id, track).map((m) => m.id)
  const needle = q.trim().toLocaleLowerCase()
  const list = needle ? members.filter((m) => m.nickname.toLocaleLowerCase().includes(needle)) : members
  const pickOne = role === 'main' ? onSetMain : onSetOneSub

  return (
    <Sheet
      title={title}
      onClose={onClose}
      footer={
        multi ? (
          <div className="flex items-center gap-3">
            <span className="text-[12px] text-slate-400">{t('r4.pick.count', { n: chosen.length, max })}</span>
            <button onClick={onClose} className={`${btnGold} ml-auto px-6 py-2.5`}>
              {t('r4.pick.done')}
            </button>
          </div>
        ) : undefined
      }
    >
      <p className="mb-3 text-[12px] leading-relaxed text-slate-400">{t('r4.pick.hint')}</p>
      {members.length > 7 && (
        <label className="relative mb-3 block">
          <span className="sr-only">{t('r4.pick.search')}</span>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('r4.pick.search')} className={field} type="search" />
        </label>
      )}

      <ul className="space-y-1.5">
        {!multi && (
          <li>
            <button
              onClick={() => pickOne(null)}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left ring-1 transition-colors ${
                !chosen.length ? 'bg-white/10 ring-white/30' : 'ring-white/10 hover:bg-white/[0.05]'
              }`}
            >
              <span className="flex h-9 w-9 items-center justify-center rounded-full border border-dashed border-white/25 text-slate-500" aria-hidden="true">
                —
              </span>
              <span className="flex-1 text-[13.5px] text-slate-300">{t('r4.pick.none')}</span>
              <Radio on={!chosen.length} />
            </button>
          </li>
        )}
        {list.map((m) => {
          const held = roleIn(data, duty.id, track, m.id)
          const w = workloadOf(data, m)
          const on = chosen.includes(m.id)
          // the Main can't also be a Sub; a full Sub seat takes no one new
          const locked = (role === 'sub' && held === 'main') || (multi && !on && chosen.length >= max)
          const moves = role === 'main' && held === 'sub'
          return (
            <li key={m.id}>
              <button
                onClick={() => (multi ? onToggleSub(m.id) : pickOne(m.id))}
                disabled={locked}
                aria-pressed={multi ? on : undefined}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${
                  on ? ROLE_STYLE[role].filled : 'ring-1 ring-white/10 hover:bg-white/[0.05]'
                }`}
              >
                <Avatar name={m.nickname} size="md" />
                <span className="min-w-0 flex-1">
                  <span className="flex items-center gap-1.5">
                    <span className="truncate text-[14px] font-semibold text-white">{m.nickname}</span>
                    {held && held !== role && (
                      <span className={`shrink-0 rounded px-1.5 py-px text-[10px] font-bold ${ROLE_STYLE[held].chip}`}>{t('r4.pick.now', { role: t(`r4.role.${held}`) })}</span>
                    )}
                  </span>
                  <span className="mt-0.5 block">
                    <LoadLine main={w.main} sub={w.sub} />
                  </span>
                  {moves && <span className="mt-0.5 block text-[10.5px] text-slate-500">{t('r4.pick.moves', { role: t('r4.role.sub') })}</span>}
                </span>
                {multi ? <Check on={on} /> : <Radio on={on} />}
              </button>
            </li>
          )
        })}
        {!list.length && <li className="px-1 py-3 text-center text-[12.5px] text-slate-500">{members.length ? t('r4.noResults') : t('r4.noMembers')}</li>}
      </ul>

      <button onClick={onOpenRoster} className="mt-3 w-full rounded-xl px-3 py-2 text-[12.5px] font-semibold text-amber-300 hover:bg-white/[0.05]">
        {t('r4.roster')} →
      </button>
    </Sheet>
  )
}

function Radio({ on }: { on: boolean }) {
  return (
    <span className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border-2 ${on ? 'border-amber-400' : 'border-white/25'}`} aria-hidden="true">
      {on && <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />}
    </span>
  )
}
function Check({ on }: { on: boolean }) {
  return (
    <span
      className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2 ${on ? 'border-sky-400 bg-sky-400 text-[#06263a]' : 'border-white/25'}`}
      aria-hidden="true"
    >
      {on && (
        <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="3.4">
          <path d="M5 12.5l4.5 4.5L19 7.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )}
    </span>
  )
}

// ── R4 view ─────────────────────────────────────────────────────────────────────
function WorkloadView({
  data,
  sort,
  onSort,
  lang,
  onOpenDuty,
}: {
  data: R4Data
  sort: WorkloadSort
  onSort: (s: WorkloadSort) => void
  lang: Lang
  onOpenDuty: (id: string) => void
}) {
  const t = useT()
  const list = useMemo(() => sortWorkloads(workloads(data), sort), [data, sort])
  const max = Math.max(1, ...list.map((w) => w.total))
  return (
    <div>
      <div className="mt-1 flex flex-wrap items-center gap-1.5" role="group" aria-label={t('r4.sort')}>
        {(['name', 'mostMain', 'leastMain'] as WorkloadSort[]).map((s) => (
          <button
            key={s}
            onClick={() => onSort(s)}
            aria-pressed={sort === s}
            className={`rounded-full px-3 py-1.5 text-[12px] font-semibold ring-1 transition-colors ${
              sort === s ? 'bg-white/15 text-white ring-white/30' : 'text-slate-400 ring-white/10 active:bg-white/10'
            }`}
          >
            {t(`r4.sort.${s}`)}
          </button>
        ))}
      </div>

      {!list.length ? (
        <p className="mt-3 rounded-xl border border-dashed border-white/15 px-4 py-6 text-center text-[13px] text-slate-500">{t('r4.noMembers')}</p>
      ) : (
        <ul className="mt-3 divide-y divide-white/[0.06] overflow-hidden rounded-2xl border border-white/10 bg-white/[0.035]">
          {list.map((w, i) => (
            <li key={w.member.id} className="rise px-3 py-3" style={{ animationDelay: `${Math.min(i, 14) * 18}ms` }}>
              <div className="flex items-center gap-2.5">
                <Avatar name={w.member.nickname} size="md" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[14.5px] font-bold text-white">{w.member.nickname}</p>
                  <LoadLine main={w.main} sub={w.sub} />
                </div>
                <span className="shrink-0 rounded-full bg-white/10 px-2.5 py-1 text-[12px] font-bold text-white">{t('r4.total', { n: w.total })}</span>
              </div>
              {/* Main · Sub, scaled to the busiest R4 */}
              <div className="mt-2 flex h-1.5 gap-px overflow-hidden rounded-full bg-white/10" aria-hidden="true">
                {(['main', 'sub'] as Role[]).map((r) => (
                  <span key={r} className={`h-full ${ROLE_STYLE[r].bar}`} style={{ width: `${(w[r] / max) * 100}%` }} />
                ))}
              </div>
              {w.total === 0 ? (
                <p className="mt-2 text-[12px] text-slate-500">{t('r4.noDuties')}</p>
              ) : (
                <div className="mt-2 flex flex-wrap gap-1">
                  {[...w.items]
                    .sort((a, b) => (a.role === b.role ? 0 : a.role === 'main' ? -1 : 1))
                    .map((it) => (
                      <button
                        key={`${it.duty.id}/${it.track}`}
                        onClick={() => onOpenDuty(it.duty.id)}
                        title={loc(it.duty.name, lang)}
                        className={`rounded-md px-1.5 py-0.5 text-[11.5px] font-bold transition-opacity hover:opacity-80 ${ROLE_STYLE[it.role].chip}`}
                      >
                        {it.duty.code}
                        {it.track !== 'all' && <span className="font-medium opacity-75"> · {t(trackKey(it.track))}</span>}
                      </button>
                    ))}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// ── roster sheet ─────────────────────────────────────────────────────────────────
function RosterSheet({
  data,
  onClose,
  onAdd,
  onRename,
  onDeactivate,
  onReactivate,
}: {
  data: R4Data
  onClose: () => void
  onAdd: (n: string) => void
  onRename: (id: string, n: string) => void
  onDeactivate: (id: string) => void
  onReactivate: (id: string) => void
}) {
  const t = useT()
  const [name, setName] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editName, setEditName] = useState('')
  const dup = !!cleanNickname(name) && nicknameTaken(data.members, name)
  const editDup = !!editingId && !!cleanNickname(editName) && nicknameTaken(data.members, editName, editingId)
  const active = data.members.filter((m) => m.isActive)
  const inactive = data.members.filter((m) => !m.isActive)

  const submit = () => {
    if (!cleanNickname(name) || dup) return
    onAdd(name)
    setName('')
  }
  const commitRename = () => {
    if (editingId && cleanNickname(editName) && !editDup) onRename(editingId, editName)
    setEditingId(null)
  }

  return (
    <Sheet
      title={t('r4.roster')}
      onClose={onClose}
      footer={
        <button onClick={onClose} className={`${btnGhost} w-full`}>
          {t('r4.close')}
        </button>
      }
    >
      <p className="text-[12px] leading-relaxed text-slate-400">{t('r4.rosterSub')}</p>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <label className="flex-1">
          <span className="sr-only">{t('r4.nickname')}</span>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder={t('r4.nickname')} maxLength={40} className={field} aria-invalid={dup} autoFocus />
        </label>
        <button type="submit" disabled={!cleanNickname(name) || dup} className={btnGold}>
          {t('r4.add')}
        </button>
      </form>
      {dup && (
        <p className="mt-1 text-[12px] text-red-300" role="alert">
          {t('r4.dupNick')}
        </p>
      )}

      <ul className="mt-3 space-y-1.5">
        {active.map((m) => {
          const w = workloadOf(data, m)
          return (
            <li key={m.id} className="rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2">
              {editingId === m.id ? (
                <form
                  className="flex gap-2"
                  onSubmit={(e) => {
                    e.preventDefault()
                    commitRename()
                  }}
                >
                  <label className="flex-1">
                    <span className="sr-only">{t('r4.nickname')}</span>
                    <input value={editName} onChange={(e) => setEditName(e.target.value)} maxLength={40} className={`${field} py-1.5`} aria-invalid={editDup} autoFocus />
                  </label>
                  <button type="submit" disabled={editDup || !cleanNickname(editName)} className={`${btnGold} py-1.5`}>
                    ✓
                  </button>
                  <button type="button" onClick={() => setEditingId(null)} className={`${btnGhost} py-1.5`}>
                    ✕
                  </button>
                </form>
              ) : (
                <div className="flex items-center gap-2.5">
                  <Avatar name={m.nickname} size="sm" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-[14px] font-semibold text-white">{m.nickname}</span>
                    {w.total > 0 && <LoadLine main={w.main} sub={w.sub} />}
                  </span>
                  <button
                    onClick={() => {
                      setEditingId(m.id)
                      setEditName(m.nickname)
                    }}
                    aria-label={`${t('r4.nickname')} · ${m.nickname}`}
                    className="rounded-lg bg-white/[0.06] px-2 py-1 text-[12px] text-slate-300 hover:bg-white/10"
                  >
                    ✎
                  </button>
                  <button onClick={() => onDeactivate(m.id)} className="rounded-lg bg-white/[0.06] px-2 py-1 text-[12px] text-red-300 hover:bg-red-500/15">
                    {t('r4.deactivate')}
                  </button>
                </div>
              )}
              {editingId === m.id && editDup && <p className="mt-1 text-[12px] text-red-300">{t('r4.dupNick')}</p>}
            </li>
          )
        })}
        {!active.length && <li className="px-1 text-[12.5px] text-slate-500">{t('r4.noMembers')}</li>}
      </ul>

      {inactive.length > 0 && (
        <>
          <p className="mt-4 px-1 text-[12px] font-medium text-slate-500">{t('r4.inactive')}</p>
          <ul className="mt-1.5 space-y-1.5">
            {inactive.map((m) => (
              <li key={m.id} className="flex items-center gap-2 rounded-xl border border-dashed border-white/15 px-3 py-2">
                <span className="flex-1 truncate text-[13px] text-slate-400 line-through">{m.nickname}</span>
                <button onClick={() => onReactivate(m.id)} className={`${btnGhost} py-1 text-[12px]`}>
                  {t('r4.reactivate')}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </Sheet>
  )
}

// ── add / edit duty ──────────────────────────────────────────────────────────────
const LANG_ORDER: Lang[] = ['en', 'ko', 'es']

/** 편집 → R4 PIN on a number pad. The server checks it; the PIN is never stored in the browser. */
function PinSheet({ onClose, onSuccess }: { onClose: () => void; onSuccess: () => void }) {
  const t = useT()
  const [pin, setPin] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [shake, setShake] = useState(0)
  const MAX = 8

  const press = (d: string) => {
    if (busy) return
    setErr(null)
    setPin((p) => (p.length < MAX ? p + d : p))
  }
  const back = () => !busy && setPin((p) => p.slice(0, -1))
  const submit = async () => {
    if (busy || pin.length < 4) return
    setBusy(true)
    const r = await r4Repo.login(pin)
    setBusy(false)
    if (r.ok) return onSuccess()
    setPin('')
    setShake((n) => n + 1)
    setErr(
      r.reason === 'wrong'
        ? t('r4.pin.wrong', { n: r.left })
        : r.reason === 'locked'
          ? t('r4.pin.locked', { s: r.retryAfter })
          : r.reason === 'unset'
            ? t('r4.pin.unset')
            : t('r4.pin.error'),
    )
  }

  // a hardware keyboard works too
  const keys = useRef({ press, back, submit })
  keys.current = { press, back, submit }
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (/^\d$/.test(e.key)) keys.current.press(e.key)
      else if (e.key === 'Backspace') keys.current.back()
      else if (e.key === 'Enter') keys.current.submit()
      else return
      e.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const key = 'flex h-14 items-center justify-center rounded-2xl text-[22px] font-semibold transition-colors active:scale-95 disabled:opacity-40'
  return (
    <Sheet title={t('r4.pin.title')} onClose={onClose}>
      <p className="text-center text-[13px] text-slate-400">{t('r4.pin.sub')}</p>
      <div key={shake} className={`mt-4 flex h-6 items-center justify-center gap-2.5 ${shake ? 'pinshake' : ''}`} aria-live="polite" aria-label={`${pin.length}`}>
        {Array.from({ length: Math.max(4, pin.length) }, (_, i) => (
          <span key={i} className={`h-3.5 w-3.5 rounded-full transition-colors ${i < pin.length ? 'bg-amber-300' : 'bg-white/15'}`} />
        ))}
      </div>
      <p className={`mt-2 min-h-[18px] text-center text-[12.5px] ${err ? 'text-red-300' : 'text-transparent'}`} role="alert">
        {err ?? '·'}
      </p>
      <div className="mx-auto mt-2 grid max-w-[300px] grid-cols-3 gap-2.5">
        {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((d) => (
          <button key={d} onClick={() => press(d)} className={`${key} bg-white/[0.07] text-white hover:bg-white/[0.12]`}>
            {d}
          </button>
        ))}
        <button onClick={back} disabled={!pin} aria-label={t('r4.pin.del')} className={`${key} text-slate-300 hover:bg-white/[0.06]`}>
          <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <path d="M9 5h11v14H9l-6-7z" strokeLinejoin="round" />
            <path d="M12.5 9.5l5 5M17.5 9.5l-5 5" strokeLinecap="round" />
          </svg>
        </button>
        <button onClick={() => press('0')} className={`${key} bg-white/[0.07] text-white hover:bg-white/[0.12]`}>
          0
        </button>
        <button onClick={submit} disabled={busy || pin.length < 4} className={`${key} bg-amber-400 text-[16px] font-bold text-[#3a2600] hover:brightness-105`}>
          {busy ? '…' : t('r4.pin.ok')}
        </button>
      </div>
    </Sheet>
  )
}

/** Staff notes on a duty: post, read, delete. Kept out of public view and copies. */
function NotesBox({ notes, lang, onAdd, onDelete }: { notes: DutyNote[]; lang: Lang; onAdd: (text: string) => void; onDelete: (id: string) => void }) {
  const t = useT()
  const [text, setText] = useState('')
  const when = (iso: string) =>
    new Date(iso).toLocaleString(lang === 'ko' ? 'ko-KR' : lang === 'es' ? 'es-ES' : 'en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
  const submit = () => {
    if (!text.trim()) return
    onAdd(text)
    setText('')
  }
  return (
    <section className="mt-4 rounded-xl border border-violet-400/25 bg-violet-500/[0.06] p-2.5">
      <p className="flex items-center gap-1.5 px-0.5 text-[12px] font-bold text-violet-200">
        <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
          <path d="M4 5h16v11H9l-5 4z" strokeLinejoin="round" />
        </svg>
        {t('r4.notes')}
        {!!notes.length && <span className="font-mono text-violet-300/80">{notes.length}</span>}
      </p>
      {notes.length > 0 && (
        <ul className="mt-2 space-y-1.5">
          {notes.map((n) => (
            <li key={n.id} className="flex items-start gap-2 rounded-lg bg-black/25 px-2.5 py-2">
              <span className="min-w-0 flex-1">
                <span className="block whitespace-pre-wrap break-words text-[13px] leading-relaxed text-slate-100">{n.text}</span>
                <span className="mt-0.5 block text-[10.5px] text-slate-500">{when(n.createdAt)}</span>
              </span>
              <button
                onClick={() => onDelete(n.id)}
                aria-label={`${t('r4.notes.delete')} · ${n.text.slice(0, 20)}`}
                className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-slate-500 hover:bg-red-500/15 hover:text-red-300"
              >
                <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                  <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
                </svg>
              </button>
            </li>
          ))}
        </ul>
      )}
      <form
        className="mt-2 flex items-end gap-1.5"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <label className="min-w-0 flex-1">
          <span className="sr-only">{t('r4.notes')}</span>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                e.preventDefault()
                submit()
              }
            }}
            rows={text.includes('\n') ? 3 : 1}
            placeholder={t('r4.notes.placeholder')}
            className={`${field} resize-none py-1.5 text-[13px]`}
          />
        </label>
        <button type="submit" disabled={!text.trim()} className={`${btn} shrink-0 bg-violet-400 py-1.5 text-[#1e1038] hover:brightness-105`}>
          {t('r4.notes.post')}
        </button>
      </form>
    </section>
  )
}

function DutyFormSheet({
  data,
  dutyId,
  lang,
  onClose,
  onSubmit,
  onDeactivate,
  onAddNote,
  onDeleteNote,
}: {
  data: R4Data
  dutyId?: string
  lang: Lang
  onClose: () => void
  onSubmit: (x: DutyDraft) => void
  onDeactivate: (d: EventDuty) => void
  onAddNote: (text: string) => void
  onDeleteNote: (id: string) => void
}) {
  const t = useT()
  const cur = dutyId ? data.duties.find((d) => d.id === dutyId) : undefined
  const [code, setCode] = useState(cur?.code ?? '')
  const [name, setName] = useState('')
  const [split, setSplit] = useState(!!cur?.split)
  const [maxSubs, setMaxSubs] = useState(cur ? maxSubsOf(cur) : 1)
  const [tried, setTried] = useState(false)

  const dupCode = !!code.trim() && codeTaken(data.duties, code, dutyId)
  // a new duty needs a name; an existing one keeps its (translated) name
  const valid = !!code.trim() && !dupCode && (!!cur || !!name.trim())

  const submit = () => {
    setTried(true)
    if (!valid) return
    onSubmit({ code, split, maxSubs, ...(cur ? {} : { name: { en: name } }) })
  }

  return (
    <Sheet
      title={cur ? `${t('r4.editDuty')} · ${loc(cur.name, lang)}` : t('r4.addDuty')}
      onClose={onClose}
      footer={
        <div className="flex items-center gap-2">
          {cur && (
            <button type="button" onClick={() => onDeactivate(cur)} className={`${btn} mr-auto text-red-300 hover:bg-red-500/15`}>
              {t('r4.deactivate')}
            </button>
          )}
          <button type="button" onClick={onClose} className={`${btnGhost} ${cur ? '' : 'ml-auto'}`}>
            {t('r4.cancel')}
          </button>
          <button type="submit" form="r4-duty-form" className={btnGold}>
            {cur ? t('r4.confirm') : t('r4.add')}
          </button>
        </div>
      }
    >
      <form
        id="r4-duty-form"
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        {!cur && (
          <label className="block">
            <span className="text-[12px] font-semibold text-slate-300">{t('r4.field.name')} *</span>
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={40} className={`${field} mt-1`} autoFocus />
          </label>
        )}

        <label className="block">
          <span className="text-[12px] font-semibold text-slate-300">{t('r4.field.code')} *</span>
          <input value={code} onChange={(e) => setCode(e.target.value)} maxLength={14} className={`${field} mt-1`} aria-invalid={dupCode} />
          {dupCode && <span className="mt-1 block text-[12px] text-red-300">{t('r4.dupCode')}</span>}
        </label>

        {/* Subs per slot */}
        <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2.5">
          <span className="min-w-0 flex-1 text-[13px] font-semibold text-white">{t('r4.field.maxSubs')}</span>
          <div className="flex shrink-0 gap-1 rounded-xl bg-black/30 p-1" role="radiogroup" aria-label={t('r4.field.maxSubs')}>
            {[1, 2, 3].map((n) => (
              <button
                key={n}
                type="button"
                role="radio"
                aria-checked={maxSubs === n}
                onClick={() => setMaxSubs(n)}
                className={`h-8 w-9 rounded-lg text-[13px] font-bold transition-colors ${maxSubs === n ? 'bg-sky-400 text-[#06263a]' : 'text-slate-300 hover:bg-white/10'}`}
              >
                {n}
              </button>
            ))}
          </div>
        </div>

        {/* Registration / Battle split */}
        <button
          type="button"
          role="switch"
          aria-checked={split}
          onClick={() => setSplit((x) => !x)}
          className="flex w-full items-center gap-3 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2.5 text-left"
        >
          <span className="min-w-0 flex-1 text-[13px] font-semibold text-white">{t('r4.field.split')}</span>
          <span className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${split ? 'bg-amber-400' : 'bg-white/15'}`} aria-hidden="true">
            <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${split ? 'left-[22px]' : 'left-0.5'}`} />
          </span>
        </button>

        {tried && !valid && !dupCode && (
          <p className="text-[12px] text-red-300" role="alert">
            {t('r4.needFields')}
          </p>
        )}
      </form>

      {/* staff notes — R4 only (signed in), never in the public copy */}
      {cur && <NotesBox notes={cur.notes ?? []} lang={lang} onAdd={onAddNote} onDelete={onDeleteNote} />}
    </Sheet>
  )
}

// ── alliance messages (English) ──────────────────────────────────────────────────
const GROUP_DOT: Record<MessageGroup, string> = { event: '#f5b301', kvk: '#f87171', other: '#94a3b8' }

function MessagesView({
  data,
  canEdit,
  group,
  onGroup,
  onCopy,
  onAdd,
  onEdit,
  onSaveText,
  onDuplicate,
  onMove,
  onDelete,
}: {
  data: R4Data
  canEdit: boolean
  group: MessageGroup | 'all'
  onGroup: (g: MessageGroup | 'all') => void
  onCopy: (text: string, example?: boolean) => void
  onAdd: () => void
  onEdit: (id: string) => void
  onSaveText: (id: string, text: string) => void
  onDuplicate: (id: string) => void
  onMove: (id: string, dir: -1 | 1) => void
  onDelete: (m: AlertMessage) => void
}) {
  const t = useT()
  const [q, setQ] = useState('')
  const needle = q.trim().toLocaleLowerCase()
  const inGroup = messagesIn(data, group)
  const list = needle ? inGroup.filter((m) => [messageTitle(m), messageText(m)].some((h) => h.toLocaleLowerCase().includes(needle))) : inGroup
  const count = (g: MessageGroup | 'all') => messagesIn(data, g).length

  return (
    <div>
      <p className="mt-1 px-1 text-[12px] leading-relaxed text-slate-400">{t('r4.msg.sub')}</p>
      <div className="no-scrollbar -mx-4 mt-2 flex gap-1.5 overflow-x-auto px-4" role="group" aria-label={t('r4.msg.field.group')}>
        {(['all', ...MESSAGE_GROUPS] as const).map((g) => (
          <button
            key={g}
            onClick={() => onGroup(g)}
            aria-pressed={group === g}
            className={`flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-3 py-1.5 text-[12px] font-semibold ring-1 transition-colors ${
              group === g ? 'bg-white/15 text-white ring-white/30' : 'text-slate-400 ring-white/10 active:bg-white/10'
            }`}
          >
            {g !== 'all' && <span className="h-1.5 w-1.5 rounded-full" style={{ background: GROUP_DOT[g] }} aria-hidden="true" />}
            {t(`r4.msg.group.${g}`)} <span className="font-mono">{count(g)}</span>
          </button>
        ))}
      </div>
      {count('all') > 4 && (
        <label className="relative mt-2 block">
          <span className="sr-only">{t('r4.msg.search')}</span>
          <svg
            viewBox="0 0 24 24"
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="6.5" />
            <path d="M16 16l4.5 4.5" strokeLinecap="round" />
          </svg>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('r4.msg.search')} className={`${field} py-1.5 pl-9 text-[13.5px]`} type="search" />
        </label>
      )}

      {canEdit && (
        <button
          onClick={onAdd}
          className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-2xl border border-dashed border-amber-400/40 bg-amber-400/[0.06] py-2.5 text-[13px] font-semibold text-amber-200 hover:bg-amber-400/10"
        >
          <Plus />
          {t('r4.msg.add')}
        </button>
      )}

      {list.length ? (
        <ul className="mt-3 space-y-2.5">
          {list.map((m, i) => {
            const groupList = messagesIn(data, m.group)
            return (
              <MessageCard
                key={m.id}
                msg={m}
                data={data}
                index={i}
                canEdit={canEdit}
                isFirst={groupList[0]?.id === m.id}
                isLast={groupList[groupList.length - 1]?.id === m.id}
                onCopy={onCopy}
                onEdit={() => onEdit(m.id)}
                onSaveText={(text) => onSaveText(m.id, text)}
                onDuplicate={() => onDuplicate(m.id)}
                onMove={(dir) => onMove(m.id, dir)}
                onDelete={() => onDelete(m)}
              />
            )
          })}
        </ul>
      ) : (
        <p className="mt-3 rounded-xl border border-dashed border-white/15 px-4 py-6 text-center text-[13px] text-slate-500">{needle ? t('r4.noResults') : t('r4.msg.none')}</p>
      )}
    </div>
  )
}

function MessageCard({
  msg: m,
  data,
  index,
  canEdit,
  isFirst,
  isLast,
  onCopy,
  onEdit,
  onSaveText,
  onDuplicate,
  onMove,
  onDelete,
}: {
  msg: AlertMessage
  data: R4Data
  index: number
  canEdit: boolean
  isFirst: boolean
  isLast: boolean
  onCopy: (text: string, example?: boolean) => void
  onEdit: () => void
  onSaveText: (text: string) => void
  onDuplicate: () => void
  onMove: (dir: -1 | 1) => void
  onDelete: () => void
}) {
  const t = useT()
  const stored = messageText(m)
  const [open, setOpen] = useState(false)
  // edit mode: a working copy that goes into the draft when the box loses focus
  const [text, setText] = useState(stored)
  useEffect(() => setText(stored), [stored])
  const changed = canEdit && text !== stored
  const commit = () => changed && text.trim() && onSaveText(text)
  const firstLine = stored.split('\n').find((x) => x.trim()) ?? ''
  const timing = messageTiming(m)
  const duty = m.dutyId ? data.duties.find((d) => d.id === m.dutyId && d.isActive) : undefined
  const tool = 'flex h-8 items-center justify-center gap-1 rounded-lg bg-white/[0.06] px-2.5 text-[12px] text-slate-200 hover:bg-white/10 disabled:opacity-30'

  return (
    <li className="rise overflow-hidden rounded-2xl border border-white/10 bg-white/[0.04]" style={{ animationDelay: `${Math.min(index, 12) * 20}ms` }}>
      <div className="flex items-center gap-2 py-2.5 pl-3 pr-2.5">
        <button onClick={() => setOpen((o) => !o)} aria-expanded={open} className="flex min-w-0 flex-1 items-start gap-2.5 text-left">
          <span className="mt-[7px] h-2 w-2 shrink-0 rounded-full" style={{ background: GROUP_DOT[m.group] }} aria-hidden="true" />
          <span className="min-w-0 flex-1">
            <span className="flex items-center gap-1.5">
              <span className="min-w-0 truncate text-[14.5px] font-bold text-white">{messageTitle(m)}</span>
              <span className={`shrink-0 text-slate-500 transition-transform ${open ? 'rotate-180' : ''}`}>
                <Chevron className="h-3.5 w-3.5" />
              </span>
            </span>
            <span className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11.5px] text-slate-400">
              {timing && (
                <span className="inline-flex items-center gap-1">
                  <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                    <circle cx="12" cy="12" r="8.5" />
                    <path d="M12 7.5V12l3 2" strokeLinecap="round" />
                  </svg>
                  {timing}
                </span>
              )}
              {duty && <CodeBadge code={duty.code} small />}
              {m.example && <span className="rounded bg-amber-400/15 px-1.5 py-px text-[10.5px] font-semibold text-amber-300">{t('r4.msg.example')}</span>}
            </span>
            {!open && <span className="mt-1 block truncate text-[12px] text-slate-500">{firstLine}</span>}
          </span>
        </button>
        <button
          onClick={() => onCopy(canEdit ? text : stored, m.example && !changed)}
          aria-label={`${t('r4.msg.copy')} · ${messageTitle(m)}`}
          className={`${btnGold} flex shrink-0 items-center gap-1 self-center px-3`}
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
            <rect x="9" y="9" width="11" height="11" rx="2" />
            <path d="M5 15V5a1 1 0 0 1 1-1h9" strokeLinecap="round" />
          </svg>
          {t('r4.msg.copy')}
        </button>
      </div>

      {open && (
        <div className="accopen px-3 pb-3">
          {canEdit ? (
            // edit mode: change the text right here; it is kept when the box loses focus
            <div className={`rounded-xl bg-black/30 ring-1 transition-colors focus-within:ring-amber-400/60 ${changed || !m.example ? 'ring-amber-400/30' : 'ring-white/[0.08]'}`}>
              <label>
                <span className="sr-only">{t('r4.msg.field.body')}</span>
                <textarea
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  onBlur={commit}
                  rows={Math.min(12, Math.max(3, text.split('\n').length + 1))}
                  spellCheck={false}
                  className="block w-full resize-y bg-transparent px-3 py-2.5 text-[13.5px] leading-relaxed text-slate-100 focus:outline-none"
                />
              </label>
              <div className="flex items-center gap-2 border-t border-white/[0.06] px-3 py-1.5 text-[10.5px] text-slate-500">
                <span className="min-w-0 flex-1 truncate">{changed ? <span className="font-semibold text-amber-300">{t('r4.msg.edited')}</span> : t('r4.msg.tapToEdit')}</span>
                {changed && (
                  <button onMouseDown={(e) => e.preventDefault()} onClick={() => setText(stored)} className="shrink-0 font-semibold text-slate-300 underline">
                    {t('r4.msg.revert')}
                  </button>
                )}
                <span className="shrink-0">{t('r4.msg.chars', { n: Array.from(text).length })}</span>
              </div>
            </div>
          ) : (
            // view: exactly what gets pasted
            <p className="whitespace-pre-wrap break-words rounded-xl bg-black/30 px-3 py-2.5 text-[13.5px] leading-relaxed text-slate-100 ring-1 ring-white/[0.08]">{stored}</p>
          )}

          {canEdit && (
            <div className="mt-2 flex flex-wrap items-center gap-1.5 border-t border-white/[0.06] pt-2">
              <button onClick={() => onMove(-1)} disabled={isFirst} aria-label={t('r4.moveUp')} className={`${tool} w-8 px-0`}>
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                  <path d="M12 19V5M6 11l6-6 6 6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              <button onClick={() => onMove(1)} disabled={isLast} aria-label={t('r4.moveDown')} className={`${tool} w-8 px-0`}>
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                  <path d="M12 5v14M6 13l6 6 6-6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              <button onClick={onEdit} className={tool}>
                {t('r4.msg.details')}
              </button>
              <button onClick={onDuplicate} className={tool}>
                {t('r4.msg.duplicate')}
              </button>
              <button onClick={onDelete} className={`${tool} ml-auto text-red-300 hover:bg-red-500/15`}>
                {t('r4.msg.delete')}
              </button>
            </div>
          )}
        </div>
      )}
    </li>
  )
}

function MessageFormSheet({
  data,
  msgId,
  lang,
  defaultGroup,
  onClose,
  onSubmit,
}: {
  data: R4Data
  msgId?: string
  lang: Lang
  defaultGroup: MessageGroup
  onClose: () => void
  onSubmit: (x: MessageDraft) => void
}) {
  const t = useT()
  const cur = msgId ? data.messages?.find((m) => m.id === msgId) : undefined
  const [group, setGroup] = useState<MessageGroup>(cur?.group ?? defaultGroup)
  const [title, setTitle] = useState(cur ? messageTitle(cur) : '')
  const [body, setBody] = useState(cur ? messageText(cur) : '')
  const [timing, setTiming] = useState(cur ? messageTiming(cur) : '')
  const [dutyId, setDutyId] = useState(cur?.dutyId ?? '')
  const [tried, setTried] = useState(false)
  const valid = !!title.trim() && !!body.trim()
  const duties = activeDuties(data)

  const submit = () => {
    setTried(true)
    if (!valid) return
    onSubmit({ group, title, body, timing, dutyId: dutyId || undefined })
  }
  const label = 'text-[12px] font-semibold text-slate-300'

  return (
    <Sheet
      title={cur ? t('r4.msg.edit') : t('r4.msg.add')}
      onClose={onClose}
      footer={
        <div className="flex items-center justify-end gap-2">
          {tried && !valid && (
            <span className="mr-auto text-[12px] text-red-300" role="alert">
              {t('r4.msg.needFields')}
            </span>
          )}
          <button type="button" onClick={onClose} className={btnGhost}>
            {t('r4.cancel')}
          </button>
          <button type="submit" form="r4-msg-form" className={btnGold}>
            {cur ? t('r4.confirm') : t('r4.add')}
          </button>
        </div>
      }
    >
      <form
        id="r4-msg-form"
        className="space-y-3.5"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <fieldset>
          <legend className={label}>{t('r4.msg.field.group')}</legend>
          <div className="mt-1 grid grid-cols-3 gap-1 rounded-xl bg-black/30 p-1" role="radiogroup">
            {MESSAGE_GROUPS.map((g) => (
              <button
                key={g}
                type="button"
                role="radio"
                aria-checked={group === g}
                aria-label={t(`r4.msg.group.${g}`)}
                onClick={() => setGroup(g)}
                className={`flex items-center justify-center gap-1.5 rounded-lg px-1 py-1.5 text-[12px] font-semibold ${group === g ? 'bg-white/15 text-white' : 'text-slate-400 hover:bg-white/10'}`}
              >
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: GROUP_DOT[g] }} aria-hidden="true" />
                <span className="truncate">{t(`r4.msg.group.${g}`)}</span>
              </button>
            ))}
          </div>
        </fieldset>

        <label className="block">
          <span className={label}>{t('r4.msg.field.title')} *</span>
          <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={60} placeholder="e.g. ALL OUT" className={`${field} mt-1`} lang="en" />
        </label>

        <label className="block">
          <span className={label}>{t('r4.msg.field.body')} *</span>
          <textarea
            value={body}
            onChange={(e) => setBody(e.target.value)}
            rows={8}
            lang="en"
            spellCheck={false}
            className={`${field} mt-1 resize-y text-[13.5px] leading-relaxed`}
          />
          <span className="mt-0.5 block text-right text-[10.5px] text-slate-500">{t('r4.msg.chars', { n: Array.from(body).length })}</span>
        </label>

        <label className="block">
          <span className={label}>{t('r4.msg.field.timing')}</span>
          <input value={timing} onChange={(e) => setTiming(e.target.value)} maxLength={60} placeholder="e.g. The day before" className={`${field} mt-1`} lang="en" />
        </label>

        <label className="block">
          <span className={label}>{t('r4.msg.field.duty')}</span>
          <select value={dutyId} onChange={(e) => setDutyId(e.target.value)} className={`${field} mt-1 [color-scheme:dark]`}>
            <option value="">{t('r4.msg.field.noDuty')}</option>
            {duties.map((d) => (
              <option key={d.id} value={d.id}>
                {d.code} · {loc(d.name, lang)}
              </option>
            ))}
          </select>
        </label>
      </form>
    </Sheet>
  )
}
