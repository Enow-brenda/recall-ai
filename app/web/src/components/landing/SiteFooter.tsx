import { Link } from 'react-router-dom'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { LogoMark, Seal } from '../Logo'
import { PAGE_CONTAINER } from '../../layout/pageContainer'

export const SITE_DOMAIN = 'recall.cod-alchemists.dev'

const container = PAGE_CONTAINER
const linkClass = 'text-[14px] text-[#d2d2d7] no-underline transition-colors hover:text-white'

// The footer is dark in both themes, so it uses fixed colors instead of tokens.
export function SiteFooter({ onStart }: { onStart: () => void }) {
  const { t } = usePreferences()

  const columns = [
    {
      title: t.landing.footProduct,
      links: [
        { label: t.landing.navFeatures, href: '/#features' },
        { label: t.landing.navHow, href: '/#how' },
        { label: t.landing.navSecurity, href: '/#security' },
        { label: t.landing.navPricing, href: '/#pricing' },
      ],
    },
    {
      title: t.landing.footSupport,
      links: [{ label: t.landing.footContact, href: '/#contact' }],
    },
    {
      title: t.landing.footLegal,
      links: [
        { label: t.landing.privacy, href: '/privacy' },
        { label: t.landing.terms, href: '/terms' },
      ],
    },
  ]

  return (
    <footer className="overflow-hidden bg-[#0b0b0c] text-[#f5f5f7]">
      <div className={`${container} flex flex-col gap-16 pt-20`}>
        {/* Closing call to action */}
        <div className="flex flex-wrap items-end justify-between gap-8">
          <div className="flex max-w-[760px] flex-col gap-5">
            <h2 className="m-0 font-display text-[clamp(56px,8vw,120px)] leading-[0.86] font-normal text-balance">
              {t.landing.footTitle}
            </h2>
            <p className="m-0 max-w-[520px] text-[17px] leading-relaxed text-[#a1a1a6]">{t.landing.footLede}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={onStart}
              className="flex h-[50px] items-center gap-2.5 rounded-full bg-accent px-[26px] text-[15.5px] font-semibold text-on-accent transition-colors hover:bg-accent-hover"
            >
              <Icon name="mail" size={19} />
              {t.landing.ctaPrimary}
            </button>
            <button
              type="button"
              onClick={onStart}
              className="flex h-[50px] items-center rounded-full border border-[#4a4a4f] px-[26px] text-[15.5px] font-medium text-[#f5f5f7] transition-colors hover:border-[#a1a1a6]"
            >
              {t.landing.footSignIn}
            </button>
          </div>
        </div>

        {/* Brand and link columns */}
        <div className="grid grid-cols-1 gap-x-10 gap-y-12 border-t border-[#2c2c30] pt-14 sm:grid-cols-3 lg:grid-cols-[minmax(0,2fr)_repeat(3,minmax(0,1fr))]">
          <div className="flex flex-col gap-5 sm:col-span-3 lg:col-span-1 lg:max-w-[380px]">
            <span className="flex items-center gap-3 text-[#f5f5f7]">
              <LogoMark size={44} paperColor="#0b0b0c" insideColor="#4a4a4f" />
              <span className="pt-1 font-display text-[40px] leading-none tracking-[0.02em]">Recall</span>
            </span>
            <p className="m-0 text-[15px] leading-relaxed text-[#a1a1a6]">{t.landing.footTagline}</p>
            <a
              href={`https://${SITE_DOMAIN}`}
              className="inline-flex items-center gap-2 self-start rounded-full border border-[#2c2c30] bg-[#161618] px-3.5 py-2 font-mono text-[13px] text-[#f5f5f7] no-underline transition-colors hover:border-[#4a4a4f]"
            >
              <span className="h-2 w-2 rounded-full bg-accent" />
              {SITE_DOMAIN}
            </a>
          </div>
          {columns.map((col) => (
            <nav key={col.title} aria-label={col.title} className="flex flex-col gap-3.5">
              <span className="font-mono text-[11.5px] tracking-[0.1em] text-[#6e6e73] uppercase">{col.title}</span>
              {col.links.map((l) =>
                l.href.includes('#') ? (
                  <a key={l.label} href={l.href} className={linkClass}>
                    {l.label}
                  </a>
                ) : (
                  <Link key={l.label} to={l.href} className={linkClass}>
                    {l.label}
                  </Link>
                ),
              )}
            </nav>
          ))}
        </div>
      </div>

      {/* Oversized wordmark, sealed like the logo */}
      <div className={`${container} select-none`} aria-hidden="true">
        <div className="relative flex items-end pt-10">
          <span className="font-display text-[clamp(120px,27vw,380px)] leading-[0.78] tracking-[0.01em] text-[#161618]">
            Recall
          </span>
          <Seal size={64} className="mb-[3%] ml-3 shrink-0 max-sm:hidden" />
        </div>
      </div>

      <div className="border-t border-[#2c2c30]">
        <div className={`${container} flex flex-wrap items-center justify-between gap-4 py-6 text-[13px] text-[#a1a1a6]`}>
          <span>
            © 2026 Recall · {t.landing.footMadeBy}
          </span>
          <span className="font-mono text-[12.5px] text-[#6e6e73]">{SITE_DOMAIN}</span>
          <button
            type="button"
            onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
            className="flex items-center gap-1.5 text-[#d2d2d7] transition-colors hover:text-white"
          >
            {t.landing.footTop}
            <Icon name="arrow_upward" size={15} />
          </button>
        </div>
      </div>
    </footer>
  )
}
