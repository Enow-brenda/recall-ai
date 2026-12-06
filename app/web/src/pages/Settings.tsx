import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import type { UsageStatsDto, UserProfileDto } from '../api/dto/userDto'
import { DELETE_CONFIRMATION, DeleteAccountDto } from '../api/dto/userDto'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useChat } from '../context/ChatContext'
import { usePreferences } from '../context/PreferencesContext'
import { useUI } from '../context/UIContext'
import { Icon } from '../components/Icon'
import { ProgressBar } from '../components/ProgressBar'
import { Segmented, Spinner } from '../components/Controls'
import { PushSection } from '../components/PushSection'
import { TelegramSection } from '../components/TelegramSection'
import { ToggleSwitch } from '../components/ToggleSwitch'

export function Settings() {
  const { user, logout } = useAuth()
  const chat = useChat()
  const ui = useUI()
  const { t, lang, setLang, theme, setTheme, num } = usePreferences()
  const navigate = useNavigate()
  const [stats, setStats] = useState<UsageStatsDto | null>(null)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [confirmText, setConfirmText] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [syncing, setSyncing] = useState<string | null>(null)

  useEffect(() => {
    api.users.stats().then(setStats).catch(() => setStats(null))
  }, [])

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  const requestDelete = () => {
    setConfirmText('')
    setDeleteError(null)
    setConfirmDelete(true)
  }

  const handleDelete = async () => {
    if (confirmText !== DELETE_CONFIRMATION || deleting) return
    setDeleting(true)
    setDeleteError(null)
    try {
      await api.users.delete(new DeleteAccountDto(confirmText))
    } catch {
      setDeleteError(t.settings.deleteFailed)
      setDeleting(false)
      return
    }
    await logout()
    navigate('/', { replace: true })
  }

  const syncNow = async (id: string) => {
    setSyncing(id)
    try {
      await api.accounts.sync(id)
    } finally {
      setSyncing(null)
    }
  }

  const quotaUsed = stats?.quotaUsed ?? user?.planUsage ?? 0
  const quotaLimit = stats?.quotaLimit ?? user?.plan.maxDailyQueries ?? 0
  const memoryGb = user?.plan.memoryLimitGb ?? 0

  const statsGrid = stats
    ? [
        { label: t.settings.emails, value: stats.emailsIndexed },
        { label: t.settings.attachments, value: stats.attachments },
        { label: t.settings.links, value: stats.links },
        { label: t.settings.messages, value: stats.messagesSent },
      ]
    : []

  return (
    <div className="mx-auto flex w-full max-w-[820px] flex-col gap-5 px-4 pt-12 pb-20 md:px-7">
      <div className="flex flex-col gap-2 pb-3">
        <h1 className="m-0 font-display text-[72px] leading-[0.9] font-normal">{t.settings.title}</h1>
        <p className="m-0 text-[16px] text-sub">{t.settings.lede}</p>
      </div>

      <Section title={t.settings.prefs}>
        <Row label={t.settings.language} hint={t.settings.languageHint}>
          <Segmented
            label={t.settings.language}
            value={lang}
            onChange={setLang}
            options={[
              { value: 'en', label: 'English' },
              { value: 'fr', label: 'Français' },
            ]}
          />
        </Row>
        <Row label={t.settings.appearance} hint={t.settings.appearanceHint} last>
          <Segmented
            label={t.settings.appearance}
            value={theme}
            onChange={setTheme}
            options={[
              { value: 'light', label: t.settings.light },
              { value: 'dark', label: t.settings.dark },
            ]}
          />
        </Row>
      </Section>

      <section className="flex flex-wrap items-center gap-4 rounded-[20px] border border-line p-6">
        <Avatar user={user} />
        <div className="flex min-w-0 flex-1 flex-col gap-0.5">
          <span className="truncate text-[17px] font-semibold">{user?.name ?? user?.primaryEmail}</span>
          <span className="truncate text-[14px] text-muted">{user?.primaryEmail}</span>
        </div>
        <button
          type="button"
          onClick={() => void handleLogout()}
          className="flex h-10 items-center rounded-full border border-line-strong px-[18px] text-[14px] font-medium text-ink transition-colors hover:bg-surface"
        >
          {t.common.logOut}
        </button>
      </section>

      <Section
        title={t.settings.plan}
        aside={
          <span className="rounded-full border border-line bg-surface px-2.5 py-1 text-[12px] font-medium text-sub">
            {user?.plan.name && user.plan.name.toLowerCase() !== 'free' ? user.plan.name : t.sidebar.freePlan}
          </span>
        }
      >
        <div className="flex items-end gap-2.5">
          <span className="font-display text-[56px] leading-[0.85]">
            {quotaUsed} / {quotaLimit}
          </span>
          <span className="pb-1 text-[14px] text-muted">{t.settings.used}</span>
        </div>
        <ProgressBar value={(quotaUsed / Math.max(quotaLimit, 1)) * 100} label={t.settings.used} />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="text-[13px] text-muted">{t.settings.resets}</span>
          <button
            type="button"
            disabled
            title={t.settings.upgradeSoon}
            className="flex h-10 cursor-not-allowed items-center rounded-full bg-inv px-[18px] text-[14px] font-medium text-on-inv opacity-60"
          >
            {t.settings.upgrade}
          </button>
        </div>
      </Section>

      <Section
        title={t.settings.accounts}
        aside={
          <button
            type="button"
            onClick={() => ui.openModal('add-account')}
            className="flex h-10 items-center gap-2 rounded-full bg-accent px-[18px] text-[14px] font-semibold text-on-accent transition-colors hover:bg-accent-hover"
          >
            <Icon name="add" size={16} />
            {t.settings.addAccount}
          </button>
        }
      >
        <ul className="m-0 flex list-none flex-col p-0">
          {chat.accounts.length === 0 && <li className="py-3 text-[14px] text-muted">{t.accounts.none}</li>}
          {chat.accounts.map((acc) => (
            <li key={acc.id} className="flex flex-wrap items-center gap-3.5 border-t border-line py-3.5">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-line bg-surface">
                <Icon name="mail" size={18} />
              </span>
              <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                <span className="truncate text-[14.5px] font-medium">{acc.displayLabel}</span>
                <span className="truncate text-[13px] text-muted">{acc.accountIdentifier}</span>
              </div>
              <span
                className={`rounded-full px-2.5 py-1 text-[12px] font-medium ${
                  acc.isActive ? 'bg-ok-soft text-ok' : 'border border-line bg-surface text-muted'
                }`}
              >
                {acc.isActive ? t.common.connected : t.common.paused}
              </span>
              <button
                type="button"
                onClick={() => void syncNow(acc.id)}
                disabled={syncing !== null}
                aria-label={t.settings.syncNow}
                title={t.settings.syncNow}
                className="flex h-9 w-9 items-center justify-center rounded-full border border-line text-ink transition-colors hover:bg-surface disabled:opacity-60"
              >
                {syncing === acc.id ? <Spinner size={15} /> : <Icon name="sync" size={16} />}
              </button>
              <ToggleSwitch
                checked={acc.isActive}
                busy={chat.togglingAccountId === acc.id}
                onChange={(v) => void chat.toggleAccount(acc.id, v)}
                label={t.sidebar.toggle(acc.displayLabel)}
              />
            </li>
          ))}
        </ul>
      </Section>

      <PushSection />
      <TelegramSection />

      <Section title={t.settings.indexed}>
        <div className="grid grid-cols-[repeat(auto-fit,minmax(150px,1fr))] gap-3">
          {statsGrid.map((s) => (
            <div key={s.label} className="flex flex-col gap-1.5 rounded-2xl bg-surface p-4">
              <span className="font-display text-[48px] leading-[0.9]">{num(s.value)}</span>
              <span className="text-[13px] text-muted">{s.label}</span>
            </div>
          ))}
        </div>
        {stats && memoryGb > 0 && (
          <div className="flex flex-col gap-2">
            <span className="text-[13px] text-muted">
              {t.settings.storage(formatStorage(stats.storageUsed), formatGB(memoryGb))}
            </span>
            <ProgressBar value={(stats.storageUsed / (memoryGb * 1024 ** 3)) * 100} tone="accent" />
          </div>
        )}
      </Section>

      <section className="flex flex-col gap-4 rounded-[20px] border border-danger-line p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex max-w-[520px] flex-col gap-1">
            <h2 className="m-0 text-[17px] font-semibold text-danger">{t.settings.deleteTitle}</h2>
            <p className="m-0 text-[14px] leading-relaxed text-sub">{t.settings.deleteBody}</p>
          </div>
          {!confirmDelete && (
            <button
              type="button"
              onClick={requestDelete}
              className="flex h-10 items-center rounded-full bg-danger-soft px-[18px] text-[14px] font-semibold text-danger"
            >
              {t.settings.deleteCta}
            </button>
          )}
        </div>
        {confirmDelete && (
          <div className="flex flex-wrap items-center gap-3">
            <label htmlFor="delete-confirm" className="text-[14px]">
              {t.settings.deleteConfirm}
            </label>
            <input
              id="delete-confirm"
              type="text"
              placeholder="DELETE"
              value={confirmText}
              onChange={(e) => setConfirmText(e.target.value)}
              className="h-10 w-40 rounded-xl border border-danger bg-raised px-3 text-[14px] text-ink outline-none"
            />
            <button
              type="button"
              onClick={() => void handleDelete()}
              disabled={confirmText !== DELETE_CONFIRMATION || deleting}
              className="flex h-10 items-center gap-2 rounded-full bg-danger px-[18px] text-[14px] font-semibold text-on-danger disabled:cursor-not-allowed disabled:opacity-50"
            >
              {deleting && <Spinner size={15} />}
              {deleting ? t.settings.deleting : t.settings.deleteCta}
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              disabled={deleting}
              className="flex h-10 items-center rounded-full px-4 text-[14px] text-muted hover:text-ink"
            >
              {t.common.cancel}
            </button>
            {deleteError && <p className="m-0 w-full text-[13px] text-danger">{deleteError}</p>}
          </div>
        )}
      </section>
    </div>
  )
}

function Section({ title, aside, children }: { title: string; aside?: ReactNode; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-4 rounded-[20px] border border-line p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="m-0 text-[17px] font-semibold">{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  )
}

function Row({ label, hint, last = false, children }: { label: string; hint: string; last?: boolean; children: ReactNode }) {
  return (
    <div className={`flex flex-wrap items-center justify-between gap-3 ${last ? '' : 'border-b border-line pb-[18px]'}`}>
      <div className="flex flex-col gap-0.5">
        <span className="text-[14.5px] font-medium">{label}</span>
        <span className="text-[13px] text-muted">{hint}</span>
      </div>
      {children}
    </div>
  )
}

function Avatar({ user }: { user: UserProfileDto | null }) {
  if (user?.profilePictureUrl) {
    return <img src={user.profilePictureUrl} alt="" className="h-14 w-14 rounded-full object-cover" />
  }
  return (
    <span className="flex h-14 w-14 items-center justify-center rounded-full bg-inv text-[18px] font-semibold text-on-inv">
      {(user?.name ?? user?.primaryEmail ?? 'R')[0].toUpperCase()}
    </span>
  )
}

function formatGB(gb: number) {
  return gb < 1 ? `${Math.round(gb * 1000)} MB` : `${gb.toFixed(1)} GB`
}

function formatStorage(bytes: number) {
  if (bytes >= 1024 ** 3) return `${(bytes / 1024 ** 3).toFixed(2)} GB`
  if (bytes >= 1024 ** 2) return `${Math.max(1, Math.round(bytes / 1024 ** 2))} MB`
  return `${Math.max(1, Math.round(bytes / 1024))} KB`
}
