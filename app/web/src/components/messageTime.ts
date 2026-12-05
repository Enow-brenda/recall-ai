import type { Lang } from '../i18n/strings'

const localeFor = (lang: Lang) => (lang === 'fr' ? 'fr-FR' : 'en-US')

function sameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()
}

/** "14:32" today, "Yesterday 14:32", "Dec 3, 14:32" this year, else "Dec 3, 2025, 14:32". */
export function shortMessageTime(date: Date, lang: Lang, yesterdayLabel: string, now = new Date()): string {
  const locale = localeFor(lang)
  const time = new Intl.DateTimeFormat(locale, { hour: '2-digit', minute: '2-digit' }).format(date)
  if (sameDay(date, now)) return time
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)
  if (sameDay(date, yesterday)) return `${yesterdayLabel} ${time}`
  const options: Intl.DateTimeFormatOptions = { month: 'short', day: 'numeric' }
  if (date.getFullYear() !== now.getFullYear()) options.year = 'numeric'
  return `${new Intl.DateTimeFormat(locale, options).format(date)}, ${time}`
}

/** Full date and time for tooltips. */
export function fullMessageTime(date: Date, lang: Lang): string {
  return new Intl.DateTimeFormat(localeFor(lang), { dateStyle: 'full', timeStyle: 'short' }).format(date)
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
