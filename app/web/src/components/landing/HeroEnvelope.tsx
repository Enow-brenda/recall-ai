import { useState } from 'react'
import type { MouseEvent } from 'react'
import { usePreferences } from '../../context/PreferencesContext'
import { Seal } from '../Logo'

// Resting angle of the envelope once its intro turn is done; the mouse tilts
// around it. The turn itself is the .env-spin CSS animation.
const REST_X = 8
const REST_Y = -22

export function HeroEnvelope() {
  const { t } = usePreferences()
  const [tilt, setTilt] = useState({ x: 0, y: 0 })

  const onMove = (e: MouseEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    setTilt({ x: (e.clientX - r.left) / r.width - 0.5, y: (e.clientY - r.top) / r.height - 0.5 })
  }

  const rx = REST_X - tilt.y * 16
  const ry = REST_Y + tilt.x * 34

  return (
    <div
      onMouseMove={onMove}
      onMouseLeave={() => setTilt({ x: 0, y: 0 })}
      className="relative flex h-[340px] min-w-0 items-center justify-center [perspective:1200px] sm:h-[480px]"
    >
      <div className="absolute bottom-[46px] left-1/2 h-7 w-[300px] -translate-x-1/2 rounded-[50%] bg-shadow max-sm:w-[220px]" />
      <div className="[transform-style:preserve-3d] max-sm:scale-[0.72]">
      <div className="env-bob [transform-style:preserve-3d]">
        <div
          className="[transform-style:preserve-3d] transition-transform duration-500 ease-[cubic-bezier(.2,.8,.2,1)]"
          style={{ transform: `rotateX(${rx}deg) rotateY(${ry}deg)` }}
        >
          <div
            role="img"
            aria-label={t.landing.envLabel}
            className="env-spin relative h-[260px] w-[400px] [transform-style:preserve-3d]"
          >
            {/* Front: address side */}
            <div className="absolute inset-0 box-border flex flex-col justify-between rounded-2xl bg-inv px-7 py-[26px] text-on-inv [backface-visibility:hidden]">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-16 w-16 items-center justify-center rounded-full border-2 border-on-inv-muted text-center font-mono text-[9px] leading-[1.3] tracking-[0.1em] text-on-inv-muted">
                    RECALL
                    <br />
                    30·11·26
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <span className="h-0.5 w-14 bg-on-inv-muted" />
                    <span className="h-0.5 w-14 bg-on-inv-muted" />
                    <span className="h-0.5 w-14 bg-on-inv-muted" />
                  </div>
                </div>
                <div className="box-border flex h-[74px] w-[62px] items-center justify-center rounded bg-accent font-seal text-[34px] font-bold italic text-seal-ink outline-[3px] outline-offset-[-6px] outline-inv outline-dashed">
                  R
                </div>
              </div>
              <div className="flex flex-col gap-1">
                <span className="font-mono text-[11px] tracking-[0.1em] text-on-inv-muted">{t.landing.envTo}</span>
                <span className="font-display text-[44px] leading-[0.9]">{t.landing.envName}</span>
                <span className="font-mono text-[12px] text-on-inv-muted">{t.landing.envMeta}</span>
              </div>
            </div>
            {/* Back: flap and seal */}
            <div className="absolute inset-0 overflow-hidden rounded-2xl bg-inv [backface-visibility:hidden] [transform:rotateY(180deg)]">
              <div className="absolute inset-0 bg-inv-fold [clip-path:polygon(0_100%,50%_46%,100%_100%)]" />
              <div className="absolute inset-0 bg-inv-flap [clip-path:polygon(0_0,100%_0,50%_58%)]" />
              <Seal size={60} className="absolute top-[58%] left-1/2 -translate-x-1/2 -translate-y-1/2" />
            </div>
          </div>
        </div>
      </div>
      </div>
    </div>
  )
}
