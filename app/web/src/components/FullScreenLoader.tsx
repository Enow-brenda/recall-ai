import { LogoMark } from './Logo'
import { Spinner } from './Controls'

export function FullScreenLoader({ label }: { label: string }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-page text-ink">
      <LogoMark size={56} />
      <p className="flex items-center gap-2 text-[14px] text-muted">
        <Spinner size={15} />
        {label}
      </p>
    </div>
  )
}
