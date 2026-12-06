import { useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../../api/client'
import { JoinTestTeamDto, MAX_MOTIVATION_CHARS } from '../../api/dto/testerDto'
import { ApiError } from '../../api/real'
import { usePreferences } from '../../context/PreferencesContext'
import { PAGE_CONTAINER } from '../../layout/pageContainer'
import { Spinner } from '../Controls'
import { Icon } from '../Icon'

const FIELD =
  'h-[46px] rounded-xl border border-line-strong bg-raised px-4 text-[15px] text-ink outline-none transition-colors placeholder:text-muted focus:border-ink'

/** Landing section: ask to join the test team (name, email, optional motivation). */
export function TestTeamSection() {
  const { t } = usePreferences()
  const [form, setForm] = useState({ name: '', email: '', motivation: '' })
  const [sending, setSending] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setSending(true)
    setError(null)
    try {
      await api.testers.join(new JoinTestTeamDto(form.name.trim(), form.email.trim(), form.motivation.trim()))
      setSent(true)
      setForm({ name: '', email: '', motivation: '' })
    } catch (err) {
      setError(err instanceof ApiError && err.status === 429 ? t.testers.tooMany : t.testers.failed)
    } finally {
      setSending(false)
    }
  }

  return (
    <section id="testers" className="border-t border-line">
      <div className={`${PAGE_CONTAINER} grid grid-cols-[repeat(auto-fit,minmax(min(320px,100%),1fr))] gap-12 py-24`}>
        <div className="flex flex-col gap-4">
          <span className="inline-flex items-center gap-2 self-start rounded-full border border-line px-3 py-1.5 text-[12.5px] font-medium text-muted">
            <span className="h-[7px] w-[7px] rounded-full bg-accent" />
            {t.testers.eyebrow}
          </span>
          <h2 className="m-0 font-display text-[clamp(48px,6vw,84px)] leading-[0.9] font-normal">{t.testers.title}</h2>
          <p className="m-0 max-w-[440px] text-[16px] leading-relaxed text-sub">{t.testers.lede}</p>
        </div>
        {sent ? (
          <div className="flex flex-col items-start justify-center gap-3 rounded-3xl border border-line bg-raised p-8" role="status">
            <Icon name="check_circle" size={28} className="text-ok" />
            <h3 className="m-0 text-[18px] font-semibold">{t.testers.sentTitle}</h3>
            <p className="m-0 text-[15px] leading-relaxed text-sub">{t.testers.sentBody}</p>
          </div>
        ) : (
          <form onSubmit={(e) => void onSubmit(e)} className="flex flex-col gap-3.5">
            <div className="grid grid-cols-[repeat(auto-fit,minmax(200px,1fr))] gap-3.5">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="t-name" className="text-[13px] font-medium">{t.landing.name}</label>
                <input id="t-name" type="text" required autoComplete="name" placeholder="Jane Doe" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={FIELD} />
              </div>
              <div className="flex flex-col gap-1.5">
                <label htmlFor="t-email" className="text-[13px] font-medium">{t.testers.email}</label>
                <input id="t-email" type="email" required autoComplete="email" placeholder="jane@gmail.com" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className={FIELD} />
              </div>
            </div>
            <div className="flex flex-col gap-1.5">
              <label htmlFor="t-why" className="text-[13px] font-medium">
                {t.testers.motivation} <span className="font-normal text-muted">{t.testers.optional}</span>
              </label>
              <textarea
                id="t-why"
                rows={4}
                maxLength={MAX_MOTIVATION_CHARS}
                placeholder={t.testers.motivationPh}
                value={form.motivation}
                onChange={(e) => setForm({ ...form, motivation: e.target.value })}
                className={`${FIELD} h-auto resize-y py-3.5`}
              />
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="submit"
                disabled={sending}
                className="flex h-[46px] items-center gap-2 rounded-full bg-accent px-[22px] text-[15px] font-semibold text-on-accent transition-colors hover:bg-accent-hover disabled:opacity-60"
              >
                {sending ? <Spinner size={15} /> : <Icon name="group_add" size={18} />}
                {t.testers.submit}
              </button>
              {error && <span className="text-[14px] text-danger">{error}</span>}
            </div>
            <p className="m-0 text-[12.5px] text-muted">{t.testers.privacy}</p>
          </form>
        )}
      </div>
    </section>
  )
}
