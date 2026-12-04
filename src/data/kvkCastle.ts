// KvK Castle Battle — battle strategy page (home → right under the troop simulator).
//
// HOW TO EDIT
//  - Formations: `FORMATIONS` below (heroes are ids — names come from HERO_NAME,
//    card art from assets/heroes/cards/<id>.webp when it exists).
//  - Text: `ko` / `en` / `es` blocks in kvkCastleContent. Keep the three in step.
//  - Extra sections (bullets / note / warn / image) go in `sections` — they show
//    under the attack/defense formation. Empty `points` shows "being written".
import { type Lang } from '../i18n'
import { type HeroClass } from './simHeroes'

export type Side = 'attack' | 'defense'

/** Optional top banner picture (e.g. `import hero from '../assets/kvk/castle.webp'`). Hidden while null. */
export const KVK_HERO_IMAGE: string | null = null

export type KvkSection = {
  id: string
  title: string
  body?: string
  points: string[]
  note?: string
  warn?: string
  image?: string
  imageAlt?: string
}

/** Hero names per language. Saul is "사울" here, as the alliance calls him. */
export const HERO_NAME: Record<string, Record<Lang, string>> = {
  amadeus: { ko: '아마데우스', en: 'Amadeus', es: 'Amadeus' },
  petra: { ko: '페트라', en: 'Petra', es: 'Petra' },
  rosa: { ko: '로사', en: 'Rosa', es: 'Rosa' },
  chenko: { ko: '첸코', en: 'Chenko', es: 'Chenko' },
  amane: { ko: '아마네', en: 'Amane', es: 'Amane' },
  alcar: { ko: '알카르', en: 'Alcar', es: 'Alcar' },
  margot: { ko: '마고', en: 'Margot', es: 'Margot' },
  saul: { ko: '사울', en: 'Saul', es: 'Saul' },
  hilde: { ko: '힐데', en: 'Hilde', es: 'Hilde' },
  eric: { ko: '에릭', en: 'Eric', es: 'Eric' },
  jaeger: { ko: '예거', en: 'Jaeger', es: 'Jaeger' },
}

type Stat = 'lethality' | 'attack' | 'defense' | 'health' | 'enemyAttack'
export type Effect = { stat: Stat; pct: number }
export type Joiner = { hero: string; count: number; effects: Effect[] }
export type Formation = {
  leader: { cls: HeroClass; hero: string }[]
  joiners: Joiner[]
  /** infantry / cavalry / archer, in % */
  ratio: [number, number, number]
}

export const FORMATIONS: Record<Side, Formation> = {
  attack: {
    leader: [
      { cls: 'inf', hero: 'amadeus' },
      { cls: 'cav', hero: 'petra' },
      { cls: 'arc', hero: 'rosa' },
    ],
    joiners: [
      { hero: 'chenko', count: 2, effects: [{ stat: 'lethality', pct: 25 }] },
      { hero: 'amane', count: 2, effects: [{ stat: 'attack', pct: 25 }] },
    ],
    ratio: [48, 4, 48],
  },
  defense: {
    leader: [
      { cls: 'inf', hero: 'alcar' },
      { cls: 'cav', hero: 'margot' },
      { cls: 'arc', hero: 'saul' },
    ],
    joiners: [
      { hero: 'hilde', count: 2, effects: [{ stat: 'attack', pct: 15 }, { stat: 'defense', pct: 10 }] },
      { hero: 'saul', count: 1, effects: [{ stat: 'defense', pct: 10 }, { stat: 'health', pct: 15 }] },
      { hero: 'eric', count: 1, effects: [{ stat: 'enemyAttack', pct: -20 }] },
    ],
    ratio: [60, 40, 0],
  },
}

export type KvkContent = {
  title: string
  intro: string
  side: Record<Side, { tab: string; title: string; sub: string; leaderTitle: string; leaderNote?: string; joinerTitle: string; joinerNote: string; ratioTitle: string; ratioNote: string; tips: string[] }>
  head: { cls: string; hero: string; count: string; effect: string }
  cls: Record<HeroClass, string>
  stat: Record<Stat, string>
  people: (n: number) => string
  sections: KvkSection[]
}

const ko: KvkContent = {
  title: 'KvK 캐슬전',
  intro: '최강 왕국(KvK) 캐슬 전투 편성입니다. 공격 집결과 방어 주둔을 나눠 확인하세요.',
  side: {
    attack: {
      tab: '공격 집결',
      title: '공격 집결',
      sub: 'Attack Rally',
      leaderTitle: '집결장 영웅',
      leaderNote: '보병 영웅은 아마데우스를 우선 사용합니다.',
      joinerTitle: '집결원 영웅',
      joinerNote: '최초 적용되는 참여 영웅 스킬 4개를 기준으로 합니다.',
      ratioTitle: '병력 비율',
      ratioNote: '집결장과 집결원 모두 같은 비율을 권장합니다.',
      tips: ['첸코 2 : 아마네 2 조합이 기본입니다.', '집결장의 원정 스킬과 상대 편성에 따라 3:1 또는 1:3으로 바꿀 수 있습니다.'],
    },
    defense: {
      tab: '방어 주둔',
      title: '방어 주둔',
      sub: 'Defense Garrison',
      leaderTitle: '방어 집결장 영웅',
      joinerTitle: '방어 집결원 영웅',
      joinerNote: '최초 적용되는 참여 영웅 스킬 4개를 기준으로 합니다.',
      ratioTitle: '병력 비율',
      ratioNote: '집결장과 집결원 모두 같은 비율을 권장합니다.',
      tips: ['방어 편성에서는 궁병 병력을 쓰지 않습니다.', '궁병 영웅(사울 또는 예거)은 사용합니다.'],
    },
  },
  head: { cls: '병종', hero: '영웅', count: '인원', effect: '효과' },
  cls: { inf: '보병', cav: '기병', arc: '궁병' },
  stat: { lethality: '파괴력', attack: '공격력', defense: '방어력', health: '체력', enemyAttack: '적 공격력' },
  people: (n) => `${n}명`,
  sections: [],
}

const en: KvkContent = {
  title: 'KvK Castle Battle',
  intro: 'KvK castle battle formations. Check the attack rally and the defense garrison separately.',
  side: {
    attack: {
      tab: 'Attack Rally',
      title: 'Attack Rally',
      sub: '공격 집결',
      leaderTitle: 'Rally Leader heroes',
      leaderNote: 'For infantry, use Amadeus first.',
      joinerTitle: 'Rally Joiner heroes',
      joinerNote: 'Based on the first 4 joiner hero skills that apply.',
      ratioTitle: 'Troop Formation',
      ratioNote: 'Leader and joiners should all use the same ratio.',
      tips: ['Default: Chenko 2 : Amane 2.', 'Switch to 3:1 or 1:3 depending on the leader’s expedition skills and the enemy formation.'],
    },
    defense: {
      tab: 'Defense Garrison',
      title: 'Defense Garrison',
      sub: '방어 주둔',
      leaderTitle: 'Garrison Leader heroes',
      joinerTitle: 'Garrison Joiner heroes',
      joinerNote: 'Based on the first 4 joiner hero skills that apply.',
      ratioTitle: 'Troop Formation',
      ratioNote: 'Leader and joiners should all use the same ratio.',
      tips: ['No archer troops in the defense formation.', 'Archer heroes (Saul or Jaeger) are still used.'],
    },
  },
  head: { cls: 'Type', hero: 'Hero', count: 'Count', effect: 'Effect' },
  cls: { inf: 'Infantry', cav: 'Cavalry', arc: 'Archer' },
  stat: { lethality: 'Lethality', attack: 'Attack', defense: 'Defense', health: 'Health', enemyAttack: 'Enemy Attack' },
  people: (n) => `×${n}`,
  sections: [],
}

const es: KvkContent = {
  title: 'Batalla del Castillo KvK',
  intro: 'Formaciones para la batalla del castillo en KvK. Revisa por separado la concentración de ataque y la guarnición de defensa.',
  side: {
    attack: {
      tab: 'Ataque',
      title: 'Concentración de ataque',
      sub: 'Attack Rally',
      leaderTitle: 'Héroes del líder',
      leaderNote: 'En infantería, usa primero a Amadeus.',
      joinerTitle: 'Héroes de los participantes',
      joinerNote: 'Según las 4 primeras habilidades de héroes participantes que se aplican.',
      ratioTitle: 'Proporción de tropas',
      ratioNote: 'Líder y participantes deben usar la misma proporción.',
      tips: ['Base: Chenko 2 : Amane 2.', 'Cambia a 3:1 o 1:3 según las habilidades de expedición del líder y la formación enemiga.'],
    },
    defense: {
      tab: 'Defensa',
      title: 'Guarnición de defensa',
      sub: 'Defense Garrison',
      leaderTitle: 'Héroes del líder de guarnición',
      joinerTitle: 'Héroes de los participantes',
      joinerNote: 'Según las 4 primeras habilidades de héroes participantes que se aplican.',
      ratioTitle: 'Proporción de tropas',
      ratioNote: 'Líder y participantes deben usar la misma proporción.',
      tips: ['En defensa no se usan tropas de arqueros.', 'Los héroes arqueros (Saul o Jaeger) sí se usan.'],
    },
  },
  head: { cls: 'Tipo', hero: 'Héroe', count: 'Cant.', effect: 'Efecto' },
  cls: { inf: 'Infantería', cav: 'Caballería', arc: 'Arqueros' },
  stat: { lethality: 'Letalidad', attack: 'Ataque', defense: 'Defensa', health: 'Salud', enemyAttack: 'Ataque enemigo' },
  people: (n) => `×${n}`,
  sections: [],
}

export function kvkCastleContent(lang: Lang): KvkContent {
  return lang === 'ko' ? ko : lang === 'es' ? es : en
}

export const effectText = (c: KvkContent, e: Effect) => `${c.stat[e.stat]} ${e.pct > 0 ? '+' : ''}${e.pct}%`
