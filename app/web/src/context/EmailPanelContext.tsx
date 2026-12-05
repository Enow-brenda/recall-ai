import { createContext, useContext } from 'react'
import type { SourceDto } from '../api/dto/chatDto'

export interface EmailPanelValue {
  /** The source whose email is open in the side panel, if any. */
  openSource: SourceDto | null
  open: (source: SourceDto) => void
  close: () => void
}

export const EmailPanelContext = createContext<EmailPanelValue | null>(null)

/** Null outside the chat page: there, sources keep only their external links. */
export function useEmailPanel(): EmailPanelValue | null {
  return useContext(EmailPanelContext)
}
