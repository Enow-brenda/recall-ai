// Shown while mail is syncing: an envelope opens, letters rise out of it, and a
// ring spins around it. Envelope parts use currentColor so it follows the text color.

const LETTER_DELAYS = ['0s', '0.6s', '1.2s']
const LETTER_X = [21, 27, 33]

interface SyncingEnvelopeProps {
  size?: number
  className?: string
}

export function SyncingEnvelope({ size = 40, className = '' }: SyncingEnvelopeProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" className={`sync-envelope ${className}`} aria-hidden>
      <circle cx="32" cy="32" r="29" fill="none" stroke="var(--line)" strokeWidth="3" />
      <circle
        className="sync-ring"
        cx="32"
        cy="32"
        r="29"
        fill="none"
        stroke="var(--color-accent)"
        strokeWidth="3"
        strokeLinecap="round"
        strokeDasharray="46 136"
      />
      <rect x="15" y="29" width="34" height="21" rx="2" fill="var(--line-strong)" />
      <path className="sync-flap" d="M15 29 L32 40 L49 29 Z" fill="currentColor" />
      {LETTER_X.map((x, i) => (
        <g key={x} className="sync-letter" style={{ animationDelay: LETTER_DELAYS[i] }}>
          <rect x={x} y="33" width="10" height="13" rx="1.2" fill="var(--page)" stroke="currentColor" strokeWidth="1.1" />
          <path d={`M${x + 2.5} 37 H${x + 7.5} M${x + 2.5} 40 H${x + 6}`} stroke="var(--color-accent)" strokeWidth="1" strokeLinecap="round" />
        </g>
      ))}
      <path d="M15 37 H49 V48 Q49 50 47 50 H17 Q15 50 15 48 Z" fill="currentColor" />
      <path d="M15.5 37.5 L32 45 L48.5 37.5" fill="none" stroke="var(--line-strong)" strokeWidth="1" strokeLinejoin="round" />
      <circle cx="32" cy="45" r="3.2" fill="var(--color-accent)" />
    </svg>
  )
}
