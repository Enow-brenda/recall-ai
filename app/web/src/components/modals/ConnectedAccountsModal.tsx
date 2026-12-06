import { useEffect, useState } from 'react'
import type { ProviderInfoDto } from '../../api/dto/accountDto'
import { api } from '../../api/client'
import { useChat } from '../../context/ChatContext'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { Modal } from '../Modal'
import { Spinner } from '../Controls'
import { SyncingEnvelope } from '../SyncingEnvelope'
import { ToggleSwitch } from '../ToggleSwitch'

interface ConnectedAccountsModalProps {
  open: boolean
  onClose: () => void
  onAdd: () => void
  onManaged?: () => void
}

export function ConnectedAccountsModal({ open, onClose, onAdd, onManaged }: ConnectedAccountsModalProps) {
  const chat = useChat()
  const { t } = usePreferences()
  const [providers, setProviders] = useState<ProviderInfoDto[]>([])
  const [syncing, setSyncing] = useState<string | null>(null)
  const [syncResult, setSyncResult] = useState<Record<string, 'ok' | 'error'>>({})

  useEffect(() => {
    if (!open) return
    void api.accounts.providers().then(setProviders)
    onManaged?.()
  }, [open]) // eslint-disable-line react-hooks/exhaustive-deps

  const sync = async (accountId: string) => {
    setSyncing(accountId)
    try {
      await api.accounts.sync(accountId)
      setSyncResult((prev) => ({ ...prev, [accountId]: 'ok' }))
      void chat.refreshAccounts()
    } catch {
      setSyncResult((prev) => ({ ...prev, [accountId]: 'error' }))
    } finally {
      setSyncing(null)
    }
  }

  const upcoming = providers.filter((p) => !p.isActive)

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t.accounts.title}
      description={t.accounts.lede}
      footer={
        <>
          <button type="button" onClick={onClose} className="flex h-[42px] items-center rounded-full px-[18px] text-[14px] font-medium text-muted hover:text-ink">
            {t.accounts.done}
          </button>
          <button
            type="button"
            onClick={onAdd}
            className="flex h-[42px] items-center gap-2 rounded-full bg-accent px-5 text-[14px] font-semibold text-on-accent transition-colors hover:bg-accent-hover"
          >
            <Icon name="add" size={16} />
            {t.accounts.add}
          </button>
        </>
      }
    >
      <ul className="m-0 flex list-none flex-col p-0">
        {chat.accounts.length === 0 && <li className="py-3 text-[14px] text-muted">{t.accounts.none}</li>}
        {chat.accounts.map((acc) => (
          <li key={acc.id} className="flex flex-col gap-2 border-t border-line py-3.5">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-surface">
                <Icon name="mail" size={18} />
              </span>
              <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                <span className="truncate text-[14.5px] font-medium">{acc.accountIdentifier}</span>
                <span className="truncate text-[12.5px] text-muted">
                  {acc.displayLabel} · {acc.isActive ? t.accounts.active : t.accounts.pausedMeta}
                </span>
                <span className="truncate text-[12.5px] text-muted">
                  {acc.isSyncing ? t.accounts.syncingNow : t.accounts.syncedBack(t.chat.period(acc.syncMonths))}
                </span>
              </div>
              {acc.isSyncing && <SyncingEnvelope size={34} className="shrink-0 text-ink" />}
              <button
                type="button"
                onClick={() => void sync(acc.id)}
                disabled={syncing !== null || acc.isSyncing}
                className="flex h-[34px] items-center gap-1.5 rounded-full border border-line-strong px-3.5 text-[13px] font-medium text-ink transition-colors hover:bg-surface disabled:opacity-60"
              >
                {syncing === acc.id ? <Spinner size={14} /> : <Icon name="sync" size={15} />}
                {syncing === acc.id ? t.accounts.syncing : t.accounts.sync}
              </button>
              <ToggleSwitch
                checked={acc.isActive}
                busy={chat.togglingAccountId === acc.id}
                onChange={(v) => void chat.toggleAccount(acc.id, v)}
                label={t.sidebar.toggle(acc.accountIdentifier)}
              />
            </div>
            {acc.syncError && !acc.isSyncing && (
              <p className="m-0 flex items-center gap-2 rounded-xl bg-danger-soft px-3.5 py-2.5 text-[13px] text-danger">
                <Icon name="error" size={15} />
                {acc.syncError}
              </p>
            )}
            {syncResult[acc.id] && !acc.syncError && (
              <p
                className={`m-0 flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-[13px] ${
                  syncResult[acc.id] === 'ok' ? 'bg-ok-soft text-ok' : 'bg-danger-soft text-danger'
                }`}
              >
                <Icon name={syncResult[acc.id] === 'ok' ? 'check' : 'error'} size={15} />
                {syncResult[acc.id] === 'ok' ? t.accounts.syncStarted : t.accounts.syncFailed}
              </p>
            )}
          </li>
        ))}
      </ul>

      {upcoming.length > 0 && (
        <div className="flex flex-col gap-2.5">
          <span className="text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.common.comingSoon}</span>
          <div className="flex flex-wrap gap-2">
            {upcoming.map((p) => (
              <span key={p.key} className="rounded-full border border-dashed border-line-strong px-3 py-[7px] text-[13px] text-muted">
                {p.displayName}
              </span>
            ))}
          </div>
        </div>
      )}
    </Modal>
  )
}
