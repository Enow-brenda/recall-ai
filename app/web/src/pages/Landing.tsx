import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api, USE_MOCK_API } from '../api/client'
import { LOGIN_URL } from '../api/config'
import { SupportRequestDto } from '../api/dto/supportDto'
import { useAuth } from '../context/AuthContext'
import { usePreferences } from '../context/PreferencesContext'
import { Icon } from '../components/Icon'
import { InstallAppButton } from '../components/InstallAppButton'
import { Logo } from '../components/Logo'
import { LanguageSwitch, Spinner, ThemeToggle } from '../components/Controls'
import { HeroEnvelope } from '../components/landing/HeroEnvelope'
import { FeatureLetters } from '../components/landing/FeatureLetters'
import { PhoneSteps } from '../components/landing/PhoneSteps'
import { PAGE_CONTAINER } from '../layout/pageContainer'
import { SiteFooter } from '../components/landing/SiteFooter'
import { TestTeamSection } from '../components/landing/TestTeamSection'

// Live sources first.
const SOURCES = ['Gmail', 'Telegram', 'Outlook', 'WhatsApp', 'IMAP']
const LIVE_SOURCES = new Set(['Gmail', 'Telegram'])

const sectionTitle = 'm-0 font-display text-[clamp(48px,6vw,84px)] leading-[0.9] font-normal'
const container = PAGE_CONTAINER
const field =
  'h-[46px] rounded-xl border border-line-strong bg-raised px-4 text-[15px] text-ink outline-none transition-colors placeholder:text-muted focus:border-ink'

export function Landing() {
  const navigate = useNavigate()
  const { isAuthenticated, loading } = useAuth()
  const { t } = usePreferences()
  const [contact, setContact] = useState({ name: '', email: '', message: '' })
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sent, setSent] = useState(false)
  const location = useLocation()

  // Footer links from other pages land on /#section: scroll to it.
  useEffect(() => {
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView()
  }, [location.hash])

  // Mock mode is always "signed in"; keep the landing page reachable there.
  if (!USE_MOCK_API && !loading && isAuthenticated) return <Navigate to="/chat" replace />

  const goToApp = () => {
    if (USE_MOCK_API) {
      navigate('/auth/callback')
    } else {
      window.location.href = LOGIN_URL
    }
  }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    if (!contact.message.trim()) return
    setSending(true)
    setError(null)
    try {
      await api.support.send(new SupportRequestDto(contact.message.trim(), contact.name.trim(), contact.email.trim()))
      setContact({ name: '', email: '', message: '' })
      setSent(true)
      window.setTimeout(() => setSent(false), 4000)
    } catch (err) {
      setError(err instanceof Error ? err.message : t.common.somethingWrong)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="min-h-screen bg-page text-ink">
      <header className="border-b border-line bg-page">
        <div className={`${container} flex flex-wrap items-center gap-x-7 gap-y-4 py-4`}>
          <a href="#top" className="text-ink no-underline">
            <Logo size={34} />
          </a>
          <nav aria-label={t.landing.navLabel} className="flex grow flex-wrap gap-6 text-[14px] max-md:hidden">
            <a href="#features" className="text-muted no-underline hover:text-ink">{t.landing.navFeatures}</a>
            <a href="#how" className="text-muted no-underline hover:text-ink">{t.landing.navHow}</a>
            <a href="#security" className="text-muted no-underline hover:text-ink">{t.landing.navSecurity}</a>
            <a href="#pricing" className="text-muted no-underline hover:text-ink">{t.landing.navPricing}</a>
            <a href="#testers" className="text-muted no-underline hover:text-ink">{t.testers.nav}</a>
          </nav>
          <div className="flex items-center gap-2.5 max-md:ml-auto">
            <LanguageSwitch />
            <ThemeToggle />
            <span className="max-sm:hidden">
              <InstallAppButton variant="nav" />
            </span>
            <button
              type="button"
              onClick={goToApp}
              className="flex h-[38px] items-center rounded-full border border-line-strong px-4 text-[14px] font-medium text-ink transition-colors hover:bg-surface"
            >
              {t.common.signIn}
            </button>
          </div>
        </div>
      </header>

      <section id="top" className={`${container} grid grid-cols-[repeat(auto-fit,minmax(min(420px,100%),1fr))] items-center gap-12 pt-[72px] pb-14`}>
        <div className="flex min-w-0 flex-col items-start gap-[26px]">
          <span className="inline-flex items-center gap-2 rounded-full border border-line px-3 py-1.5 text-[12.5px] font-medium text-muted">
            <span className="h-[7px] w-[7px] rounded-full bg-accent" />
            {t.landing.eyebrow}
          </span>
          <h1 className="m-0 font-display text-[clamp(60px,7.4vw,112px)] leading-[0.88] font-normal tracking-[0.005em] text-balance">
            {t.landing.h1a}
            <br />
            <span className="text-muted">{t.landing.h1b}</span>
          </h1>
          <p className="m-0 max-w-[520px] text-[18px] leading-relaxed text-sub">{t.landing.lede}</p>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={goToApp}
              className="flex h-12 items-center gap-2.5 rounded-full bg-accent px-6 text-[15.5px] font-semibold text-on-accent transition-colors hover:bg-accent-hover"
            >
              <Icon name="mail" size={19} />
              {t.landing.ctaPrimary}
            </button>
            <a
              href="#how"
              className="flex h-12 items-center rounded-full bg-inv px-6 text-[15.5px] font-medium text-on-inv no-underline transition-opacity hover:opacity-85"
            >
              {t.landing.ctaSecondary}
            </a>
            <InstallAppButton variant="hero" />
          </div>
          <div className="flex flex-wrap gap-5 text-[13px] text-muted">
            <span className="flex items-center gap-1.5"><Icon name="lock" size={15} />{t.common.readOnly}</span>
            <span className="flex items-center gap-1.5"><Icon name="verified_user" size={15} />{t.landing.trustGoogle}</span>
            <span className="flex items-center gap-1.5"><Icon name="language" size={15} />{t.landing.trustLangs}</span>
          </div>
        </div>
        <HeroEnvelope />
      </section>

      <section id="features" className="border-t border-line">
        <div className={`${container} pt-24 pb-[88px]`}>
          <FeatureLetters />
        </div>
      </section>

      <section id="how" className="border-y border-line bg-surface">
        <div className={`${container} py-24`}>
          <PhoneSteps />
        </div>
      </section>

      <section className={`${container} flex flex-col gap-8 py-24`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h2 className={sectionTitle}>{t.landing.srcTitle}</h2>
          <p className="m-0 max-w-[420px] text-[15px] leading-relaxed text-sub">{t.landing.srcLede}</p>
        </div>
        <div className="grid grid-cols-[repeat(auto-fit,minmax(180px,1fr))] gap-3">
          {SOURCES.map((name) => {
            const live = LIVE_SOURCES.has(name)
            return (
              <div
                key={name}
                className={`flex flex-col gap-3.5 rounded-2xl border border-line p-[18px] ${live ? 'bg-raised' : 'bg-surface'}`}
              >
                <span className="text-[16px] font-semibold">{name}</span>
                <span
                  className={`self-start rounded-full px-[9px] py-[3px] text-[12px] font-medium ${
                    live ? 'bg-ok-soft text-ok' : 'text-muted'
                  }`}
                >
                  {live ? t.landing.live : t.common.comingSoon}
                </span>
              </div>
            )
          })}
        </div>
      </section>

      <section id="security" className="border-t border-line">
        <div className={`${container} grid grid-cols-[repeat(auto-fit,minmax(min(320px,100%),1fr))] gap-12 py-24`}>
          <div className="flex flex-col gap-4">
            <h2 className={sectionTitle}>{t.landing.secTitle}</h2>
            <p className="m-0 max-w-[440px] text-[16px] leading-relaxed text-sub">{t.landing.secLede}</p>
          </div>
          <div className="flex flex-col">
            {t.landing.security.map((s) => (
              <div key={s.title} className="flex gap-4 border-b border-line py-5">
                <span className="mt-[7px] h-2 w-2 flex-none rounded-full bg-accent" />
                <div className="flex flex-col gap-1">
                  <h3 className="m-0 text-[17px] font-semibold">{s.title}</h3>
                  <p className="m-0 text-[15px] leading-relaxed text-sub">{s.body}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="pricing" className="border-t border-line bg-surface">
        <div className={`${container} flex flex-col gap-10 py-24`}>
          <h2 className={sectionTitle}>{t.landing.priceTitle}</h2>
          <div className="grid grid-cols-[repeat(auto-fit,minmax(min(300px,100%),1fr))] gap-5">
            <div className="flex flex-col gap-5 rounded-3xl border border-line bg-raised p-8">
              <div className="flex flex-col gap-1.5">
                <h3 className="m-0 text-[18px] font-semibold">{t.landing.freeName}</h3>
                <span className="font-display text-[64px] leading-[0.9]">{t.landing.freePrice}</span>
              </div>
              <ul className="m-0 flex list-none flex-col gap-2.5 p-0 text-[15px] text-sub">
                {t.landing.freeList.map((li) => (
                  <li key={li} className="flex gap-2.5"><span className="text-ink">—</span>{li}</li>
                ))}
              </ul>
              <button
                type="button"
                onClick={goToApp}
                className="mt-auto flex h-[46px] items-center justify-center rounded-full bg-inv text-[15px] font-medium text-on-inv transition-opacity hover:opacity-85"
              >
                {t.landing.freeCta}
              </button>
            </div>
            <div className="flex flex-col gap-5 rounded-3xl bg-inv p-8 text-on-inv">
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center gap-2.5">
                  <h3 className="m-0 text-[18px] font-semibold">Pro</h3>
                  <span className="rounded-full bg-accent px-[9px] py-[3px] text-[12px] font-semibold text-on-accent">{t.common.comingSoon}</span>
                </div>
                <span className="font-display text-[64px] leading-[0.9]">{t.landing.proPrice}</span>
              </div>
              <ul className="m-0 flex list-none flex-col gap-2.5 p-0 text-[15px]">
                {t.landing.proList.map((li) => (
                  <li key={li} className="flex gap-2.5"><span className="text-accent">—</span>{li}</li>
                ))}
              </ul>
              <a
                href="#contact"
                className="mt-auto flex h-[46px] items-center justify-center rounded-full border border-on-inv-muted text-[15px] font-medium text-on-inv no-underline"
              >
                {t.landing.proCta}
              </a>
            </div>
          </div>
        </div>
      </section>

      <TestTeamSection />

      <section id="contact" className="border-t border-line">
        <div className={`${container} grid grid-cols-[repeat(auto-fit,minmax(min(320px,100%),1fr))] gap-12 py-24`}>
          <div className="flex flex-col gap-4">
            <h2 className={sectionTitle}>{t.landing.contactTitle}</h2>
            <p className="m-0 max-w-[420px] text-[16px] leading-relaxed text-sub">{t.landing.contactLede}</p>
          </div>
          <form onSubmit={(e) => void onSubmit(e)} className="flex flex-col gap-3.5">
            <div className="grid grid-cols-[repeat(auto-fit,minmax(200px,1fr))] gap-3.5">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="c-name" className="text-[13px] font-medium">{t.landing.name}</label>
                <input id="c-name" type="text" placeholder="Jane Doe" value={contact.name} onChange={(e) => setContact({ ...contact, name: e.target.value })} className={field} />
              </div>
              <div className="flex flex-col gap-1.5">
                <label htmlFor="c-email" className="text-[13px] font-medium">{t.landing.email}</label>
                <input id="c-email" type="email" placeholder="jane@example.com" value={contact.email} onChange={(e) => setContact({ ...contact, email: e.target.value })} className={field} />
              </div>
            </div>
            <div className="flex flex-col gap-1.5">
              <label htmlFor="c-msg" className="text-[13px] font-medium">{t.landing.message}</label>
              <textarea
                id="c-msg"
                rows={5}
                required
                placeholder={t.landing.msgPh}
                value={contact.message}
                onChange={(e) => setContact({ ...contact, message: e.target.value })}
                className={`${field} h-auto resize-y py-3.5`}
              />
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="submit"
                disabled={sending}
                className="flex h-[46px] items-center gap-2 rounded-full bg-inv px-[22px] text-[15px] font-medium text-on-inv transition-opacity hover:opacity-85 disabled:opacity-60"
              >
                {sending && <Spinner size={15} />}
                {sending ? t.landing.sending : t.landing.send}
              </button>
              {sent && <span className="flex items-center gap-1.5 text-[14px] text-ok"><Icon name="check_circle" size={16} />{t.landing.sent}</span>}
              {error && <span className="text-[14px] text-danger">{error}</span>}
            </div>
          </form>
        </div>
      </section>

      <SiteFooter onStart={goToApp} />
    </div>
  )
}
