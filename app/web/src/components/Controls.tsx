import { usePreferences } from '../context/PreferencesContext'
import { Icon } from './Icon'

export function LanguageSwitch({ className = '' }: { className?: string }) {
  const { lang, setLang, t } = usePreferences()
  return (
    <div
      role="group"
      aria-label={t.common.language}
      className={`inline-flex rounded-full border border-line bg-surface p-[3px] ${className}`}
    >
      {(['en', 'fr'] as const).map((code) => (
        <button
          key={code}
          type="button"
          aria-pressed={lang === code}
          onClick={() => setLang(code)}
          className={`h-[30px] rounded-full px-[11px] text-[12.5px] font-semibold tracking-[0.04em] uppercase transition-colors ${
            lang === code ? 'bg-inv text-on-inv' : 'text-muted hover:text-ink'
          }`}
        >
          {code}
        </button>
      ))}
    </div>
  )
}

export function ThemeToggle({ className = '' }: { className?: string }) {
  const { theme, toggleTheme, t } = usePreferences()
  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={theme === 'dark' ? t.common.toLight : t.common.toDark}
      className={`flex h-[38px] w-[38px] items-center justify-center rounded-full border border-line text-ink transition-colors hover:bg-surface ${className}`}
    >
      <Icon name={theme === 'dark' ? 'light_mode' : 'dark_mode'} size={19} />
    </button>
  )
}

interface SegmentedProps<T extends string> {
  label: string
  value: T
  options: { value: T; label: string }[]
  onChange: (value: T) => void
}

export function Segmented<T extends string>({ label, value, options, onChange }: SegmentedProps<T>) {
  return (
    <div role="group" aria-label={label} className="inline-flex rounded-full border border-line bg-surface p-[3px]">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          aria-pressed={value === o.value}
          onClick={() => onChange(o.value)}
          className={`h-[34px] rounded-full px-4 text-[13.5px] font-medium transition-colors ${
            value === o.value ? 'bg-inv text-on-inv' : 'text-muted hover:text-ink'
          }`}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}

export function Spinner({ size = 16, className = '' }: { size?: number; className?: string }) {
  return <Icon name="progress_activity" size={size} className={`animate-spin ${className}`} />
}
