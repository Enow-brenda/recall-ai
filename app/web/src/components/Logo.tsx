// Recall mark: an open envelope, three letters rising out of it and an orange
// wax seal with an italic R. Envelope parts use currentColor so the mark follows
// the text color; `inverted` is for the mark drawn on an ink-colored tile.

const SEAL_FONT = "'Playfair Display', Georgia, serif"

interface MarkProps {
  size?: number
  className?: string
  inverted?: boolean
  title?: string
  /** Fixed colors for surfaces that don't follow the theme (the footer). */
  paperColor?: string
  insideColor?: string
}

export function LogoMark({ size = 32, className = '', inverted = false, title, paperColor, insideColor }: MarkProps) {
  const inside = insideColor ?? (inverted ? 'var(--on-inv-muted)' : 'var(--line-strong)')
  const paper = paperColor ?? (inverted ? 'var(--inv)' : 'var(--page)')
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      className={className}
      role={title ? 'img' : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
    >
      <path d="M8 32 L32 14 L56 32 Z" fill="currentColor" />
      <rect x="8" y="32" width="48" height="24" fill={inside} />
      <rect x="13" y="37" width="16" height="22" rx="1.5" fill={paper} stroke="currentColor" strokeWidth="1.4" />
      <rect x="24" y="35.8" width="16" height="22" rx="1.5" fill={paper} stroke="currentColor" strokeWidth="1.4" />
      <rect x="35" y="34.6" width="16" height="22" rx="1.5" fill={paper} stroke="currentColor" strokeWidth="1.4" />
      <path d="M8 40 H56 V54 Q56 58 52 58 H12 Q8 58 8 54 Z" fill="currentColor" />
      <path d="M8.5 40.5 L32 51 L55.5 40.5" fill="none" stroke={inside} strokeWidth="1.2" strokeLinejoin="round" />
      <circle cx="32" cy="51" r="7.5" fill="#EA580C" />
      <circle cx="32" cy="51" r="5.9" fill="none" stroke="#9A3412" strokeWidth="0.6" />
      <text x="32" y="54.6" textAnchor="middle" fontFamily={SEAL_FONT} fontStyle="italic" fontWeight="700" fontSize="10.5" fill="#FFF7F0">
        R
      </text>
    </svg>
  )
}

/** Simplified mark for small sizes (under ~32px): envelope front and a bigger seal. */
export function LogoMarkSmall({ size = 20, className = '' }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" className={className} aria-hidden="true">
      <path d="M4 18 H60 V52 Q60 58 54 58 H10 Q4 58 4 52 Z" fill="currentColor" />
      <path d="M5 19 L32 40 L59 19" fill="none" stroke="var(--line-strong)" strokeWidth="2.4" strokeLinejoin="round" />
      <circle cx="32" cy="40" r="13" fill="#EA580C" />
      <text x="32" y="46.5" textAnchor="middle" fontFamily={SEAL_FONT} fontStyle="italic" fontWeight="700" fontSize="19" fill="#FFF7F0">
        R
      </text>
    </svg>
  )
}

export function Logo({ size = 32, className = '' }: { size?: number; className?: string }) {
  return (
    <span className={`flex items-center gap-2.5 text-ink ${className}`}>
      <LogoMark size={size} />
      <span className="pt-[3px] font-display text-[30px] leading-none tracking-[0.02em]" style={{ fontSize: size * 0.9 }}>
        Recall
      </span>
    </span>
  )
}

/** Round avatar for Recall's answers in the chat. */
export function BotAvatar({ size = 34 }: { size?: number }) {
  return (
    <span
      className="flex shrink-0 items-center justify-center rounded-full border border-line bg-surface text-ink"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      <LogoMarkSmall size={Math.round(size * 0.56)} />
    </span>
  )
}

/** Orange wax seal with an italic R, used on the landing envelopes. */
export function Seal({ size = 60, className = '' }: { size?: number; className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={`flex items-center justify-center rounded-full bg-accent font-seal font-bold italic text-seal-ink ${className}`}
      style={{
        width: size,
        height: size,
        fontSize: size * 0.53,
        outline: '1.5px solid #9A3412',
        outlineOffset: -Math.round(size / 10),
      }}
    >
      R
    </span>
  )
}
