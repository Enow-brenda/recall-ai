interface ProgressBarProps {
  value: number // 0..100
  className?: string
  label?: string
  tone?: 'ink' | 'accent'
}

export function ProgressBar({ value, className = '', label, tone = 'ink' }: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(100, value))
  return (
    <div
      className={`h-2 w-full overflow-hidden rounded-full bg-surface ${className}`}
      role="progressbar"
      aria-label={label}
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div
        className={`h-full rounded-full transition-all duration-500 ${tone === 'accent' ? 'bg-accent' : 'bg-ink'}`}
        style={{ width: `${clamped}%` }}
      />
    </div>
  )
}
