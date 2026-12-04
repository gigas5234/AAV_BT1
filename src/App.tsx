import { useCallback, useEffect, useRef, useState } from 'react'
import { LangProvider, translate, type Lang } from './i18n'
import { loadLang, saveLang } from './langStore'
import { BEARTRAP_ACCENT, BEARTRAP_SECTIONS, SHOW_BEAR_DISCUSSION, eventMeta, type BearSection, type EventId, type Screen } from './events'
import MainLanding from './components/MainLanding'
import EventHome from './components/EventHome'
import EventView from './components/EventView'
import EventBottomBar from './components/EventBottomBar'
import GuideTab from './components/GuideTab'
import SlotsTab from './components/SlotsTab'
import CalcTab from './components/CalcTab'
import DeployTab from './components/DeployTab'
import KvkCastle, { KVK_ACCENT } from './components/KvkCastle'
import BearDiscussion from './components/BearDiscussion'
import PromoPage from './components/PromoPage'
import { PROMO_PATH, promoLive } from './data/promo'
import R4Management from './components/R4Management'

/** A shared `/event` link opens the event page directly, skipping the landing. */
const atPromo = () => location.pathname.replace(/\/+$/, '') === PROMO_PATH
/** `/management` (R4 Management) is shared among staff the same way. */
const R4_PATH = '/management'
const atR4 = () => location.pathname.replace(/\/+$/, '') === R4_PATH

export default function App() {
  const [started, setStarted] = useState(() => atR4() || (atPromo() && promoLive()))
  const [screen, setScreen] = useState<Screen>(() => (atR4() ? 'r4' : atPromo() && promoLive() ? 'promo' : 'home'))
  // unsaved R4 edits — leaving the page asks first
  const r4Dirty = useRef(false)
  const setR4Dirty = useCallback((d: boolean) => {
    r4Dirty.current = d
  }, [])
  const [tab, setTab] = useState<BearSection>(BEARTRAP_SECTIONS[0])
  const [eventSection, setEventSection] = useState<string>('overview')
  const [lang, setLangState] = useState<Lang>(loadLang)
  const setLang = (l: Lang) => {
    setLangState(l)
    saveLang(l)
  }

  // `/event` is the only screen with its own URL. Keep the address bar in step
  // with it so the link can be shared and the phone's back button works.
  useEffect(() => {
    if (atPromo() && !promoLive()) history.replaceState(null, '', '/')
    const onPop = () => {
      // back/forward away from R4 with unsaved edits: ask, and stay if declined
      if (r4Dirty.current && !atR4()) {
        if (!window.confirm(translate(loadLang(), 'r4.leave'))) {
          history.pushState(null, '', R4_PATH)
          return
        }
        r4Dirty.current = false
      }
      if (atR4()) {
        setStarted(true)
        setScreen('r4')
      } else if (atPromo() && promoLive()) {
        setStarted(true)
        setScreen('promo')
      } else setScreen((s) => (s === 'promo' || s === 'r4' ? 'home' : s))
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])
  const openPromo = () => {
    if (!atPromo()) history.pushState(null, '', PROMO_PATH)
    setScreen('promo')
  }
  const leavePromo = () => {
    if (atPromo()) history.pushState(null, '', '/')
    setScreen('home')
  }
  const openR4 = () => {
    if (!atR4()) history.pushState(null, '', R4_PATH)
    setScreen('r4')
  }
  const leaveR4 = () => {
    if (r4Dirty.current && !window.confirm(translate(lang, 'r4.leave'))) return
    r4Dirty.current = false
    if (atR4()) history.pushState(null, '', '/')
    setScreen('home')
  }

  const openEvent = (id: EventId) => {
    setEventSection(eventMeta(id).sections[0] ?? '')
    setScreen(id)
  }

  // red dot on Viking's "Key tips" tab until it's opened once
  const [vkKeySeen, setVkKeySeen] = useState(() => {
    try {
      return localStorage.getItem('aav-bt1:vk-key-seen') === '1'
    } catch {
      return false
    }
  })
  const selectSection = (id: string) => {
    setEventSection(id)
    if (screen === 'viking' && id === 'key' && !vkKeySeen) {
      setVkKeySeen(true)
      try {
        localStorage.setItem('aav-bt1:vk-key-seen', '1')
      } catch {
        /* ignore */
      }
    }
  }

  if (!started)
    return (
      <LangProvider lang={lang}>
        <MainLanding onStart={() => setStarted(true)} />
      </LangProvider>
    )

  if (screen === 'home')
    return (
      <LangProvider lang={lang}>
        <div className="scroll-dark mx-auto h-[100dvh] max-w-[480px] overflow-y-auto bg-[#0b1220]">
          <EventHome
            lang={lang}
            onSetLang={setLang}
            onBearTrap={() => setScreen('beartrap')}
            onDeploy={() => setScreen('deploy')}
            onKvkCastle={() => setScreen('kvkcastle')}
            onPromo={openPromo}
            onOpenEvent={openEvent}
            onR4={openR4}
          />
        </div>
      </LangProvider>
    )

  const goHome = () => setScreen('home')

  // R4 Management — staff duty assignments (/management)
  if (screen === 'r4')
    return (
      <LangProvider lang={lang}>
        <div key="r4" className="evententer relative mx-auto flex h-[100dvh] max-w-[480px] flex-col bg-[#0b1220] md:max-w-[880px]">
          <main className="no-scrollbar flex-1 overflow-y-auto">
            <R4Management onDirtyChange={setR4Dirty} />
          </main>
          <EventBottomBar items={[]} active="" accent={BEARTRAP_ACCENT} onSelect={() => {}} onHome={leaveR4} />
        </div>
      </LangProvider>
    )

  if (screen === 'promo')
    return (
      <LangProvider lang={lang}>
        <div key="promo" className="evententer scroll-dark mx-auto h-[100dvh] max-w-[480px] overflow-y-auto bg-[#0b1220]">
          <PromoPage lang={lang} onSetLang={setLang} onHome={leavePromo} />
        </div>
      </LangProvider>
    )

  // Deployment simulator — its own screen, opened from the home list
  if (screen === 'deploy') {
    return (
      <LangProvider lang={lang}>
        <div key="deploy" className="evententer relative mx-auto flex h-[100dvh] max-w-[480px] flex-col bg-[#0b1220]">
          <main className="no-scrollbar flex-1 overflow-y-auto">
            <DeployTab />
          </main>
          <EventBottomBar items={[]} active="" accent={BEARTRAP_ACCENT} onSelect={() => {}} onHome={goHome} />
        </div>
      </LangProvider>
    )
  }

  // KvK Castle Battle — strategy page, opened from the home list (under the simulator)
  if (screen === 'kvkcastle') {
    return (
      <LangProvider lang={lang}>
        <div key="kvkcastle" className="evententer relative mx-auto flex h-[100dvh] max-w-[480px] flex-col bg-[#0b1220]">
          <main className="no-scrollbar flex-1 overflow-y-auto">
            <KvkCastle />
          </main>
          <EventBottomBar items={[]} active="" accent={KVK_ACCENT} onSelect={() => {}} onHome={goHome} />
        </div>
      </LangProvider>
    )
  }

  // an event (not Bear Trap): its own bottom bar of sections
  if (screen !== 'beartrap') {
    const meta = eventMeta(screen)
    return (
      <LangProvider lang={lang}>
        <div key={screen} className="evententer mx-auto flex h-[100dvh] max-w-[480px] flex-col bg-[#0b1220]">
          <main className="no-scrollbar flex-1 overflow-y-auto">
            <EventView eventId={screen} section={eventSection} />
          </main>
          <EventBottomBar
            items={meta.sections.map((s) => ({ id: s, labelKey: `sec.${s}` }))}
            active={eventSection}
            accent={meta.accent}
            dots={screen === 'viking' && !vkKeySeen ? ['key'] : []}
            onSelect={selectSection}
            onHome={goHome}
          />
        </div>
      </LangProvider>
    )
  }

  // Bear Trap — guide, quick slots and calculator in the bottom bar
  return (
    <LangProvider lang={lang}>
      <div key="beartrap" className="evententer relative mx-auto flex h-[100dvh] max-w-[480px] flex-col bg-[#0b1220]">
        <main className="no-scrollbar flex-1 overflow-y-auto">
          <div key={tab} className="tabfade">
            {tab === 'guide' && <GuideTab />}
            {tab === 'slots' && <SlotsTab />}
            {tab === 'calc' && <CalcTab />}
          </div>
        </main>

        {/* alliance discussion note — a floating button so it doesn't cost a tab */}
        {SHOW_BEAR_DISCUSSION && <BearDiscussion />}

        <EventBottomBar
          items={BEARTRAP_SECTIONS.map((s) => ({ id: s, labelKey: `tab.${s}` }))}
          active={tab}
          accent={BEARTRAP_ACCENT}
          onSelect={(id) => setTab(id as BearSection)}
          onHome={goHome}
        />
      </div>
    </LangProvider>
  )
}
