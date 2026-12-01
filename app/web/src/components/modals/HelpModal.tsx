import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import { SupportRequestDto } from '../../api/dto/support_dto'
import { useAuth } from '../../context/AuthContext'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { Modal } from '../Modal'
import { Spinner } from '../Controls'

interface HelpModalProps {
  open: boolean
  onClose: () => void
}

const field =
  'h-11 rounded-xl border border-line-strong bg-raised px-3.5 text-[14.5px] text-ink outline-none transition-colors placeholder:text-muted focus:border-ink disabled:opacity-60'

export function HelpModal({ open, onClose }: HelpModalProps) {
  const { user } = useAuth()
  const { t } = usePreferences()
  const [category, setCategory] = useState(0)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sent, setSent] = useState(false)

  useEffect(() => {
    if (open) {
      setCategory(0)
      setName(user?.name ?? '')
      setEmail(user?.primaryEmail ?? '')
      setMessage('')
      setBusy(false)
      setError(null)
      setSent(false)
    }
  }, [open, user?.name, user?.primaryEmail])

  const canSend = message.trim().length > 0 && !busy

  const send = async () => {
    if (!canSend) return
    setBusy(true)
    setError(null)
    try {
      await api.support.send(new SupportRequestDto(message.trim(), name.trim(), email.trim(), t.help.chips[category]))
      setSent(true)
      window.setTimeout(() => {
        setSent(false)
        onClose()
      }, 1800)
    } catch (e) {
      setError(e instanceof Error ? e.message : t.common.somethingWrong)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title={t.help.title} description={t.help.lede}>
      <div role="radiogroup" aria-label={t.help.topic} className="flex flex-wrap gap-2">
        {t.help.chips.map((chip, i) => (
          <button
            key={chip}
            type="button"
            role="radio"
            aria-checked={category === i}
            onClick={() => setCategory(i)}
            className={`h-[34px] rounded-full border px-3.5 text-[13px] font-medium transition-colors ${
              category === i ? 'border-inv bg-inv text-on-inv' : 'border-line-strong text-ink hover:bg-surface'
            }`}
          >
            {chip}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-[repeat(auto-fit,minmax(180px,1fr))] gap-3">
        <div className="flex flex-col gap-1.5">
          <label htmlFor="help-name" className="text-[13px] font-medium">{t.help.name}</label>
          <input id="help-name" type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="Jane Doe" disabled={busy} className={field} />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor="help-email" className="text-[13px] font-medium">{t.help.email}</label>
          <input id="help-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" disabled={busy} className={field} />
        </div>
      </div>
      <div className="flex flex-col gap-1.5">
        <label htmlFor="help-message" className="text-[13px] font-medium">{t.help.message}</label>
        <textarea
          id="help-message"
          rows={5}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder={t.help.msgPh}
          disabled={busy}
          className={`${field} h-auto resize-y py-3`}
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <span className="text-[12.5px] text-muted">{t.help.reply}</span>
        <button
          type="button"
          onClick={() => void send()}
          disabled={!canSend}
          className="flex h-[42px] items-center gap-2 rounded-full bg-inv px-5 text-[14px] font-medium text-on-inv transition-opacity hover:opacity-85 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy && <Spinner size={15} />}
          {busy ? t.help.sending : t.help.send}
        </button>
      </div>
      {error && <p className="m-0 text-[13px] text-danger">{error}</p>}
      {sent && (
        <p className="m-0 flex items-center gap-1.5 rounded-xl bg-ok-soft px-3.5 py-2.5 text-[13px] text-ok">
          <Icon name="check" size={15} />
          {t.help.sent}
        </p>
      )}
    </Modal>
  )
}
