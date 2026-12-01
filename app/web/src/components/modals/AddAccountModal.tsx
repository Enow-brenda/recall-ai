import { useEffect, useState } from 'react'
import type { AccountSummaryDto, ProviderInfoDto } from '../../api/dto/account_dto'
import { api, USE_MOCK_API } from '../../api/client'
import { usePreferences } from '../../context/PreferencesContext'
import { Icon } from '../Icon'
import { Modal } from '../Modal'
import { Spinner } from '../Controls'

interface AddAccountModalProps {
  open: boolean
  onClose: () => void
  onAdded?: () => void
}

export function AddAccountModal({ open, onClose, onAdded }: AddAccountModalProps) {
  const { t } = usePreferences()
  const [providers, setProviders] = useState<ProviderInfoDto[]>([])
  const [accounts, setAccounts] = useState<AccountSummaryDto[]>([])
  const [picked, setPicked] = useState<string | null>(null)
  const [connecting, setConnecting] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!open) return
    setLoading(true)
    void Promise.all([api.accounts.providers(), api.accounts.list()])
      .then(([p, a]) => {
        setProviders(p)
        setAccounts(a)
        setPicked(p.find((x) => x.isActive)?.key ?? null)
      })
      .finally(() => setLoading(false))
  }, [open])

  const connect = async () => {
    if (!picked) return
    setConnecting(true)
    try {
      if (USE_MOCK_API) {
        await new Promise((r) => setTimeout(r, 900))
        await api.accounts.connect(picked)
        setAccounts(await api.accounts.list())
        onAdded?.()
      } else {
        const { redirectUrl } = await api.accounts.connect(picked)
        window.location.href = redirectUrl
      }
    } finally {
      setConnecting(false)
    }
  }

  const connectedCount = (key: string) => accounts.filter((a) => a.providerKey === key).length

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t.addSource.title}
      description={t.addSource.lede}
      footer={
        <>
          <button type="button" onClick={onClose} className="flex h-[42px] items-center rounded-full px-[18px] text-[14px] font-medium text-muted hover:text-ink">
            {t.common.cancel}
          </button>
          <button
            type="button"
            onClick={() => void connect()}
            disabled={!picked || connecting}
            className="flex h-[42px] items-center gap-2 rounded-full bg-accent px-5 text-[14px] font-semibold text-on-accent transition-colors hover:bg-accent-hover disabled:opacity-60"
          >
            {connecting && <Spinner size={15} />}
            {connecting ? t.addSource.connecting : t.addSource.continue}
          </button>
        </>
      }
    >
      {loading ? (
        <div className="flex h-28 items-center justify-center gap-2 text-[14px] text-muted">
          <Spinner size={16} />
          {t.addSource.loading}
        </div>
      ) : (
        <div role="radiogroup" aria-label={t.addSource.title} className="grid grid-cols-[repeat(auto-fit,minmax(200px,1fr))] gap-2.5">
          {providers.map((p) => {
            const on = picked === p.key
            const count = connectedCount(p.key)
            return (
              <button
                key={p.key}
                type="button"
                role="radio"
                aria-checked={on}
                disabled={!p.isActive}
                onClick={() => setPicked(p.key)}
                className={`flex flex-col gap-2 rounded-2xl px-4 py-3.5 text-left text-ink transition-colors disabled:cursor-not-allowed disabled:opacity-70 ${
                  on ? 'border-2 border-ink bg-raised' : 'border border-line bg-surface'
                }`}
              >
                <span className="flex w-full items-center justify-between gap-2">
                  <span className="text-[15px] font-semibold">{p.displayName}</span>
                  <span
                    className={`box-border h-[18px] w-[18px] rounded-full ${on ? 'border-[6px] border-ink' : 'border-2 border-line-strong'}`}
                  />
                </span>
                <span
                  className={`self-start rounded-full px-[9px] py-[3px] text-[11.5px] font-medium ${
                    p.isActive ? 'bg-ok-soft text-ok' : 'text-muted'
                  }`}
                >
                  {!p.isActive ? t.common.comingSoon : count > 0 ? `${t.common.connected} · ${count}` : t.common.available}
                </span>
              </button>
            )
          })}
        </div>
      )}

      <p className="m-0 flex gap-2 text-[13px] leading-normal text-muted">
        <Icon name="lock" size={15} className="mt-0.5 shrink-0" />
        {t.addSource.privacy}
      </p>
    </Modal>
  )
}
