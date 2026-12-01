import { Spinner } from './Controls'

interface ToggleSwitchProps {
  checked: boolean
  onChange: (checked: boolean) => void
  label?: string
  busy?: boolean
  disabled?: boolean
}

export function ToggleSwitch({ checked, onChange, label, busy = false, disabled }: ToggleSwitchProps) {
  const disabledNow = busy || disabled
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      aria-busy={busy || undefined}
      disabled={disabledNow}
      onClick={() => onChange(!checked)}
      className={`relative flex h-[26px] w-11 shrink-0 items-center rounded-full p-[3px] transition-colors duration-200 ${
        checked ? 'bg-inv' : 'bg-line-strong'
      } ${disabledNow ? 'cursor-wait opacity-70' : ''}`}
    >
      {busy ? (
        <span className={`flex w-full justify-center ${checked ? 'text-on-inv' : 'text-ink'}`}>
          <Spinner size={14} />
        </span>
      ) : (
        <span
          className={`h-5 w-5 rounded-full transition-transform duration-200 ${
            checked ? 'translate-x-[18px] bg-on-inv' : 'bg-white'
          }`}
        />
      )}
    </button>
  )
}
