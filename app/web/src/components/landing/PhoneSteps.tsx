import { useEffect, useRef, useState } from 'react'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { LogoMark } from '../Logo'

const STEP_MS = 4000

// "How it works": three steps beside a phone held at a fixed tilt. The phone's
// screen shows the active step. Steps advance on a timer while the section is
// on screen; clicking a step jumps to it and restarts the timer.
export function PhoneSteps() {
  const { t, num } = usePreferences()
  const [step, setStep] = useState(0)
  const [visible, setVisible] = useState(false)
  const [cycle, setCycle] = useState(0)
  const sectionRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = sectionRef.current
    if (!el || typeof IntersectionObserver === 'undefined') {
      setVisible(true)
      return
    }
    const io = new IntersectionObserver((entries) => setVisible(entries.some((e) => e.isIntersecting)), {
      threshold: 0.3,
    })
    io.observe(el)
    return () => io.disconnect()
  }, [])

  useEffect(() => {
    if (!visible) return
    const id = window.setInterval(() => setStep((s) => (s + 1) % 3), STEP_MS)
    return () => window.clearInterval(id)
  }, [visible, cycle])

  const pick = (i: number) => {
    setStep(i)
    setCycle((c) => c + 1)
  }

  return (
    <div ref={sectionRef} className="grid grid-cols-[repeat(auto-fit,minmax(min(420px,100%),1fr))] items-center gap-14">
      <div className="flex min-w-0 flex-col gap-7">
        <h2 className="m-0 font-display text-[clamp(48px,6vw,84px)] leading-[0.9] font-normal">{t.landing.howTitle}</h2>
        <ol className="m-0 flex list-none flex-col gap-2.5 p-0">
          {t.landing.steps.map((s, i) => {
            const on = step === i
            return (
              <li key={s.title}>
                <button
                  type="button"
                  aria-current={on ? 'step' : undefined}
                  onClick={() => pick(i)}
                  className={`flex w-full items-start gap-[18px] rounded-[18px] border px-5 py-[18px] text-left transition-colors ${
                    on ? 'border-line bg-raised' : 'border-transparent hover:bg-raised/60'
                  }`}
                >
                  <span className={`font-display text-[44px] leading-[0.8] ${on ? 'text-accent' : 'text-line-strong'}`}>
                    0{i + 1}
                  </span>
                  <span className="flex flex-col gap-1">
                    <span className="text-[17px] font-semibold text-ink">{s.title}</span>
                    <span className="text-[14.5px] leading-[1.55] text-sub">{s.body}</span>
                  </span>
                </button>
              </li>
            )
          })}
        </ol>
      </div>

      <div className="flex min-w-0 justify-center [perspective:1400px]">
        <div
          role="img"
          aria-label={t.landing.phoneLabel}
          className="box-border h-[612px] w-[300px] rounded-[48px] border border-[#0b0b0c] bg-[#0b0b0c] p-3 shadow-[30px_40px_60px_var(--shadow)] [transform:rotateY(-16deg)_rotateX(6deg)_rotateZ(1deg)] dark:border-line-strong"
        >
          <div className="relative flex h-full w-full flex-col overflow-hidden rounded-[37px] bg-page text-ink">
            <div className="absolute top-2.5 left-1/2 h-6 w-[90px] -translate-x-1/2 rounded-full bg-[#0b0b0c]" />

            {step === 0 && (
              <div key="s0" className="screen-in flex flex-1 flex-col gap-4 px-[22px] pt-16 pb-[26px]">
                <LogoMark size={52} />
                <span className="font-display text-[40px] leading-[0.9]">{t.landing.ph1Title}</span>
                <span className="text-[13.5px] leading-normal text-sub">{t.landing.ph1Body}</span>
                <span className="mt-auto flex h-[46px] items-center justify-center rounded-full bg-accent text-[14px] font-semibold text-on-accent">
                  {t.landing.ph1Cta}
                </span>
                <span className="flex items-center justify-center gap-1.5 text-[12px] text-muted">
                  <Icon name="lock" size={13} />
                  {t.common.readOnly}
                </span>
              </div>
            )}

            {step === 1 && (
              <div key="s1" className="screen-in flex flex-1 flex-col gap-4 px-[22px] pt-16 pb-[26px]">
                <span className="font-display text-[36px] leading-[0.9]">{t.landing.ph2Title}</span>
                <div className="h-1.5 overflow-hidden rounded-full bg-surface">
                  <div className="h-full w-[52%] bg-accent" />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    [640, t.landing.phEmails],
                    [96, t.landing.phFiles],
                    [410, t.landing.phLinks],
                  ].map(([n, label]) => (
                    <div key={label} className="flex flex-col rounded-xl bg-surface p-2.5">
                      <span className="font-display text-[28px] leading-none">{num(n as number)}</span>
                      <span className="text-[11px] text-muted">{label}</span>
                    </div>
                  ))}
                </div>
                <div className="flex flex-col">
                  {t.landing.phRows.map((row) => (
                    <div key={row} className="flex items-center gap-2.5 border-b border-line py-2.5 text-[12.5px]">
                      <span className="flex h-[18px] w-[18px] flex-none items-center justify-center rounded-full bg-ok-soft text-ok">
                        <Icon name="check" size={12} />
                      </span>
                      <span className="truncate">{row}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {step === 2 && (
              <div key="s2" className="screen-in flex flex-1 flex-col gap-3 px-4 pt-14 pb-4">
                <div className="max-w-[85%] self-end rounded-[16px_16px_4px_16px] bg-inv px-[13px] py-[9px] text-[13px] leading-[1.45] text-on-inv">
                  {t.landing.phQ}
                </div>
                <p className="m-0 text-[13px] leading-[1.55]">
                  {t.landing.phA}{' '}
                  <span className="rounded-[5px] bg-accent-soft px-[5px] font-mono text-[10.5px] text-accent-soft-ink">1</span>
                </p>
                <div className="flex flex-col gap-0.5 rounded-xl border border-line px-3 py-2.5">
                  <span className="text-[11px] text-muted">
                    <span className="font-mono text-accent-text">1</span> · {t.landing.attachment}
                  </span>
                  <span className="text-[12.5px] font-semibold">Invoice-2041.pdf</span>
                  <span className="text-[11.5px] text-muted">studionorte.co · 12 Nov</span>
                </div>
                <div className="mt-auto flex items-center gap-1.5 rounded-full border border-line-strong py-1 pr-1 pl-3.5">
                  <span className="flex-1 text-[12.5px] text-muted">{t.landing.ask}</span>
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-accent text-on-accent">
                    <Icon name="arrow_upward" size={16} />
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
