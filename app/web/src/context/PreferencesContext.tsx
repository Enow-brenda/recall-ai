import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { STRINGS } from '../i18n/strings'
import type { Lang, Strings } from '../i18n/strings'

export type Theme = 'light' | 'dark'

const THEME_STORAGE_KEY = 'recall-theme'
const LANG_STORAGE_KEY = 'recall-lang'

function readStorage(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function writeStorage(key: string, value: string) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* not remembered, but the page still switches */
  }
}

function getInitialTheme(): Theme {
  const saved = readStorage(THEME_STORAGE_KEY)
  if (saved === 'light' || saved === 'dark') return saved
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

function getInitialLang(): Lang {
  const saved = readStorage(LANG_STORAGE_KEY)
  if (saved === 'en' || saved === 'fr') return saved
  return navigator.language?.toLowerCase().startsWith('fr') ? 'fr' : 'en'
}

interface PreferencesValue {
  theme: Theme
  setTheme: (theme: Theme) => void
  toggleTheme: () => void
  lang: Lang
  setLang: (lang: Lang) => void
  t: Strings
  /** Formats a count in the current language (1,240 vs 1 240). */
  num: (n: number) => string
}

const PreferencesContext = createContext<PreferencesValue | null>(null)

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(getInitialTheme)
  const [lang, setLang] = useState<Lang>(getInitialLang)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    writeStorage(THEME_STORAGE_KEY, theme)
  }, [theme])

  useEffect(() => {
    document.documentElement.lang = lang
    writeStorage(LANG_STORAGE_KEY, lang)
  }, [lang])

  const toggleTheme = useCallback(() => setTheme((t) => (t === 'dark' ? 'light' : 'dark')), [])

  const value = useMemo<PreferencesValue>(() => {
    const formatter = new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-US')
    return {
      theme,
      setTheme,
      toggleTheme,
      lang,
      setLang,
      t: STRINGS[lang],
      // French groups digits with U+202F, which the display font lacks.
      num: (n: number) => formatter.format(n).replace(/ /g, ' '),
    }
  }, [theme, toggleTheme, lang])

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>
}

export function usePreferences(): PreferencesValue {
  const ctx = useContext(PreferencesContext)
  if (!ctx) throw new Error('usePreferences must be used within PreferencesProvider')
  return ctx
}
