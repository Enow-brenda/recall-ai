import { useCallback, useEffect, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { Seal } from '../Logo'

type Phase = 'waiting' | 'playing' | 'done'

const ROTATIONS = ['-14deg', '-5deg', '5deg', '14deg']

// An envelope opens and the four feature cards fly out of it, once, when the
// section scrolls into view. Each card starts at the envelope (offsets are
// measured, so it works at any width) and lands in its grid cell.
export function FeatureLetters() {
  const { t } = usePreferences()
  const stageRef = useRef<HTMLDivElement>(null)
  const envRef = useRef<HTMLDivElement>(null)
  const cardRefs = useRef<(HTMLElement | null)[]>([])
  const [phase, setPhase] = useState<Phase>('waiting')
  const [offsets, setOffsets] = useState<{ dx: number; dy: number }[]>([])

  const play = useCallback(() => {
    const env = envRef.current?.getBoundingClientRect()
    if (env) {
      const ex = env.left + env.width / 2
      const ey = env.top + env.height / 2
      setOffsets(
        cardRefs.current.map((el) => {
          const r = el?.getBoundingClientRect()
          return r ? { dx: ex - (r.left + r.width / 2), dy: ey - (r.top + r.height / 2) } : { dx: 0, dy: 260 }
        }),
      )
    }
    setPhase('playing')
  }, [])

  const replay = () => {
    setPhase('waiting')
    window.setTimeout(play, 60)
  }

  useEffect(() => {
    const el = stageRef.current
    if (!el || typeof IntersectionObserver === 'undefined') {
      play()
      return
    }
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          play()
          io.disconnect()
        }
      },
      { threshold: 0.35 },
    )
    io.observe(el)
    return () => io.disconnect()
  }, [play])

  return (
    <div className="flex flex-col gap-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2 className="m-0 max-w-[760px] font-display text-[clamp(48px,6vw,84px)] leading-[0.9] font-normal">
          {t.landing.featTitle}
        </h2>
        <button
          type="button"
          onClick={replay}
          className="flex h-9 items-center gap-1.5 rounded-full border border-line px-3.5 text-[13px] text-muted transition-colors hover:text-ink"
        >
          <Icon name="replay" size={15} />
          {t.landing.replay}
        </button>
      </div>
      <div
        ref={stageRef}
        className={`feat-stage relative flex flex-col items-center gap-11 ${
          phase === 'waiting' ? 'is-waiting' : phase === 'playing' ? 'is-playing' : ''
        }`}
      >
        <div className="relative z-[1] grid w-full grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-5">
          {t.landing.features.map((f, i) => {
            const o = offsets[i] ?? { dx: 0, dy: 260 }
            const style = {
              '--dx': `${o.dx}px`,
              '--dy': `${o.dy}px`,
              '--rot': ROTATIONS[i],
              animationDelay: `${0.75 + i * 0.32}s`,
            } as CSSProperties
            return (
              <article
                key={f.title}
                ref={(el) => {
                  cardRefs.current[i] = el
                }}
                onAnimationEnd={i === t.landing.features.length - 1 ? () => setPhase('done') : undefined}
                className="feat-card box-border flex min-h-[200px] flex-col gap-3 rounded-lg border border-line bg-raised px-[22px] pt-[22px] pb-[26px]"
                style={style}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[12px] text-muted">№ 0{i + 1}</span>
                  <span className="h-[30px] w-[26px] rounded-[3px] border border-dashed border-accent-line bg-accent-soft" />
                </div>
                <h3 className="m-0 text-[19px] font-semibold">{f.title}</h3>
                <p className="m-0 text-[15px] leading-relaxed text-sub">{f.body}</p>
              </article>
            )
          })}
        </div>
        <div ref={envRef} aria-hidden="true" className="relative z-[2] h-[168px] w-[260px] [perspective:800px]">
          <div className="absolute inset-0 rounded-xl bg-inv-flap" />
          <div className="env-flap absolute inset-x-0 top-0 h-[100px] bg-inv-flap [clip-path:polygon(0_0,100%_0,50%_100%)]" />
          <div className="absolute inset-0 rounded-xl bg-inv [clip-path:polygon(0_0,50%_52%,100%_0,100%_100%,0_100%)]" />
          <Seal size={42} className="absolute top-[52%] left-1/2 -mt-2 -translate-x-1/2" />
        </div>
      </div>
    </div>
  )
}
