import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { usePreferences } from '../context/PreferencesContext'
import { Icon } from '../components/Icon'
import { Logo, LogoMark } from '../components/Logo'
import { LanguageSwitch, ThemeToggle } from '../components/Controls'

// Keep the screen up at least this long so it reads as a step, not a flash.
const MIN_VISIBLE_MS = 1200

export function AuthCallback() {
  const navigate = useNavigate()
  const { refresh } = useAuth()
  const { t } = usePreferences()
  const [session, setSession] = useState(false)

  useEffect(() => {
    let cancelled = false
    const started = Date.now()
    void (async () => {
      await refresh()
      if (cancelled) return
      setSession(true)
      const wait = Math.max(0, MIN_VISIBLE_MS - (Date.now() - started))
      window.setTimeout(() => {
        if (!cancelled) navigate('/chat', { replace: true })
      }, wait)
    })()
    return () => {
      cancelled = true
    }
  }, [refresh, navigate])

  const steps = [
    { label: t.signin.step1, state: 'done' as const },
    { label: t.signin.step2, state: session ? ('done' as const) : ('active' as const) },
    { label: t.signin.step3, state: session ? ('active' as const) : ('todo' as const) },
  ]

  return (
    <div className="flex min-h-screen flex-col bg-page text-ink">
      <div className="flex items-center justify-between gap-3 px-4 py-5 sm:px-8">
        <Link to="/" className="text-ink no-underline">
          <Logo size={28} />
        </Link>
        <div className="flex items-center gap-2.5">
          <LanguageSwitch />
          <ThemeToggle />
        </div>
      </div>

      <div className="flex flex-1 items-center justify-center p-8">
        <div className="flex w-full max-w-[440px] flex-col items-center gap-6 text-center">
          <div className="flex h-24 w-24 items-center justify-center rounded-[28px] bg-inv text-on-inv">
            <LogoMark size={60} inverted />
          </div>
          <h1 className="m-0 font-display text-[64px] leading-[0.9] font-normal">{t.signin.title}</h1>
          <p className="m-0 text-[16px] leading-relaxed text-sub">{t.signin.body}</p>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface" role="progressbar" aria-label={t.signin.title} aria-valuemin={0} aria-valuemax={100} aria-valuenow={session ? 90 : 60}>
            <div className="h-full rounded-full bg-accent transition-all duration-700" style={{ width: session ? '90%' : '60%' }} />
          </div>
          <ol className="m-0 flex w-full list-none flex-col gap-2.5 p-0 text-left text-[14px]">
            {steps.map((s) => (
              <li key={s.label} className={`flex items-center gap-2.5 ${s.state === 'todo' ? 'text-muted' : 'text-ink'}`}>
                {s.state === 'done' ? (
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-ok-soft text-ok">
                    <Icon name="check" size={13} />
                  </span>
                ) : (
                  <span className={`box-border h-5 w-5 rounded-full border-2 ${s.state === 'active' ? 'border-accent' : 'border-line-strong'}`} />
                )}
                {s.label}
              </li>
            ))}
          </ol>
          <Link to="/" className="text-[14px] text-muted">{t.signin.back}</Link>
        </div>
      </div>
    </div>
  )
}
