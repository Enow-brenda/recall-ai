import { useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LOGIN_URL } from '../api/config'
import { USE_MOCK_API } from '../api/client'
import { usePreferences } from '../context/PreferencesContext'
import { LEGAL } from '../i18n/legal'
import type { LegalKind } from '../i18n/legal'
import { Logo } from '../components/Logo'
import { LanguageSwitch, ThemeToggle } from '../components/Controls'
import { SiteFooter } from '../components/landing/SiteFooter'
import { PAGE_CONTAINER } from '../layout/pageContainer'

export function Legal({ kind }: { kind: LegalKind }) {
  const { lang, t } = usePreferences()
  const navigate = useNavigate()
  const doc = LEGAL[kind][lang]

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [kind])

  const goToApp = () => {
    if (USE_MOCK_API) navigate('/auth/callback')
    else window.location.href = LOGIN_URL
  }

  return (
    <div className="min-h-screen bg-page text-ink">
      <header className="border-b border-line">
        <div className={`${PAGE_CONTAINER} flex flex-wrap items-center justify-between gap-4 py-4`}>
          <Link to="/" className="text-ink no-underline">
            <Logo size={34} />
          </Link>
          <div className="flex items-center gap-2.5">
            <LanguageSwitch />
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="mx-auto flex max-w-[760px] flex-col gap-10 px-4 pt-16 pb-24 sm:px-8">
        <div className="flex flex-col gap-4">
          <span className="font-mono text-[12px] tracking-[0.08em] text-muted uppercase">{doc.updated}</span>
          <h1 className="m-0 font-display text-[clamp(52px,7vw,88px)] leading-[0.9] font-normal">{doc.title}</h1>
          <p className="m-0 text-[17px] leading-relaxed text-sub">{doc.intro}</p>
          <nav aria-label={doc.title} className="flex gap-4 text-[14px]">
            <Link to="/privacy" aria-current={kind === 'privacy' ? 'page' : undefined} className={kind === 'privacy' ? 'text-ink' : 'text-muted'}>
              {t.landing.privacy}
            </Link>
            <Link to="/terms" aria-current={kind === 'terms' ? 'page' : undefined} className={kind === 'terms' ? 'text-ink' : 'text-muted'}>
              {t.landing.terms}
            </Link>
          </nav>
        </div>

        {doc.sections.map((section, i) => (
          <section key={section.title} className="flex flex-col gap-3 border-t border-line pt-6">
            <h2 className="m-0 flex items-baseline gap-3 text-[20px] font-semibold">
              <span className="font-mono text-[12px] text-muted">{String(i + 1).padStart(2, '0')}</span>
              {section.title}
            </h2>
            {section.paragraphs.map((p) => (
              <p key={p} className="m-0 text-[16px] leading-[1.7] text-sub">
                {p}
              </p>
            ))}
          </section>
        ))}
      </main>

      <SiteFooter onStart={goToApp} />
    </div>
  )
}
