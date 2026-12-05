import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../api/client'
import type { SenderSuggestionDto, TelegramSettingsChange, TelegramStatusDto } from '../api/dto/telegramDto'
import { MAX_IMPORTANT_SENDERS, MAX_IMPORTANT_TOPICS, PRESET_TOPICS } from '../api/dto/telegramDto'
import { usePreferences } from '../context/PreferencesContext'
import { Icon } from './Icon'

const EMAIL_PATTERN = /^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$/
const ADDRESS_IN_BRACKETS = /<([^>]+)>/
const QUICK_PICKS = 6
const MIN_TOPIC_CHARS = 2
const MAX_TOPIC_CHARS = 40

interface AlertInterestsProps {
  status: TelegramStatusDto
  disabled: boolean
  onSave: (change: TelegramSettingsChange) => Promise<void>
}

/** Important people and topics: their new mail alerts whatever its category. */
export function AlertInterests({ status, disabled, onSave }: AlertInterestsProps) {
  const { t } = usePreferences()
  const [suggestions, setSuggestions] = useState<SenderSuggestionDto[]>([])
  const [personInput, setPersonInput] = useState('')
  const [topicInput, setTopicInput] = useState('')
  const [personError, setPersonError] = useState(false)
  const [topicError, setTopicError] = useState(false)

  useEffect(() => {
    api.telegram.senders().then(setSuggestions).catch(() => setSuggestions([]))
  }, [])

  const people = status.importantSenders
  const topics = status.importantTopics
  const nameOf = (address: string) => suggestions.find((s) => s.address === address)?.name ?? null
  const quickPicks = suggestions.filter((s) => !people.includes(s.address)).slice(0, QUICK_PICKS)

  const addPerson = (raw: string) => {
    const typed = raw.trim().toLowerCase()
    const byName = suggestions.find((s) => s.name?.toLowerCase() === typed)?.address
    const address = byName ?? (raw.match(ADDRESS_IN_BRACKETS)?.[1] ?? raw).trim().toLowerCase()
    if (!EMAIL_PATTERN.test(address) || people.length >= MAX_IMPORTANT_SENDERS) {
      setPersonError(true)
      return
    }
    setPersonError(false)
    setPersonInput('')
    if (!people.includes(address)) void onSave({ importantSenders: [...people, address] })
  }

  const addTopic = (raw: string) => {
    const topic = raw.trim().replace(/\s+/g, ' ').toLowerCase()
    if (topic.length < MIN_TOPIC_CHARS || topic.length > MAX_TOPIC_CHARS || topics.length >= MAX_IMPORTANT_TOPICS) {
      setTopicError(true)
      return
    }
    setTopicError(false)
    setTopicInput('')
    if (!topics.includes(topic)) void onSave({ importantTopics: [...topics, topic] })
  }

  const toggleTopic = (topic: string) =>
    void onSave({ importantTopics: topics.includes(topic) ? topics.filter((x) => x !== topic) : [...topics, topic] })

  const submit = (event: FormEvent, add: () => void) => {
    event.preventDefault()
    add()
  }

  const customTopics = topics.filter((topic) => !(PRESET_TOPICS as readonly string[]).includes(topic))
  const presetNames = t.settings.telegramTopicNames

  return (
    <>
      <div className="flex flex-col gap-3 border-t border-line pt-4">
        <div className="flex flex-col gap-0.5">
          <span className="text-[14.5px] font-medium">{t.settings.telegramPeople}</span>
          <span className="text-[13px] text-muted">{t.settings.telegramPeopleHint}</span>
        </div>
        {people.length > 0 && (
          <ul className="m-0 flex list-none flex-wrap gap-2 p-0">
            {people.map((address) => (
              <Chip
                key={address}
                label={nameOf(address) ?? address}
                title={address}
                removeLabel={t.settings.telegramRemove(nameOf(address) ?? address)}
                disabled={disabled}
                onRemove={() => void onSave({ importantSenders: people.filter((a) => a !== address) })}
              />
            ))}
          </ul>
        )}
        {quickPicks.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[12.5px] text-muted">{t.settings.telegramSuggested}</span>
            {quickPicks.map((s) => (
              <button
                key={s.address}
                type="button"
                disabled={disabled}
                onClick={() => addPerson(s.address)}
                title={s.address}
                className="flex h-8 items-center gap-1 rounded-full border border-dashed border-line-strong px-3 text-[13px] text-ink transition-colors hover:bg-surface disabled:opacity-60"
              >
                <Icon name="add" size={14} />
                {s.name ?? s.address}
              </button>
            ))}
          </div>
        )}
        <form className="flex flex-wrap gap-2" onSubmit={(e) => submit(e, () => addPerson(personInput))}>
          <input
            type="text"
            list="recall-sender-suggestions"
            value={personInput}
            onChange={(e) => {
              setPersonInput(e.target.value)
              setPersonError(false)
            }}
            placeholder={t.settings.telegramPersonPlaceholder}
            aria-label={t.settings.telegramPersonPlaceholder}
            disabled={disabled}
            className="h-10 min-w-0 flex-1 rounded-xl border border-line bg-raised px-3 text-[14px] text-ink outline-none focus:border-line-strong"
          />
          <datalist id="recall-sender-suggestions">
            {suggestions.map((s) => (
              <option key={s.address} value={s.address}>
                {s.name ?? undefined}
              </option>
            ))}
          </datalist>
          <AddButton label={t.settings.telegramAdd} disabled={disabled || !personInput.trim()} />
        </form>
        {personError && <p className="m-0 text-[13px] text-danger">{t.settings.telegramPersonInvalid}</p>}
      </div>

      <div className="flex flex-col gap-3 border-t border-line pt-4">
        <div className="flex flex-col gap-0.5">
          <span className="text-[14.5px] font-medium">{t.settings.telegramTopics}</span>
          <span className="text-[13px] text-muted">{t.settings.telegramTopicsHint}</span>
        </div>
        <div className="flex flex-wrap gap-2" role="group" aria-label={t.settings.telegramTopics}>
          {PRESET_TOPICS.map((topic) => {
            const on = topics.includes(topic)
            return (
              <button
                key={topic}
                type="button"
                aria-pressed={on}
                disabled={disabled}
                onClick={() => toggleTopic(topic)}
                className={`flex h-9 items-center gap-1.5 rounded-full border px-3.5 text-[13.5px] font-medium transition-colors disabled:opacity-60 ${
                  on ? 'border-accent bg-accent-soft text-accent-soft-ink' : 'border-line text-ink hover:bg-surface'
                }`}
              >
                {on && <Icon name="check" size={15} />}
                {presetNames[topic]}
              </button>
            )
          })}
        </div>
        {customTopics.length > 0 && (
          <ul className="m-0 flex list-none flex-wrap gap-2 p-0">
            {customTopics.map((topic) => (
              <Chip
                key={topic}
                label={topic}
                removeLabel={t.settings.telegramRemove(topic)}
                disabled={disabled}
                onRemove={() => toggleTopic(topic)}
              />
            ))}
          </ul>
        )}
        <form className="flex flex-wrap gap-2" onSubmit={(e) => submit(e, () => addTopic(topicInput))}>
          <input
            type="text"
            value={topicInput}
            maxLength={MAX_TOPIC_CHARS}
            onChange={(e) => {
              setTopicInput(e.target.value)
              setTopicError(false)
            }}
            placeholder={t.settings.telegramTopicPlaceholder}
            aria-label={t.settings.telegramTopicPlaceholder}
            disabled={disabled}
            className="h-10 min-w-0 flex-1 rounded-xl border border-line bg-raised px-3 text-[14px] text-ink outline-none focus:border-line-strong"
          />
          <AddButton label={t.settings.telegramAdd} disabled={disabled || !topicInput.trim()} />
        </form>
        {topicError && <p className="m-0 text-[13px] text-danger">{t.settings.telegramTopicInvalid}</p>}
      </div>
    </>
  )
}

function Chip({
  label,
  title,
  removeLabel,
  disabled,
  onRemove,
}: {
  label: string
  title?: string
  removeLabel: string
  disabled: boolean
  onRemove: () => void
}) {
  return (
    <li className="flex h-8 items-center gap-1 rounded-full border border-accent bg-accent-soft pr-1 pl-3 text-[13px] text-accent-soft-ink" title={title}>
      <span className="max-w-[220px] truncate">{label}</span>
      <button
        type="button"
        onClick={onRemove}
        disabled={disabled}
        aria-label={removeLabel}
        className="flex h-6 w-6 items-center justify-center rounded-full transition-colors hover:bg-raised disabled:opacity-60"
      >
        <Icon name="close" size={14} />
      </button>
    </li>
  )
}

function AddButton({ label, disabled }: { label: string; disabled: boolean }) {
  return (
    <button
      type="submit"
      disabled={disabled}
      className="flex h-10 items-center gap-1.5 rounded-full border border-line-strong px-4 text-[14px] font-medium text-ink transition-colors hover:bg-surface disabled:opacity-50"
    >
      <Icon name="add" size={16} />
      {label}
    </button>
  )
}
