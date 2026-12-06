import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import type { AccountSummaryDto } from '../api/dto/accountDto'
import type { ConversationDto } from '../api/dto/chatDto'
import type { UserProfileDto } from '../api/dto/userDto'
import { usePreferences } from '../context/PreferencesContext'
import type { Strings } from '../i18n/strings'
import { Icon } from './Icon'
import { InstallAppButton } from './InstallAppButton'
import { Logo } from './Logo'
import { Spinner } from './Controls'
import { ToggleSwitch } from './ToggleSwitch'

interface SidebarProps {
  user: UserProfileDto | null
  conversations: ConversationDto[]
  activeConversationId: string | null
  accounts: AccountSummaryDto[]
  togglingAccountId: string | null
  creatingConversation: boolean
  selectingConversationId: string | null
  settingsActive: boolean
  subscriptionsActive: boolean
  onNewChat: () => void
  onSelectConversation: (id: string) => void
  onDeleteConversation: (conversation: ConversationDto) => void
  onToggleAccount: (id: string, checked: boolean) => void
  onOpenAccounts: () => void
  onOpenSettings: () => void
  onOpenSubscriptions: () => void
  onOpenHelp: () => void
  onHome: () => void
  open: boolean
  onClose: () => void
}

export function Sidebar({
  user,
  conversations,
  activeConversationId,
  accounts,
  togglingAccountId,
  creatingConversation,
  selectingConversationId,
  settingsActive,
  subscriptionsActive,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  onToggleAccount,
  onOpenAccounts,
  onOpenSettings,
  onOpenSubscriptions,
  onOpenHelp,
  onHome,
  open,
  onClose,
}: SidebarProps) {
  const { t } = usePreferences()
  const [query, setQuery] = useState('')
  const navigate = useNavigate()
  const adminActive = useLocation().pathname === '/admin'

  const filtered = conversations.filter((c) => c.title.toLowerCase().includes(query.toLowerCase()))
  const groups = groupByDay(filtered, t)
  const planName = user?.plan.name && user.plan.name.toLowerCase() !== 'free' ? t.sidebar.plan(user.plan.name) : t.sidebar.freePlan
  const quota = user ? `${user.planUsage}/${user.plan.maxDailyQueries}` : ''

  const content = (
    <div className="flex h-full flex-col gap-4 border-r border-line bg-surface px-3.5 py-[18px] text-ink">
      <div className="flex items-center justify-between px-1.5">
        <button type="button" onClick={onHome} className="text-ink">
          <Logo size={28} />
        </button>
        <button
          type="button"
          onClick={onClose}
          className="flex h-8 w-8 items-center justify-center rounded-full text-muted hover:bg-raised md:hidden"
          aria-label={t.shell.closeMenu}
        >
          <Icon name="close" size={18} />
        </button>
      </div>

      <button
        type="button"
        onClick={() => {
          onNewChat()
          onClose()
        }}
        disabled={creatingConversation}
        className="flex h-[42px] items-center justify-center gap-2 rounded-full bg-inv text-[14px] font-medium text-on-inv transition-opacity hover:opacity-85 disabled:cursor-wait disabled:opacity-70"
      >
        {creatingConversation ? <Spinner size={16} /> : <Icon name="add" size={17} />}
        {t.shell.newChat}
      </button>

      <div className="flex h-[38px] items-center gap-2 rounded-xl border border-line bg-raised px-3">
        <Icon name="search" size={16} className="text-muted" />
        <label htmlFor="sb-search" className="sr-only">{t.sidebar.search}</label>
        <input
          id="sb-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t.sidebar.search}
          className="min-w-0 flex-1 bg-transparent text-[13.5px] text-ink outline-none placeholder:text-muted"
        />
      </div>

      <nav aria-label={t.sidebar.history} className="hide-scrollbar flex min-h-0 flex-1 flex-col overflow-y-auto">
        {filtered.length === 0 && <p className="px-2.5 py-2 text-[13.5px] text-muted">{t.sidebar.empty}</p>}
        {groups.map((group) => (
          <div key={group.label} className="mb-2 flex flex-col gap-0.5">
            <span className="px-2.5 pt-2 pb-1 text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{group.label}</span>
            {group.items.map((c) => {
              const active = activeConversationId === c.id && !settingsActive && !subscriptionsActive && !adminActive
              return (
                <div
                  key={c.id}
                  className={`group flex items-center rounded-[10px] border transition-colors ${
                    active ? 'border-line bg-raised' : 'border-transparent hover:bg-raised/70'
                  }`}
                >
                  <button
                    type="button"
                    aria-current={active ? 'page' : undefined}
                    onClick={() => {
                      onSelectConversation(c.id)
                      onClose()
                    }}
                    disabled={selectingConversationId === c.id}
                    className={`flex min-w-0 flex-1 items-center gap-2 px-2.5 py-[9px] text-left text-[13.5px] disabled:cursor-wait ${
                      active ? 'text-ink' : 'text-sub'
                    }`}
                  >
                    <span className="truncate">{c.title}</span>
                    {selectingConversationId === c.id && <Spinner size={13} className="ml-auto shrink-0" />}
                  </button>
                  <button
                    type="button"
                    aria-label={`${t.shell.deleteChat}: ${c.title}`}
                    title={t.shell.deleteChat}
                    onClick={() => onDeleteConversation(c)}
                    className={`mr-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-muted transition-opacity hover:text-danger focus-visible:opacity-100 ${
                      active ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'
                    }`}
                  >
                    <Icon name="delete" size={15} />
                  </button>
                </div>
              )
            })}
          </div>
        ))}
      </nav>

      {accounts.length > 0 && (
        <div className="flex flex-col gap-0.5 border-t border-line pt-3">
          <span className="px-2.5 pb-1 text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.sidebar.sources}</span>
          <ul className="hide-scrollbar m-0 flex max-h-[150px] list-none flex-col overflow-y-auto p-0">
            {accounts.map((acc) => (
              <li key={acc.id} className="flex items-center justify-between gap-2 rounded-[10px] px-2.5 py-1.5">
                <span className="flex min-w-0 items-center gap-2 text-[13.5px]">
                  <Icon name="mail" size={16} className="shrink-0 text-muted" />
                  <span className="truncate">{acc.displayLabel}</span>
                </span>
                <ToggleSwitch
                  checked={acc.isActive}
                  busy={togglingAccountId === acc.id}
                  onChange={(v) => onToggleAccount(acc.id, v)}
                  label={t.sidebar.toggle(acc.displayLabel)}
                />
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex flex-col gap-0.5 border-t border-line pt-3">
        <button
          type="button"
          onClick={onOpenAccounts}
          className="flex items-center gap-2.5 rounded-[10px] px-2.5 py-[9px] text-[13.5px] text-ink transition-colors hover:bg-raised"
        >
          <Icon name="alternate_email" size={17} className="text-muted" />
          {t.sidebar.accounts}
          <span className="ml-auto font-mono text-[12px] text-muted">{accounts.length}</span>
        </button>
        <button
          type="button"
          onClick={() => {
            onOpenSubscriptions()
            onClose()
          }}
          aria-current={subscriptionsActive ? 'page' : undefined}
          className={`flex items-center gap-2.5 rounded-[10px] px-2.5 py-[9px] text-[13.5px] text-ink transition-colors hover:bg-raised ${
            subscriptionsActive ? 'bg-raised' : ''
          }`}
        >
          <Icon name="unsubscribe" size={17} className="text-muted" />
          {t.sidebar.subscriptions}
        </button>
        <button
          type="button"
          onClick={onOpenHelp}
          className="flex items-center gap-2.5 rounded-[10px] px-2.5 py-[9px] text-[13.5px] text-ink transition-colors hover:bg-raised"
        >
          <Icon name="help" size={17} className="text-muted" />
          {t.sidebar.help}
        </button>
        {user?.isAdmin && (
          <button
            type="button"
            onClick={() => {
              navigate('/admin')
              onClose()
            }}
            aria-current={adminActive ? 'page' : undefined}
            className={`flex items-center gap-2.5 rounded-[10px] px-2.5 py-[9px] text-[13.5px] text-ink transition-colors hover:bg-raised ${
              adminActive ? 'bg-raised' : ''
            }`}
          >
            <Icon name="admin_panel_settings" size={17} className="text-muted" />
            {t.sidebar.admin}
          </button>
        )}
        <InstallAppButton variant="sidebar" />
      </div>

      <button
        type="button"
        onClick={() => {
          onOpenSettings()
          onClose()
        }}
        aria-current={settingsActive ? 'page' : undefined}
        className={`flex items-center gap-2.5 rounded-[14px] border p-2.5 text-left text-ink transition-colors ${
          settingsActive ? 'border-line bg-raised' : 'border-transparent hover:bg-raised/70'
        }`}
      >
        {user?.profilePictureUrl ? (
          <img src={user.profilePictureUrl} alt="" className="h-[34px] w-[34px] rounded-full object-cover" />
        ) : (
          <span className="flex h-[34px] w-[34px] items-center justify-center rounded-full bg-inv text-[13px] font-semibold text-on-inv">
            {initials(user?.name ?? user?.primaryEmail ?? 'R')}
          </span>
        )}
        <span className="flex min-w-0 flex-col">
          <span className="truncate text-[13.5px] font-medium">{user?.name ?? user?.primaryEmail}</span>
          <span className="text-[12px] text-muted">
            {planName} · {quota}
          </span>
        </span>
        <Icon name="settings" size={17} className="ml-auto text-muted" />
      </button>
    </div>
  )

  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[288px] md:block">{content}</aside>
      {open && (
        <div className="fixed inset-0 z-40 md:hidden">
          <div className="absolute inset-0 bg-scrim" onClick={onClose} />
          <aside className="absolute inset-y-0 left-0 w-[288px] max-w-[85vw]">{content}</aside>
        </div>
      )}
    </>
  )
}

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  return ((parts[0]?.[0] ?? 'R') + (parts[1]?.[0] ?? '')).toUpperCase()
}

type DayGroup = { label: string; items: ConversationDto[] }

function groupByDay(conversations: ConversationDto[], t: Strings): DayGroup[] {
  const now = new Date()
  const todayStart = startOfDay(now).getTime()
  const yesterdayStart = todayStart - 86_400_000
  const weekStart = todayStart - 6 * 86_400_000

  const sorted = [...conversations].sort((a, b) => b.lastModifiedAt.getTime() - a.lastModifiedAt.getTime())
  const buckets: DayGroup[] = [
    { label: t.sidebar.today, items: [] },
    { label: t.sidebar.yesterday, items: [] },
    { label: t.sidebar.week, items: [] },
    { label: t.sidebar.older, items: [] },
  ]

  for (const c of sorted) {
    const d = startOfDay(c.lastModifiedAt).getTime()
    if (d >= todayStart) buckets[0].items.push(c)
    else if (d >= yesterdayStart) buckets[1].items.push(c)
    else if (d >= weekStart) buckets[2].items.push(c)
    else buckets[3].items.push(c)
  }
  return buckets.filter((b) => b.items.length > 0)
}

function startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate())
}
