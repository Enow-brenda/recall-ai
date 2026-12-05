import { useEffect } from 'react'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { Spinner } from '../Controls'

interface DeleteMessageModalProps {
  open: boolean
  isQuestion: boolean
  busy: boolean
  error: string | null
  onConfirm: () => void
  onClose: () => void
}

export function DeleteMessageModal({ open, isQuestion, busy, error, onConfirm, onClose }: DeleteMessageModalProps) {
  const { t } = usePreferences()

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !busy) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, busy, onClose])

  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-scrim p-4" onClick={busy ? undefined : onClose}>
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="del-msg-title"
        aria-describedby="del-msg-body"
        className="flex w-full max-w-[420px] flex-col gap-4 rounded-3xl border border-line bg-raised p-7 text-ink"
        onClick={(e) => e.stopPropagation()}
      >
        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-danger-soft text-danger">
          <Icon name="delete" size={22} />
        </span>
        <h2 id="del-msg-title" className="m-0 text-[20px] font-semibold">{t.chat.deleteTitle}</h2>
        <p id="del-msg-body" className="m-0 text-[15px] leading-relaxed text-sub">
          {isQuestion ? t.chat.deleteQuestionBody : t.chat.deleteAnswerBody}
        </p>
        {error && <p className="m-0 text-[13px] text-danger">{error}</p>}
        <div className="flex justify-end gap-2.5 pt-1">
          <button
            type="button"
            onClick={onClose}
            disabled={busy}
            className="flex h-[42px] items-center rounded-full border border-line-strong px-[18px] text-[14px] font-medium text-ink transition-colors hover:bg-surface disabled:opacity-60"
          >
            {t.chat.keep}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={busy}
            className="flex h-[42px] items-center gap-2 rounded-full bg-danger px-5 text-[14px] font-semibold text-on-danger disabled:opacity-60"
          >
            {busy && <Spinner size={15} />}
            {busy ? t.chat.deleting : t.chat.delete}
          </button>
        </div>
      </div>
    </div>
  )
}
