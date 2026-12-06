import { useState } from 'react'
import { usePreferences } from '../context/PreferencesContext'
import { useInstallApp } from '../pwa/installApp'
import { Icon } from './Icon'
import { Modal } from './Modal'

interface InstallAppButtonProps {
  variant: 'nav' | 'hero' | 'sidebar'
}

const VARIANT_CLASSES = {
  nav: 'flex h-[38px] items-center gap-1.5 rounded-full border border-line-strong px-4 text-[14px] font-medium text-ink transition-colors hover:bg-surface',
  hero: 'flex h-12 items-center gap-2.5 rounded-full border border-line-strong px-6 text-[15.5px] font-medium text-ink transition-colors hover:bg-surface',
  sidebar:
    'flex items-center gap-2.5 rounded-[10px] px-2.5 py-[9px] text-[13.5px] text-ink transition-colors hover:bg-raised',
}

/** "Install app": the browser's install prompt where there is one, otherwise the steps to add Recall to the home screen. */
export function InstallAppButton({ variant }: InstallAppButtonProps) {
  const { t } = usePreferences()
  const { installed, method, install } = useInstallApp()
  const [stepsOpen, setStepsOpen] = useState(false)

  if (installed) return null

  const onClick = async () => {
    if (method === 'prompt') {
      await install()
      return
    }
    setStepsOpen(true)
  }

  const steps = method === 'ios' ? t.install.iosSteps : t.install.otherSteps
  return (
    <>
      <button type="button" onClick={() => void onClick()} className={VARIANT_CLASSES[variant]}>
        <Icon name="install_mobile" size={variant === 'hero' ? 19 : 17} className={variant === 'sidebar' ? 'text-muted' : undefined} />
        {t.install.button}
      </button>
      <Modal open={stepsOpen} onClose={() => setStepsOpen(false)} title={t.install.title} description={t.install.lede} maxWidth="max-w-[440px]">
        <ol className="m-0 flex list-decimal flex-col gap-3 pl-5 text-[15px] leading-relaxed text-sub">
          {steps.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </Modal>
    </>
  )
}
