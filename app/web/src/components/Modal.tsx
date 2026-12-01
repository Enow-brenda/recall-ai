import { useEffect } from 'react'
import type { ReactNode } from 'react'
import { usePreferences } from '../context/PreferencesContext'
import { Icon } from './Icon'

interface ModalProps {
  open: boolean
  onClose: () => void
  title: string
  description?: string
  maxWidth?: string
  role?: 'dialog' | 'alertdialog'
  children: ReactNode
  footer?: ReactNode
}

export function Modal({
  open,
  onClose,
  title,
  description,
  maxWidth = 'max-w-[560px]',
  role = 'dialog',
  children,
  footer,
}: ModalProps) {
  const { t } = usePreferences()

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-scrim p-4" onClick={onClose}>
      <div
        role={role}
        aria-modal="true"
        aria-labelledby="modal-title"
        className={`flex max-h-[88vh] w-full ${maxWidth} flex-col gap-[18px] overflow-y-auto rounded-3xl border border-line bg-raised p-7 text-ink`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex flex-col gap-1">
            <h2 id="modal-title" className="m-0 font-display text-[44px] leading-[0.9] font-normal">
              {title}
            </h2>
            {description && <p className="m-0 text-[14px] text-sub">{description}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={t.common.close}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-line text-ink transition-colors hover:bg-surface"
          >
            <Icon name="close" size={17} />
          </button>
        </div>
        {children}
        {footer && <div className="flex flex-wrap justify-end gap-2.5 pt-1.5">{footer}</div>}
      </div>
    </div>
  )
}
