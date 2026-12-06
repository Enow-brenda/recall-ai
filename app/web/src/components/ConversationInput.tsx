import { useEffect, useRef, useState } from 'react'
import type { ClipboardEvent, DragEvent, KeyboardEvent } from 'react'
import type { AttachmentDto } from '../api/dto/chatDto'
import { api } from '../api/client'
import { ApiError } from '../api/real'
import { usePreferences } from '../context/PreferencesContext'
import { AttachmentList } from './ChatMessage'
import { Spinner } from './Controls'
import { Icon } from './Icon'

interface ConversationInputProps {
  onSend: (content: string, attachments: AttachmentDto[]) => void
  disabled?: boolean
  placeholder: string
  footnote?: string
}

const MAX_FILES = 5
const MAX_FILE_BYTES = 10 * 1024 * 1024
const ACCEPT = 'image/png,image/jpeg,image/webp,image/gif,image/heic,image/heif,.pdf,.docx,.txt,.md,.csv,.json,.log'
const MAX_TEXTAREA_PX = 220
// First type the browser can record wins; the server accepts all of them.
const RECORDING_TYPES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']

type VoiceState = 'idle' | 'recording' | 'transcribing'

/** The bot's commands, which also work here; typing "/" lists them. */
export const CHAT_COMMANDS = ['/digest', '/digest on', '/digest off', '/alerts on', '/alerts off', '/help'] as const
export type ChatCommand = (typeof CHAT_COMMANDS)[number]

const canRecord = () =>
  typeof window !== 'undefined' && typeof MediaRecorder !== 'undefined' && !!navigator.mediaDevices?.getUserMedia

export function ConversationInput({ onSend, disabled = false, placeholder, footnote }: ConversationInputProps) {
  const { t } = usePreferences()
  const [value, setValue] = useState('')
  const [attachments, setAttachments] = useState<AttachmentDto[]>([])
  const [uploading, setUploading] = useState<string[]>([])
  const [notice, setNotice] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const [voice, setVoice] = useState<VoiceState>('idle')
  const [elapsed, setElapsed] = useState(0)
  const [commandIndex, setCommandIndex] = useState(0)
  const [commandsHidden, setCommandsHidden] = useState(false)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const discardRef = useRef(false)

  const hasContent = value.trim().length > 0 || attachments.length > 0
  const canSend = hasContent && uploading.length === 0 && voice === 'idle' && !disabled

  const autoResize = () => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, MAX_TEXTAREA_PX)}px`
  }

  useEffect(autoResize, [value])

  const submit = () => {
    if (!canSend) return
    onSend(value.trim(), attachments)
    setValue('')
    setAttachments([])
    setNotice(null)
    textareaRef.current?.focus()
  }

  const typed = value.trimStart().toLowerCase()
  const commands =
    typed.startsWith('/') && !commandsHidden ? CHAT_COMMANDS.filter((command) => command.startsWith(typed) && command !== typed) : []
  const highlighted = commands[Math.min(commandIndex, commands.length - 1)]

  const pickCommand = (command: ChatCommand) => {
    setValue(command)
    setCommandIndex(0)
    textareaRef.current?.focus()
  }

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (commands.length > 0 && !e.nativeEvent.isComposing) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault()
        const step = e.key === 'ArrowDown' ? 1 : -1
        setCommandIndex((index) => (Math.min(index, commands.length - 1) + step + commands.length) % commands.length)
        return
      }
      // Enter on a complete command ("/digest") sends it; otherwise it completes the highlighted one.
      const complete = (CHAT_COMMANDS as readonly string[]).includes(typed.trim())
      if (e.key === 'Tab' || (e.key === 'Enter' && !e.shiftKey && !complete)) {
        e.preventDefault()
        pickCommand(highlighted)
        return
      }
      if (e.key === 'Escape') {
        e.preventDefault()
        setCommandsHidden(true)
        return
      }
    }
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      submit()
    }
  }

  /* ---------- files ---------- */

  const addFiles = async (files: File[]) => {
    if (files.length === 0) return
    setNotice(null)
    const room = MAX_FILES - attachments.length - uploading.length
    if (files.length > room) setNotice(t.chat.tooManyFiles(MAX_FILES))
    const accepted = files.slice(0, Math.max(room, 0))
    for (const file of accepted) {
      if (file.size > MAX_FILE_BYTES) {
        setNotice(`${t.chat.uploadFailed}: ${file.name} (> 10 MB)`)
        continue
      }
      setUploading((list) => [...list, file.name])
      try {
        const attachment = await api.chat.upload(file)
        setAttachments((list) => [...list, attachment])
      } catch (error) {
        setNotice(`${t.chat.uploadFailed}: ${file.name}${error instanceof ApiError ? ` (${error.message})` : ''}`)
      } finally {
        setUploading((list) => {
          const index = list.indexOf(file.name)
          return index < 0 ? list : [...list.slice(0, index), ...list.slice(index + 1)]
        })
      }
    }
  }

  const onPaste = (e: ClipboardEvent<HTMLTextAreaElement>) => {
    const files = Array.from(e.clipboardData.files)
    if (files.length > 0) {
      e.preventDefault()
      void addFiles(files)
    }
  }

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragging(false)
    void addFiles(Array.from(e.dataTransfer.files))
  }

  /* ---------- voice ---------- */

  useEffect(() => {
    if (voice !== 'recording') return
    const started = Date.now()
    setElapsed(0)
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 250)
    return () => window.clearInterval(timer)
  }, [voice])

  useEffect(() => () => recorderRef.current?.stream.getTracks().forEach((track) => track.stop()), [])

  const startRecording = async () => {
    setNotice(null)
    let stream: MediaStream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch {
      setNotice(t.chat.micDenied)
      return
    }
    const mimeType = RECORDING_TYPES.find((type) => MediaRecorder.isTypeSupported(type))
    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
    chunksRef.current = []
    discardRef.current = false
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data)
    }
    recorder.onstop = () => {
      stream.getTracks().forEach((track) => track.stop())
      recorderRef.current = null
      if (discardRef.current || chunksRef.current.length === 0) {
        setVoice('idle')
        return
      }
      void transcribe(new Blob(chunksRef.current, { type: recorder.mimeType || mimeType || 'audio/webm' }))
    }
    recorderRef.current = recorder
    recorder.start()
    setVoice('recording')
  }

  const stopRecording = (discard: boolean) => {
    discardRef.current = discard
    recorderRef.current?.stop()
  }

  const transcribe = async (audio: Blob) => {
    setVoice('transcribing')
    try {
      const { text } = await api.chat.transcribe(audio)
      if (text.trim()) setValue((current) => (current.trim() ? `${current.trimEnd()} ${text.trim()}` : text.trim()))
      textareaRef.current?.focus()
    } catch (error) {
      setNotice(error instanceof ApiError && error.status !== 0 ? error.message : t.chat.voiceFailed)
    } finally {
      setVoice('idle')
    }
  }

  const minutes = Math.floor(elapsed / 60)
  const seconds = String(elapsed % 60).padStart(2, '0')

  return (
    <div className="mx-auto flex w-full max-w-[760px] flex-col gap-2 px-4 pb-5 md:px-0">
      <div
        onDragOver={(e) => {
          if (e.dataTransfer.types.includes('Files')) {
            e.preventDefault()
            setDragging(true)
          }
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`relative flex flex-col rounded-[24px] border bg-raised shadow-[0_4px_20px_-8px_var(--shadow)] transition-colors focus-within:border-ink ${
          dragging ? 'border-accent' : 'border-line-strong'
        }`}
      >
        {dragging && (
          <div className="pointer-events-none absolute inset-0 z-10 flex items-center justify-center rounded-[24px] bg-accent-soft/90 text-[14px] font-medium text-accent-soft-ink">
            {t.chat.dropFiles}
          </div>
        )}

        {(attachments.length > 0 || uploading.length > 0) && (
          <div className="px-3.5 pt-3.5">
            <AttachmentList
              attachments={attachments}
              uploading={uploading}
              align="start"
              onRemove={(id) => setAttachments((list) => list.filter((a) => a.id !== id))}
            />
          </div>
        )}

        {commands.length > 0 && (
          <ul
            id="chat-commands"
            role="listbox"
            aria-label={t.chat.commandsLabel}
            className="absolute right-0 bottom-full left-0 z-20 m-0 mb-2 flex list-none flex-col gap-0.5 rounded-2xl border border-line-strong bg-raised p-1.5 shadow-[0_4px_20px_-8px_var(--shadow)]"
          >
            {commands.map((command) => (
              <li key={command} role="option" aria-selected={command === highlighted}>
                <button
                  type="button"
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => pickCommand(command)}
                  className={`flex w-full items-baseline gap-3 rounded-xl px-3 py-2 text-left transition-colors hover:bg-surface ${
                    command === highlighted ? 'bg-surface' : ''
                  }`}
                >
                  <span className="shrink-0 font-mono text-[13.5px] font-medium text-ink">{command}</span>
                  <span className="min-w-0 truncate text-[13px] text-muted">{t.chat.commands[command]}</span>
                </button>
              </li>
            ))}
          </ul>
        )}

        <label htmlFor="chat-input" className="sr-only">{placeholder}</label>
        <textarea
          id="chat-input"
          ref={textareaRef}
          value={value}
          onChange={(e) => {
            setValue(e.target.value)
            setCommandIndex(0)
            setCommandsHidden(false)
          }}
          onKeyDown={onKeyDown}
          onPaste={onPaste}
          placeholder={voice === 'recording' ? t.chat.listening : placeholder}
          rows={1}
          role="combobox"
          aria-expanded={commands.length > 0}
          aria-controls="chat-commands"
          aria-autocomplete="list"
          className="max-h-[220px] min-h-[52px] w-full resize-none bg-transparent px-[18px] pt-4 pb-1 text-[15px] leading-relaxed text-ink outline-none placeholder:text-muted"
        />

        <div className="flex items-center justify-between gap-2 px-2.5 pb-2.5">
          <div className="flex items-center gap-1">
            <input
              ref={fileRef}
              type="file"
              multiple
              accept={ACCEPT}
              className="hidden"
              onChange={(e) => {
                void addFiles(Array.from(e.target.files ?? []))
                e.target.value = ''
              }}
            />
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              disabled={attachments.length + uploading.length >= MAX_FILES}
              aria-label={t.chat.attach}
              title={t.chat.attach}
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-line text-sub transition-colors hover:bg-surface hover:text-ink disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Icon name="add" size={20} />
            </button>
          </div>

          <div className="flex items-center gap-1.5">
            {voice === 'recording' && (
              <>
                <span className="flex items-center gap-2 pr-1 text-[13px] text-sub tabular-nums" role="status">
                  <span className="h-2 w-2 animate-pulse rounded-full bg-danger" />
                  {minutes}:{seconds}
                </span>
                <button
                  type="button"
                  onClick={() => stopRecording(true)}
                  aria-label={t.chat.cancelVoice}
                  title={t.chat.cancelVoice}
                  className="flex h-9 w-9 items-center justify-center rounded-xl text-muted transition-colors hover:bg-surface hover:text-ink"
                >
                  <Icon name="close" size={18} />
                </button>
                <button
                  type="button"
                  onClick={() => stopRecording(false)}
                  aria-label={t.chat.stopVoice}
                  title={t.chat.stopVoice}
                  className="flex h-9 w-9 items-center justify-center rounded-xl bg-danger text-on-danger"
                >
                  <Icon name="stop" size={18} filled />
                </button>
              </>
            )}
            {voice === 'transcribing' && (
              <span className="flex items-center gap-2 pr-1 text-[13px] text-muted" role="status">
                <Spinner size={15} />
                {t.chat.transcribing}
              </span>
            )}
            {voice === 'idle' && canRecord() && (
              <button
                type="button"
                onClick={() => void startRecording()}
                aria-label={t.chat.voice}
                title={t.chat.voice}
                className="flex h-9 w-9 items-center justify-center rounded-xl text-sub transition-colors hover:bg-surface hover:text-ink"
              >
                <Icon name="mic" size={20} />
              </button>
            )}
            <button
              type="button"
              onClick={submit}
              disabled={!canSend}
              aria-label={t.chat.send}
              title={t.chat.send}
              className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl transition-colors ${
                canSend ? 'bg-accent text-on-accent hover:bg-accent-hover' : 'cursor-not-allowed bg-surface text-muted'
              }`}
            >
              <Icon name="arrow_upward" size={20} />
            </button>
          </div>
        </div>
      </div>
      {notice && (
        <p className="m-0 flex items-center gap-1.5 px-2 text-[12.5px] text-danger" role="alert">
          <Icon name="error" size={14} />
          {notice}
        </p>
      )}
      {footnote && <p className="m-0 text-center text-[12px] text-muted">{footnote}</p>}
    </div>
  )
}
