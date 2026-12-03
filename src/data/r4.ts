import type { Lang } from '../i18n'

/**
 * R4 Management — who on the alliance staff runs which event duty.
 *
 * Only the raw records are stored (members, duties, assignments). Everything
 * else — assigned / unassigned, KPIs, per-R4 workload — is derived here, so the
 * numbers can never drift from the data.
 *
 * Each duty has one or more TRACKS (most have just `all`; the legion duties are
 * split into `register` and `battle`). Every track has one Main and up to
 * `maxSubs` Subs (1 by default; Bear Trap and NAP allow 2).
 */

export type LocalizedText = { en: string; ko?: string; es?: string }

export type R4Member = { id: string; nickname: string; isActive: boolean }

export type TrackId = 'all' | 'register' | 'battle'
export const SPLIT_TRACKS: TrackId[] = ['register', 'battle']

export type Role = 'main' | 'sub'
export const ROLES: Role[] = ['main', 'sub']

export type EventDuty = {
  id: string
  /** Short code, shown first everywhere (BT1, SL1 …). Unique among duties. */
  code: string
  name: LocalizedText
  /** Fixed starting text (seed duties); new duties may have none. */
  responsibilities?: LocalizedText
  /** How often the event comes round (2 days, ~4 weeks …). Public. */
  cycle?: LocalizedText
  /** Extra public detail under the duty. */
  detail?: LocalizedText
  /** Separate Registration and Battle owners (legion duties). */
  split?: boolean
  /** How many Subs a track may have (default 1). */
  maxSubs?: number
  /** Staff notes for each other (notices, hand-overs). Never shown publicly or copied. */
  notes?: DutyNote[]
  sortOrder: number
  isActive: boolean
  /** Seed duties keep a fixed id and are never re-created over the staff's edits. */
  seed?: boolean
}

export type DutyNote = { id: string; text: string; createdAt: string }

export type DutyAssignment = {
  dutyId: string
  track: TrackId
  mainR4Id: string | null
  subR4Ids: string[]
  updatedAt?: string
}

export type R4Data = {
  /** Bumped on every successful save; a save based on an older revision is rejected. */
  revision: number
  updatedAt: string | null
  members: R4Member[]
  duties: EventDuty[]
  assignments: DutyAssignment[]
  /**
   * Ready-to-paste alliance messages (event heads-ups, KvK prep days …).
   * `undefined` only on data saved before messages existed — the seed fills it
   * once; after that an empty list means the staff deleted them all.
   */
  messages?: AlertMessage[]
}

export type MessageGroup = 'event' | 'kvk' | 'other'
export const MESSAGE_GROUPS: MessageGroup[] = ['event', 'kvk', 'other']

export type AlertMessage = {
  id: string
  group: MessageGroup
  /** What the message is for (not part of the copied text). English. */
  title: LocalizedText
  /** The text that is copied into the game chat. English (`en`). */
  body: LocalizedText
  /** When to send it (e.g. the day before). English. */
  timing?: LocalizedText
  /** Optional link to a duty, so the message also shows in that duty's sheet. */
  dutyId?: string
  /** Seeded sample text — shown with a "check before use" mark until edited. */
  example?: boolean
  sortOrder: number
  updatedAt?: string
}

// ── the starting duties ──────────────────────────────────────────────────────
// Codes, Korean names and cycles come from the staff's own list. Responsibilities
// are short starting points the staff can edit in the app.
const T = (en: string, ko: string, es: string): LocalizedText => ({ en, ko, es })

const CYCLE = {
  d2: T('Every 2 days', '2일', 'Cada 2 días'),
  w1: T('Weekly', '매주', 'Semanal'),
  w2: T('Every 2 weeks', '2주', 'Cada 2 semanas'),
  w2unit: T('Every 2 weeks', '2주 단위', 'Cada 2 semanas'),
  w4: T('About every 4 weeks', '약 4주', 'Aprox. cada 4 semanas'),
  season: T('Each season', '시즌별', 'Por temporada'),
  round: T('Each round', '회차별', 'Por ronda'),
  progress: T('By kingdom progress', '왕국 진행도별', 'Según el progreso del reino'),
  dayBefore: T('The day before each event', '이벤트 하루 전날', 'El día antes de cada evento'),
}

const BT_RESP = T(
  'Book and confirm the event, explain the rally rules, manage participation',
  '예약·개최 확인, 집결 규칙 안내, 참여 관리',
  'Reservar y confirmar el evento, explicar las reglas de rally, gestionar la participación',
)
const LEGION_RESP = T(
  'Swordland Showdown and Tri-Alliance Clash. Registration: time vote, register starters and subs · Battle: build the legion and run the fight',
  '성검 쟁탈 · 삼대 연맹전 공통. 등록: 시간 투표, 주전·후보 등록 · 전투: 군단 편성 및 전투 운영',
  'Tierra de Espadas y Choque de Tres Alianzas. Inscripción: votación de horario, titulares y suplentes · Batalla: formar la legión y dirigir el combate',
)
const LEGION_CYCLE = T(
  'Swordland every 2 weeks · Tri-Alliance about every 4 weeks',
  '성검 2주 · 삼대 연맹전 약 4주',
  'Tierra de Espadas cada 2 semanas · Tres Alianzas aprox. cada 4 semanas',
)

type SeedDuty = Omit<EventDuty, 'sortOrder' | 'isActive' | 'seed'>
/** One legion covers both Swordland Showdown and Tri-Alliance Clash. */
const legion = (n: number): SeedDuty => ({
  id: `legion${n}`,
  code: `L${n}`,
  name: T(`Legion ${n}`, `${n}군단`, `Legión ${n}`),
  detail: T('Swordland Showdown · Tri-Alliance Clash', '성검 쟁탈 · 삼대 연맹전', 'Tierra de Espadas · Choque de Tres Alianzas'),
  responsibilities: LEGION_RESP,
  cycle: LEGION_CYCLE,
  split: true,
})
/** Seed legion duties — their Registration / Battle tracks get a short task hint. */
export const LEGION_IDS = new Set(['legion1', 'legion2'])

export const SEED_DUTIES: EventDuty[] = (
  [
    { id: 'bt1', code: 'BT1', name: T('Bear Trap 1', '곰 덫 1', 'Trampa de oso 1'), responsibilities: BT_RESP, cycle: CYCLE.d2, maxSubs: 2 },
    { id: 'bt2', code: 'BT2', name: T('Bear Trap 2', '곰 덫 2', 'Trampa de oso 2'), responsibilities: BT_RESP, cycle: CYCLE.d2, maxSubs: 2 },
    {
      id: 'viking',
      code: 'Viking',
      name: T('Viking Vengeance', '바이킹의 약탈', 'Venganza vikinga'),
      responsibilities: T('Start time and difficulty, reinforcement troops, HQ rounds', '개최 시간·난이도, 지원 병력, HQ 라운드 운영', 'Horario y dificultad, tropas de refuerzo, rondas del cuartel general'),
      cycle: CYCLE.w2,
    },
    {
      id: 'ac',
      code: 'AC',
      name: T('Alliance Championship', '연맹 챔피언십', 'Campeonato de alianza'),
      responsibilities: T('Push registration, manage the lineup and troop placement', '등록 독려, 라인업 및 병력 배치 관리', 'Impulsar la inscripción, gestionar la alineación y la colocación de tropas'),
      cycle: CYCLE.w1,
    },
    legion(1),
    legion(2),
    {
      id: 'am',
      code: 'AM',
      name: T('Alliance Mobilization', '연맹 총동원', 'Movilización de alianza'),
      responsibilities: T('Manage shared missions, check score and participation', '공용 미션 관리, 점수 및 참여율 확인', 'Gestionar misiones compartidas, revisar puntaje y participación'),
      cycle: CYCLE.w4,
    },
    {
      id: 'ab',
      code: 'AB',
      name: T('Alliance Brawl', '연맹 결투', 'Combate de Alianzas'),
      responsibilities: T('Daily score tracking, push participation, watch the opponent’s score', '일차별 점수 관리, 참여 독려, 상대 점수 확인', 'Seguimiento diario del puntaje, impulsar la participación, vigilar el puntaje rival'),
      cycle: CYCLE.w4,
    },
    {
      id: 'cesare',
      code: 'Cesare',
      name: T("Cesare's Fury", '체사레 정벌', 'Furia de Cesare'),
      responsibilities: T('Summon and open the boss, manage rallies and participation', '보스 소환·개최, 집결 및 참여 관리', 'Invocar y abrir el jefe, gestionar rallies y participación'),
      cycle: CYCLE.season,
    },
    {
      id: 'sanctuary_fortress',
      code: 'S/F',
      name: T('Sanctuary / Fortress', '유적·성채 쟁탈', 'Santuario / Fortaleza'),
      responsibilities: T('Check capture rights and schedule, sign-up and entry notices', '점령권·일정 확인, 신청 및 참가 공지', 'Revisar derechos de captura y calendario, avisos de inscripción y participación'),
      cycle: CYCLE.round,
    },
    {
      id: 'outpost',
      code: 'Outpost',
      name: T('Outpost Battle', '거점 쟁탈', 'Batalla de puestos'),
      responsibilities: T('Check the schedule, entry notices, run the battle', '일정 확인, 참가 공지, 전투 운영', 'Revisar el calendario, avisos de participación, dirigir la batalla'),
      cycle: CYCLE.progress,
    },
    {
      id: 'castle',
      code: 'Castle',
      name: T('Castle Battle', '캐슬 전투', 'Batalla del castillo'),
      responsibilities: T('Check the schedule, entry notices, run the battle', '일정 확인, 참가 공지, 전투 운영', 'Revisar el calendario, avisos de participación, dirigir la batalla'),
      cycle: CYCLE.w2unit,
    },
    {
      id: 'kvk_prep',
      code: 'KvK Prep',
      name: T('KvK Preparation', '최강 왕국 준비전', 'KvK: Preparación'),
      responsibilities: T('Daily task notices, score tracking, push participation', '일차별 과제 안내, 점수 확인, 참여 독려', 'Avisos de tareas diarias, seguimiento del puntaje, impulsar la participación'),
      cycle: CYCLE.w4,
    },
    {
      id: 'kvk_battle',
      code: 'KvK Battle',
      name: T('KvK Battle', '최강 왕국 전투', 'KvK: Batalla'),
      responsibilities: T('Battle schedule and targets, manage participation', '전투 일정·목표 공지, 참여 관리', 'Calendario y objetivos de batalla, gestionar la participación'),
      cycle: CYCLE.w4,
    },
    {
      id: 'nap',
      code: 'NAP',
      name: T('NAP (Non-Aggression Pact)', 'NAP (불가침 협정)', 'PNA (pacto de no agresión)'),
      responsibilities: T('Talk with other alliances, keep the NAP terms and handle violations', '타 연맹과 소통, 불가침 조건 관리 및 위반 대응', 'Hablar con otras alianzas, mantener los términos del pacto y gestionar violaciones'),
      maxSubs: 2,
    },
    {
      id: 'special_events',
      code: 'Special',
      name: T('Special Events', '특별 이벤트', 'Eventos especiales'),
      responsibilities: T('Check one-off special events, announce and run them', '비정기 특별 이벤트 확인, 공지 및 운영', 'Revisar eventos especiales puntuales, anunciarlos y dirigirlos'),
    },
    {
      id: 'group_messages',
      code: 'Notice',
      name: T('Group Messages (Info)', '단체 메시지 (정보)', 'Mensajes grupales (info)'),
      responsibilities: T(
        'Send an alliance-wide message the day before events that need a heads-up',
        '하루 전날 알림이 필요한 이벤트를 단체 메시지로 안내',
        'Enviar un mensaje a toda la alianza el día antes de los eventos que lo necesitan',
      ),
      detail: T('e.g. Golden Glaives, ALL OUT', '예: Golden Glaives(황금과 검), ALL OUT', 'p. ej. Golden Glaives, ALL OUT'),
      cycle: CYCLE.dayBefore,
    },
  ] as SeedDuty[]
).map((d, i) => ({ ...d, sortOrder: i, isActive: true, seed: true }))

// ── starting messages ───────────────────────────────────────────────────────
// Alliance messages are written in English only (one text everybody copies).
// Sample wording (marked `example`): times and details are left as [brackets]
// for the staff to fill in. Nothing here claims game facts.
const en = (text: string): LocalizedText => ({ en: text })
const eventMsg = (id: string, name: string, dutyId?: string): Omit<AlertMessage, 'sortOrder'> => ({
  id,
  group: 'event',
  title: en(name),
  timing: en('The day before'),
  dutyId,
  example: true,
  body: en(`📢 [Tomorrow] ${name}\n⏰ Start: [time] (UTC)\n✅ [what to prepare]\nPlease be online on time. Thank you!`),
})
const kvkDay = (n: number): Omit<AlertMessage, 'sortOrder'> => ({
  id: `kvk_prep_d${n}`,
  group: 'kvk',
  title: en(`KvK Prep · Day ${n}`),
  timing: en(`When Day ${n} starts`),
  dutyId: 'kvk_prep',
  example: true,
  body: en(`⚔️ KvK Prep — Day ${n}\n🎯 Today's points: [items]\n💡 Save your [speedups / items] for today.\nEvery point counts for the kingdom!`),
})
export const SEED_MESSAGES: AlertMessage[] = [
  eventMsg('msg_all_out', 'ALL OUT'),
  eventMsg('msg_golden_glaives', 'Golden Glaives'),
  eventMsg('msg_viking', 'Viking Vengeance', 'viking'),
  eventMsg('msg_swordland', 'Swordland Showdown'),
  eventMsg('msg_tri_alliance', 'Tri-Alliance Clash'),
  ...[1, 2, 3, 4, 5].map(kvkDay),
].map((m, i) => ({ ...m, sortOrder: i }))

export const emptyData = (): R4Data => ({ revision: 0, updatedAt: null, members: [], duties: [], assignments: [] })

export const tracksOf = (d: EventDuty): TrackId[] => (d.split ? SPLIT_TRACKS : ['all'])
const emptyRow = (dutyId: string, track: TrackId): DutyAssignment => ({ dutyId, track, mainR4Id: null, subR4Ids: [] })
/** How many Subs a track of this duty may have. */
export const maxSubsOf = (d: EventDuty) => Math.max(1, d.maxSubs ?? 1)

/**
 * Idempotent seed: adds any starting duty whose fixed id is missing, and an
 * empty assignment row for every track without one. Existing duties, staff
 * edits and assignments are never touched, so running it on every load is safe.
 */
export function withSeed(data: R4Data): R4Data {
  const have = new Set(data.duties.map((d) => d.id))
  const maxOrder = data.duties.reduce((m, d) => Math.max(m, d.sortOrder), -1)
  const added = SEED_DUTIES.filter((d) => !have.has(d.id)).map((d, i) => ({ ...d, sortOrder: data.duties.length ? maxOrder + 1 + i : d.sortOrder }))
  const duties = [...data.duties, ...added]
  const rows = new Set(data.assignments.map((a) => `${a.dutyId}/${a.track}`))
  const missing = duties.flatMap((d) => tracksOf(d).filter((t) => !rows.has(`${d.id}/${t}`)).map((t) => emptyRow(d.id, t)))
  const seedMessages = data.messages === undefined
  if (!added.length && !missing.length && !seedMessages) return data
  return { ...data, duties, assignments: [...data.assignments, ...missing], messages: seedMessages ? SEED_MESSAGES : data.messages }
}

// ── text helpers ──────────────────────────────────────────────────────────────
export const loc = (t: LocalizedText | undefined, lang: Lang) => (t ? t[lang] || t.en : '')

/** Trim and squeeze inner spaces. */
export const cleanNickname = (s: string) => s.trim().replace(/\s+/g, ' ')

const same = (a: string, b: string) => a.localeCompare(b, undefined, { sensitivity: 'accent' }) === 0

export function nicknameTaken(members: R4Member[], nickname: string, exceptId?: string) {
  const n = cleanNickname(nickname)
  return members.some((m) => m.id !== exceptId && same(m.nickname, n))
}

export function codeTaken(duties: EventDuty[], code: string, exceptId?: string) {
  const c = code.trim()
  return duties.some((d) => d.id !== exceptId && same(d.code, c))
}

export const newId = (prefix: string) => `${prefix}_${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`

// ── derived views ────────────────────────────────────────────────────────────
export const activeDuties = (d: R4Data) => d.duties.filter((x) => x.isActive).sort((a, b) => a.sortOrder - b.sortOrder)
export const activeMembers = (d: R4Data) => d.members.filter((m) => m.isActive)
export const assignmentOf = (d: R4Data, dutyId: string, track: TrackId): DutyAssignment =>
  d.assignments.find((a) => a.dutyId === dutyId && a.track === track) ?? emptyRow(dutyId, track)

/** A member reference only counts while that member is active. */
function liveRef(d: R4Data, id: string | null) {
  if (!id) return null
  const m = d.members.find((x) => x.id === id)
  return m && m.isActive ? m : null
}
export const mainOf = (d: R4Data, dutyId: string, track: TrackId) => liveRef(d, assignmentOf(d, dutyId, track).mainR4Id)
export const subsOf = (d: R4Data, dutyId: string, track: TrackId) =>
  assignmentOf(d, dutyId, track).subR4Ids.map((id) => liveRef(d, id)).filter((m): m is R4Member => !!m)

/** Which role (if any) this member holds in one track. */
export function roleIn(d: R4Data, dutyId: string, track: TrackId, memberId: string): Role | null {
  const a = assignmentOf(d, dutyId, track)
  if (a.mainR4Id === memberId) return 'main'
  if (a.subR4Ids.includes(memberId)) return 'sub'
  return null
}

export type DutyStatus = 'assigned' | 'partial' | 'unassigned'
/** "Assigned" = every track has a Main. Subs alone do not count. */
export function dutyStatus(d: R4Data, duty: EventDuty): DutyStatus {
  const tracks = tracksOf(duty)
  const n = tracks.filter((t) => !!mainOf(d, duty.id, t)).length
  return n === tracks.length ? 'assigned' : n > 0 ? 'partial' : 'unassigned'
}
export const isAssigned = (d: R4Data, duty: EventDuty) => dutyStatus(d, duty) === 'assigned'

export function kpis(d: R4Data) {
  const duties = activeDuties(d)
  const assigned = duties.filter((x) => isAssigned(d, x)).length
  const total = duties.length
  return { total, assigned, unassigned: total - assigned, r4: activeMembers(d).length, pct: total ? Math.round((assigned / total) * 100) : 0 }
}

export type WorkItem = { duty: EventDuty; track: TrackId; role: Role }
export type Workload = { member: R4Member; items: WorkItem[]; main: number; sub: number; total: number }

/** Everything one member holds across active duties. */
export function itemsOf(d: R4Data, memberId: string): WorkItem[] {
  return activeDuties(d).flatMap((duty) =>
    tracksOf(duty).flatMap((track) => {
      const role = roleIn(d, duty.id, track, memberId)
      return role ? [{ duty, track, role }] : []
    }),
  )
}

export function workloadOf(d: R4Data, member: R4Member): Workload {
  const items = itemsOf(d, member.id)
  const count = (r: Role) => items.filter((x) => x.role === r).length
  return { member, items, main: count('main'), sub: count('sub'), total: items.length }
}
export const workloads = (d: R4Data): Workload[] => activeMembers(d).map((m) => workloadOf(d, m))

export type WorkloadSort = 'name' | 'mostMain' | 'leastMain'
export function sortWorkloads(list: Workload[], by: WorkloadSort) {
  const byName = (a: Workload, b: Workload) => a.member.nickname.localeCompare(b.member.nickname, undefined, { sensitivity: 'base' })
  const out = [...list]
  if (by === 'name') out.sort(byName)
  if (by === 'mostMain') out.sort((a, b) => b.main - a.main || b.total - a.total || byName(a, b))
  if (by === 'leastMain') out.sort((a, b) => a.main - b.main || a.total - b.total || byName(a, b))
  return out
}

// ── edits (pure; every function returns a new R4Data) ────────────────────────
function putRow(d: R4Data, row: DutyAssignment): R4Data {
  const rest = d.assignments.filter((a) => !(a.dutyId === row.dutyId && a.track === row.track))
  return { ...d, assignments: [...rest, { ...row, updatedAt: new Date().toISOString() }] }
}

/** Remove a member from every role of one track. */
const without = (a: DutyAssignment, id: string): DutyAssignment => ({
  ...a,
  mainR4Id: a.mainR4Id === id ? null : a.mainR4Id,
  subR4Ids: a.subR4Ids.filter((x) => x !== id),
})

const dutyById = (d: R4Data, id: string) => d.duties.find((x) => x.id === id)

/**
 * Set the Main of a track (null clears it). One person holds one role per
 * track, so picking a current Sub moves them up.
 */
export function setMain(d: R4Data, dutyId: string, track: TrackId, memberId: string | null): R4Data {
  let row = assignmentOf(d, dutyId, track)
  if (memberId) row = without(row, memberId)
  return putRow(d, { ...row, mainR4Id: memberId })
}

/**
 * Replace the Subs of a track. Duplicates and the Main are dropped, and the list
 * is cut to the duty's `maxSubs`.
 */
export function setSubs(d: R4Data, dutyId: string, track: TrackId, ids: string[]): R4Data {
  const duty = dutyById(d, dutyId)
  const row = assignmentOf(d, dutyId, track)
  const subs = [...new Set(ids)].filter((x) => x !== row.mainR4Id).slice(0, duty ? maxSubsOf(duty) : 1)
  return putRow(d, { ...row, subR4Ids: subs })
}

/** Add or remove one Sub (adding is ignored once the track is full). */
export function toggleSub(d: R4Data, dutyId: string, track: TrackId, memberId: string): R4Data {
  const duty = dutyById(d, dutyId)
  const row = assignmentOf(d, dutyId, track)
  if (row.mainR4Id === memberId) return d
  if (row.subR4Ids.includes(memberId)) return setSubs(d, dutyId, track, row.subR4Ids.filter((x) => x !== memberId))
  if (duty && row.subR4Ids.length >= maxSubsOf(duty)) return d
  return setSubs(d, dutyId, track, [...row.subR4Ids, memberId])
}

export function addMember(d: R4Data, nickname: string): R4Data {
  const n = cleanNickname(nickname)
  if (!n || nicknameTaken(d.members, n)) return d
  return { ...d, members: [...d.members, { id: newId('r4'), nickname: n, isActive: true }] }
}

export function renameMember(d: R4Data, id: string, nickname: string): R4Data {
  const n = cleanNickname(nickname)
  if (!n || nicknameTaken(d.members, n, id)) return d
  return { ...d, members: d.members.map((m) => (m.id === id ? { ...m, nickname: n } : m)) }
}

/** Deactivate and release every role this member holds, in one step. */
export function deactivateMember(d: R4Data, id: string): R4Data {
  const now = new Date().toISOString()
  return {
    ...d,
    members: d.members.map((m) => (m.id === id ? { ...m, isActive: false } : m)),
    assignments: d.assignments.map((a) =>
      a.mainR4Id === id || a.subR4Ids.includes(id) ? { ...without(a, id), updatedAt: now } : a,
    ),
  }
}

export const reactivateMember = (d: R4Data, id: string): R4Data => ({ ...d, members: d.members.map((m) => (m.id === id ? { ...m, isActive: true } : m)) })

/**
 * What the duty form changes. Names, cycles and responsibilities of the seed
 * duties are fixed (they are translated); a new duty gets a single `name`
 * shown as written in every language.
 */
export type DutyDraft = { code: string; name?: LocalizedText; split?: boolean; maxSubs?: number }

const draftFields = (x: DutyDraft) => {
  const out: Partial<EventDuty> = {
    code: x.code.trim(),
    split: x.split || undefined,
    maxSubs: x.maxSubs && x.maxSubs > 1 ? Math.min(3, Math.round(x.maxSubs)) : undefined,
  }
  if (x.name?.en?.trim()) out.name = { en: x.name.en.trim() }
  return out
}

export function addDuty(d: R4Data, x: DutyDraft): R4Data {
  const order = d.duties.reduce((m, y) => Math.max(m, y.sortOrder), -1) + 1
  const duty: EventDuty = { id: newId('duty'), name: { en: '' }, ...draftFields(x), sortOrder: order, isActive: true } as EventDuty
  return { ...d, duties: [...d.duties, duty], assignments: [...d.assignments, ...tracksOf(duty).map((t) => emptyRow(duty.id, t))] }
}

/**
 * Edit a duty. Turning the Registration/Battle split on carries the single
 * owner over to Registration; turning it off carries Registration back.
 */
export function updateDuty(d: R4Data, id: string, x: DutyDraft): R4Data {
  const cur = d.duties.find((y) => y.id === id)
  if (!cur) return d
  const next: EventDuty = { ...cur, ...draftFields(x) }
  let out: R4Data = { ...d, duties: d.duties.map((y) => (y.id === id ? next : y)) }
  if (!!cur.split !== !!next.split) {
    const [from, to]: TrackId[] = next.split ? ['all', 'register'] : ['register', 'all']
    const src = assignmentOf(out, id, from)
    const dst = assignmentOf(out, id, to)
    const empty = !dst.mainR4Id && !dst.subR4Ids.length
    if (empty) out = putRow(out, { ...src, track: to })
  }
  // fewer Subs allowed now → keep the first ones
  if (maxSubsOf(next) < maxSubsOf(cur))
    for (const t of tracksOf(next)) {
      const row = assignmentOf(out, id, t)
      if (row.subR4Ids.length > maxSubsOf(next)) out = putRow(out, { ...row, subR4Ids: row.subR4Ids.slice(0, maxSubsOf(next)) })
    }
  return withSeed(out)
}

// ── staff notes on a duty ─────────────────────────────────────────────────────
export function addNote(d: R4Data, dutyId: string, text: string): R4Data {
  const clean = text.trim()
  if (!clean) return d
  const note: DutyNote = { id: newId('note'), text: clean, createdAt: new Date().toISOString() }
  return { ...d, duties: d.duties.map((y) => (y.id === dutyId ? { ...y, notes: [...(y.notes ?? []), note] } : y)) }
}
export const deleteNote = (d: R4Data, dutyId: string, noteId: string): R4Data => ({
  ...d,
  duties: d.duties.map((y) => {
    if (y.id !== dutyId) return y
    const notes = (y.notes ?? []).filter((n) => n.id !== noteId)
    const { notes: _, ...rest } = y
    return notes.length ? { ...rest, notes } : rest
  }),
})

export const setDutyActive = (d: R4Data, id: string, isActive: boolean): R4Data => ({
  ...d,
  duties: d.duties.map((y) => (y.id === id ? { ...y, isActive, sortOrder: isActive ? d.duties.reduce((m, z) => Math.max(m, z.sortOrder), -1) + 1 : y.sortOrder } : y)),
})

/** Move an active duty one place up (-1) or down (+1) among the active ones. */
export function moveDuty(d: R4Data, id: string, dir: -1 | 1): R4Data {
  const list = activeDuties(d)
  const i = list.findIndex((x) => x.id === id)
  const j = i + dir
  if (i < 0 || j < 0 || j >= list.length) return d
  const a = list[i],
    b = list[j]
  return { ...d, duties: d.duties.map((y) => (y.id === a.id ? { ...y, sortOrder: b.sortOrder } : y.id === b.id ? { ...y, sortOrder: a.sortOrder } : y)) }
}

// ── messages ──────────────────────────────────────────────────────────────────
export const messagesOf = (d: R4Data) => [...(d.messages ?? [])].sort((a, b) => a.sortOrder - b.sortOrder)
export const messagesIn = (d: R4Data, group: MessageGroup | 'all') => messagesOf(d).filter((m) => group === 'all' || m.group === group)
export const messagesForDuty = (d: R4Data, dutyId: string) => messagesOf(d).filter((m) => m.dutyId === dutyId)
/** Messages are English-only: title, text and timing are single strings. */
export type MessageDraft = { group: MessageGroup; title: string; body: string; timing?: string; dutyId?: string }

/** Body text keeps its inner line breaks; only the ends are trimmed. */
const msgFields = (x: MessageDraft) => ({
  group: x.group,
  title: { en: x.title.trim() },
  body: { en: x.body.trim() },
  timing: x.timing?.trim() ? { en: x.timing.trim() } : undefined,
  dutyId: x.dutyId || undefined,
})

export function addMessage(d: R4Data, x: MessageDraft): R4Data {
  const list = d.messages ?? []
  const order = list.reduce((m, y) => Math.max(m, y.sortOrder), -1) + 1
  return { ...d, messages: [...list, { id: newId('msg'), ...msgFields(x), sortOrder: order, updatedAt: new Date().toISOString() }] }
}
/** Saving an edit clears the "example" mark. */
export const updateMessage = (d: R4Data, id: string, x: MessageDraft): R4Data => ({
  ...d,
  messages: (d.messages ?? []).map((m) => (m.id === id ? { ...m, ...msgFields(x), example: undefined, updatedAt: new Date().toISOString() } : m)),
})
/** Save only the text (edited right on the card). Also clears the "example" mark. */
export const updateMessageText = (d: R4Data, id: string, text: string): R4Data => ({
  ...d,
  messages: (d.messages ?? []).map((m) => (m.id === id ? { ...m, body: { en: text.trim() }, example: undefined, updatedAt: new Date().toISOString() } : m)),
})
export const deleteMessage = (d: R4Data, id: string): R4Data => ({ ...d, messages: (d.messages ?? []).filter((m) => m.id !== id) })

/** Copy a message right below the original, with `suffix` added to the title. */
export function duplicateMessage(d: R4Data, id: string, suffix: string): R4Data {
  const list = messagesOf(d)
  const i = list.findIndex((m) => m.id === id)
  if (i < 0) return d
  const src = list[i]
  // slot it between the original and the next message, leaving the others untouched
  const next = list[i + 1]
  const sortOrder = next ? (src.sortOrder + next.sortOrder) / 2 : src.sortOrder + 1
  const copy: AlertMessage = { ...src, id: newId('msg'), title: { en: `${messageTitle(src)} ${suffix}`.trim() }, sortOrder, updatedAt: new Date().toISOString() }
  return { ...d, messages: [...(d.messages ?? []), copy] }
}

/** Move a message one place up/down within its group. */
export function moveMessage(d: R4Data, id: string, dir: -1 | 1): R4Data {
  const cur = (d.messages ?? []).find((m) => m.id === id)
  if (!cur) return d
  const list = messagesIn(d, cur.group)
  const i = list.findIndex((m) => m.id === id)
  const j = i + dir
  if (j < 0 || j >= list.length) return d
  const a = list[i],
    b = list[j]
  return { ...d, messages: (d.messages ?? []).map((m) => (m.id === a.id ? { ...m, sortOrder: b.sortOrder } : m.id === b.id ? { ...m, sortOrder: a.sortOrder } : m)) }
}

/** The text to paste (English). Older drafts may only have another language. */
export const messageText = (m: AlertMessage) => m.body.en || m.body.ko || m.body.es || ''
export const messageTitle = (m: AlertMessage) => m.title.en || m.title.ko || m.title.es || ''
export const messageTiming = (m: AlertMessage) => (m.timing ? m.timing.en || m.timing.ko || m.timing.es || '' : '')

/** How many duties / members differ between the saved data and a draft (assignment timestamps ignored). */
export function changeCount(saved: R4Data, draft: R4Data) {
  const j = (x: unknown) => JSON.stringify(x ?? null)
  const rows = (d: R4Data, dutyId: string) =>
    d.assignments
      .filter((a) => a.dutyId === dutyId)
      .map(({ updatedAt, ...rest }) => rest)
      .filter((a) => a.mainR4Id || a.subR4Ids.length)
      .sort((a, b) => a.track.localeCompare(b.track))
  let n = 0
  for (const id of new Set([...saved.duties, ...draft.duties].map((x) => x.id))) {
    const changed = j(saved.duties.find((x) => x.id === id)) !== j(draft.duties.find((x) => x.id === id)) || j(rows(saved, id)) !== j(rows(draft, id))
    if (changed) n++
  }
  for (const id of new Set([...saved.members, ...draft.members].map((x) => x.id)))
    if (j(saved.members.find((x) => x.id === id)) !== j(draft.members.find((x) => x.id === id))) n++
  const msg = (d: R4Data, id: string) => {
    const m = d.messages?.find((x) => x.id === id)
    if (!m) return null
    const { updatedAt, ...rest } = m
    return rest
  }
  for (const id of new Set([...(saved.messages ?? []), ...(draft.messages ?? [])].map((x) => x.id))) if (j(msg(saved, id)) !== j(msg(draft, id))) n++
  return n
}

// ── copy for chat ────────────────────────────────────────────────────────────
/** Chat copy is kept short: in-game chat cuts long messages. `head` explains the M/S abbreviations once. */
const COPY_TEXT: Record<Lang, { head: string; open: string; main: string; sub: string; track: Record<Exclude<TrackId, 'all'>, string> }> = {
  en: { head: '[AAV R4] M=Main S=Sub', open: 'Open', main: 'M', sub: 'S', track: { register: 'Reg', battle: 'Bat' } },
  ko: { head: '[AAV R4 담당] 메=메인 서=서브', open: '미배정', main: '메', sub: '서', track: { register: '등록', battle: '전투' } },
  es: { head: '[AAV R4] P=Principal S=Suplente', open: 'Sin asignar', main: 'P', sub: 'S', track: { register: 'Ins', battle: 'Bat' } },
}

/**
 * Short chat text from SAVED data only — one line per assigned track
 * (`BT1: M Alpha / S Bravo, Charlie`), then every unassigned track on one
 * `Open:` line. Staff notes are never included.
 */
export function copyText(d: R4Data, lang: Lang) {
  const c = COPY_TEXT[lang]
  const lines: string[] = []
  const open: string[] = []
  for (const x of activeDuties(d))
    for (const t of tracksOf(x)) {
      const head = t === 'all' ? x.code : `${x.code} ${c.track[t]}`
      const main = mainOf(d, x.id, t)
      const subs = subsOf(d, x.id, t)
      if (!main && !subs.length) {
        open.push(head)
        continue
      }
      const parts = [`${c.main} ${main ? main.nickname : '-'}`]
      if (subs.length) parts.push(`${c.sub} ${subs.map((m) => m.nickname).join(', ')}`)
      lines.push(`${head}: ${parts.join(' / ')}`)
    }
  if (open.length) lines.push(`${c.open}: ${open.join(', ')}`)
  return [c.head, ...lines].join('\n')
}

/** What anyone without edit rights may see: no staff notes. */
export const publicView = (d: R4Data): R4Data => ({ ...d, duties: d.duties.map(({ notes, ...rest }) => rest) })
