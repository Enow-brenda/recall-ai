import { useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { usePreferences } from '../context/PreferencesContext'
import { Icon } from './Icon'

interface ConversationInputProps {
  onSend: (content: string) => void
  disabled?: boolean
  placeholder: string
  footnote?: string
}

export function ConversationInput({ onSend, disabled = false, placeholder, footnote }: ConversationInputProps) {
  const { t } = usePreferences()
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const canSend = value.trim().length > 0 && !disabled

  const submit = () => {
    if (!canSend) return
    onSend(value.trim())
    setValue('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  const autoResize = () => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }

  return (
    <div className="mx-auto flex w-full max-w-[760px] flex-col gap-2 px-4 pb-5 md:px-0">
      <div className="flex items-end gap-2 rounded-[28px] border border-line-strong bg-raised py-1.5 pr-1.5 pl-5 transition-colors focus-within:border-ink">
        <label htmlFor="chat-input" className="sr-only">{placeholder}</label>
        <textarea
          id="chat-input"
          ref={textareaRef}
          value={value}
          onChange={(e) => {
            setValue(e.target.value)
            autoResize()
          }}
          onKeyDown={onKeyDown}
          placeholder={placeholder}
          rows={1}
          className="max-h-40 min-h-[42px] flex-1 resize-none bg-transparent py-[11px] text-[15px] text-ink outline-none placeholder:text-muted"
        />
        <button
          type="button"
          onClick={submit}
          disabled={!canSend}
          aria-label={t.chat.send}
          className={`flex h-[42px] w-[42px] shrink-0 items-center justify-center rounded-full transition-colors ${
            canSend ? 'bg-accent text-on-accent hover:bg-accent-hover' : 'cursor-not-allowed bg-surface text-muted'
          }`}
        >
          <Icon name="arrow_upward" size={20} />
        </button>
      </div>
      {footnote && <p className="m-0 text-center text-[12px] text-muted">{footnote}</p>}
    </div>
  )
}
