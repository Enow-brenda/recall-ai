import { useCallback, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { api } from '../api/client'
import type { AdminStatsDto } from '../api/dto/adminDto'
import { AcceptTesterDto } from '../api/dto/testerDto'
import type { TesterRequestDto } from '../api/dto/testerDto'
import { ApiError } from '../api/real'
import { Spinner } from '../components/Controls'
import { Icon } from '../components/Icon'
import { useAuth } from '../context/AuthContext'
import { usePreferences } from '../context/PreferencesContext'

type Metric = 'messages' | 'tokens'

/** Admin panel: usage counts (never content) and the test-team join requests. */
export function Admin() {
  const { user } = useAuth()
  const { t, lang } = usePreferences()
  const [stats, setStats] = useState<AdminStatsDto | null>(null)
  const [requests, setRequests] = useState<TesterRequestDto[] | null>(null)
  const [failed, setFailed] = useState(false)
  const [metric, setMetric] = useState<Metric>('messages')

  const load = useCallback(() => {
    setFailed(false)
    api.admin.stats().then(setStats).catch(() => setFailed(true))
    api.admin.testers().then(setRequests).catch(() => setFailed(true))
  }, [])

  useEffect(load, [load])

  if (user && !user.isAdmin) return <Navigate to="/chat" replace />

  const number = (value: number) => new Intl.NumberFormat(lang).format(value)
  const replace = (updated: TesterRequestDto) => {
    setRequests((list) => list?.map((item) => (item.id === updated.id ? updated : item)) ?? null)
    api.admin.stats().then(setStats).catch(() => undefined)
  }

  return (
    <div className="mx-auto flex w-full max-w-[980px] flex-col gap-5 px-4 pt-12 pb-20 md:px-7">
      <div className="flex flex-wrap items-end justify-between gap-3 pb-3">
        <div className="flex flex-col gap-2">
          <h1 className="m-0 font-display text-[72px] leading-[0.9] font-normal">{t.admin.title}</h1>
          <p className="m-0 text-[16px] text-sub">{t.admin.lede}</p>
        </div>
        <button
          type="button"
          onClick={load}
          className="flex h-10 items-center gap-2 rounded-full border border-line-strong px-[18px] text-[14px] font-medium text-ink transition-colors hover:bg-surface"
        >
          <Icon name="refresh" size={17} />
          {t.admin.refresh}
        </button>
      </div>

      {failed && <p className="m-0 text-[14px] text-danger">{t.admin.failed}</p>}

      <div className="grid grid-cols-[repeat(auto-fit,minmax(min(200px,100%),1fr))] gap-3">
        <StatCard label={t.admin.users} value={stats && number(stats.totalUsers)} hint={stats && t.admin.newToday(stats.newUsersToday)} />
        <StatCard label={t.admin.messagesToday} value={stats && number(stats.messagesToday)} hint={stats && t.admin.activeToday(stats.activeUsersToday)} />
        <StatCard label={t.admin.tokensToday} value={stats && number(stats.tokensToday)} hint={stats && t.admin.tokensTotal(number(stats.tokensTotal))} />
        <StatCard label={t.admin.pending} value={stats && number(stats.pendingTesterRequests)} hint={t.admin.pendingHint} />
      </div>

      <section className="flex flex-col gap-4 rounded-[20px] border border-line p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="m-0 text-[17px] font-semibold">{t.admin.last14}</h2>
          <div role="radiogroup" aria-label={t.admin.last14} className="flex rounded-full border border-line p-0.5">
            {(['messages', 'tokens'] as const).map((option) => (
              <button
                key={option}
                type="button"
                role="radio"
                aria-checked={metric === option}
                onClick={() => setMetric(option)}
                className={`h-8 rounded-full px-3.5 text-[13px] font-medium transition-colors ${metric === option ? 'bg-inv text-on-inv' : 'text-sub hover:text-ink'}`}
              >
                {option === 'messages' ? t.admin.questions : t.admin.tokens}
              </button>
            ))}
          </div>
        </div>
        {stats ? <ActivityBars stats={stats} metric={metric} format={number} lang={lang} /> : <Spinner size={18} />}
        <p className="m-0 text-[12.5px] text-muted">{t.admin.countsOnly}</p>
      </section>

      <section className="flex flex-col gap-4 rounded-[20px] border border-line p-6">
        <div className="flex flex-col gap-1">
          <h2 className="m-0 text-[17px] font-semibold">{t.admin.requests}</h2>
          <p className="m-0 text-[13px] text-muted">{t.admin.requestsHint}</p>
        </div>
        {requests === null ? (
          <Spinner size={18} />
        ) : requests.length === 0 ? (
          <p className="m-0 text-[14px] text-sub">{t.admin.noRequests}</p>
        ) : (
          <ul className="m-0 flex list-none flex-col p-0">
            {requests.map((request) => (
              <TesterRow key={request.id} request={request} onChange={replace} />
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function StatCard({ label, value, hint }: { label: string; value: string | null; hint: string | null }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-2xl border border-line bg-raised p-5">
      <span className="text-[13px] text-muted">{label}</span>
      <span className="font-display text-[44px] leading-none">{value ?? '–'}</span>
      {hint && <span className="text-[12.5px] text-sub">{hint}</span>}
    </div>
  )
}

function ActivityBars({ stats, metric, format, lang }: { stats: AdminStatsDto; metric: Metric; format: (value: number) => string; lang: string }) {
  const values = stats.days.map((day) => (metric === 'messages' ? day.messages : day.tokens))
  const highest = Math.max(1, ...values)
  const dayLabel = (day: string) => new Date(`${day}T00:00:00Z`).toLocaleDateString(lang, { day: 'numeric', month: 'short', timeZone: 'UTC' })
  return (
    <div className="flex h-[180px] items-end gap-1.5" role="list">
      {stats.days.map((day, index) => {
        const value = values[index]
        const today = index === stats.days.length - 1
        return (
          <div key={day.day} role="listitem" className="group flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-1.5" title={`${dayLabel(day.day)}: ${format(value)}`}>
            <span className="text-[11px] text-muted opacity-0 transition-opacity group-hover:opacity-100 max-sm:hidden">{format(value)}</span>
            <div
              className={`w-full rounded-t-md ${today ? 'bg-accent' : 'bg-line-strong'}`}
              style={{ height: `${Math.max(2, (value / highest) * 130)}px` }}
              aria-label={`${dayLabel(day.day)}: ${format(value)}`}
            />
            <span className="truncate text-[10.5px] text-muted">{dayLabel(day.day)}</span>
          </div>
        )
      })}
    </div>
  )
}

function TesterRow({ request, onChange }: { request: TesterRequestDto; onChange: (updated: TesterRequestDto) => void }) {
  const { t, lang } = usePreferences()
  const [noteOpen, setNoteOpen] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState<'accept' | 'decline' | null>(null)
  const [error, setError] = useState<string | null>(null)

  const act = async (action: 'accept' | 'decline') => {
    setBusy(action)
    setError(null)
    try {
      onChange(action === 'accept' ? await api.admin.accept(request.id, new AcceptTesterDto(note)) : await api.admin.decline(request.id))
      setNoteOpen(false)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t.admin.failed)
      // Accepting can succeed even when the email fails: show the new status.
      api.admin.testers().then((list) => list.forEach((item) => item.id === request.id && onChange(item))).catch(() => undefined)
    } finally {
      setBusy(null)
    }
  }

  const statusClass = { pending: 'bg-accent-soft text-accent-soft-ink', accepted: 'bg-ok-soft text-ok', declined: 'bg-surface text-muted' }[request.status]
  const emailMissing = request.status === 'accepted' && !request.notifiedAt
  return (
    <li className="flex flex-col gap-2.5 border-b border-line py-4 last:border-b-0">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-0.5">
          <span className="flex flex-wrap items-center gap-2 text-[15px] font-medium">
            {request.name}
            <span className={`rounded-full px-2 py-0.5 text-[11.5px] font-medium ${statusClass}`}>{t.admin.status[request.status]}</span>
          </span>
          <a href={`mailto:${request.email}`} className="text-[13.5px] text-sub underline-offset-4 hover:underline">{request.email}</a>
          <span className="text-[12px] text-muted">{request.createdAt.toLocaleString(lang, { dateStyle: 'medium', timeStyle: 'short' })}</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {(request.status === 'pending' || emailMissing) && (
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => (noteOpen || emailMissing ? void act('accept') : setNoteOpen(true))}
              className="flex h-9 items-center gap-1.5 rounded-full bg-accent px-4 text-[13.5px] font-semibold text-on-accent transition-colors hover:bg-accent-hover disabled:opacity-60"
            >
              {busy === 'accept' ? <Spinner size={14} /> : <Icon name={emailMissing ? 'forward_to_inbox' : 'check'} size={16} />}
              {emailMissing ? t.admin.sendAgain : noteOpen ? t.admin.acceptSend : t.admin.accept}
            </button>
          )}
          {request.status === 'pending' && (
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void act('decline')}
              className="flex h-9 items-center gap-1.5 rounded-full border border-line-strong px-4 text-[13.5px] font-medium text-ink transition-colors hover:bg-surface disabled:opacity-60"
            >
              {busy === 'decline' && <Spinner size={14} />}
              {t.admin.decline}
            </button>
          )}
        </div>
      </div>
      {request.motivation && <p className="m-0 max-w-[680px] text-[14px] leading-relaxed whitespace-pre-line text-sub">“{request.motivation}”</p>}
      {noteOpen && request.status === 'pending' && (
        <div className="flex flex-col gap-1.5">
          <label htmlFor={`note-${request.id}`} className="text-[13px] font-medium">
            {t.admin.note} <span className="font-normal text-muted">{t.testers.optional}</span>
          </label>
          <textarea
            id={`note-${request.id}`}
            rows={2}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder={t.admin.notePh}
            className="resize-y rounded-xl border border-line-strong bg-raised px-3.5 py-2.5 text-[14px] text-ink outline-none focus:border-ink"
          />
        </div>
      )}
      {request.status === 'accepted' && request.notifiedAt && (
        <span className="text-[12.5px] text-muted">{t.admin.emailed(request.notifiedAt.toLocaleString(lang, { dateStyle: 'medium', timeStyle: 'short' }))}</span>
      )}
      {error && <span className="text-[13px] text-danger">{error}</span>}
    </li>
  )
}
