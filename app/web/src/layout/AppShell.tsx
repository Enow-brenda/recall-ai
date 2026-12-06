import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useChat } from '../context/ChatContext'
import { usePreferences } from '../context/PreferencesContext'
import { useUI } from '../context/UIContext'
import type { ConversationDto } from '../api/dto/chatDto'
import { Sidebar } from '../components/Sidebar'
import { LanguageSwitch, ThemeToggle } from '../components/Controls'
import { ConnectedAccountsModal } from '../components/modals/ConnectedAccountsModal'
import { AddAccountModal } from '../components/modals/AddAccountModal'
import { HelpModal } from '../components/modals/HelpModal'
import { DeleteConversationModal } from '../components/modals/DeleteConversationModal'
import { Icon } from '../components/Icon'

const iconButton =
  'flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-full border border-line text-ink transition-colors hover:bg-surface'

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth()
  const chat = useChat()
  const ui = useUI()
  const { t } = usePreferences()
  const navigate = useNavigate()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const [deletingConversation, setDeletingConversation] = useState<ConversationDto | null>(null)
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  const openDeleteConfirm = (conv: ConversationDto) => {
    setDeletingConversation(conv)
    setDeleteBusy(false)
    setDeleteError(null)
  }

  const confirmDeleteConversation = async () => {
    if (!deletingConversation) return
    setDeleteBusy(true)
    setDeleteError(null)
    try {
      await chat.deleteConversation(deletingConversation.id)
      if (deletingConversation.id === chat.activeConversationId) navigate('/chat')
      setDeletingConversation(null)
    } catch {
      setDeleteError(t.deleteChat.failed)
    } finally {
      setDeleteBusy(false)
    }
  }

  useEffect(() => {
    setMenuOpen(false)
  }, [location.pathname])

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  const isSettings = location.pathname.startsWith('/settings')
  const isSubscriptions = location.pathname.startsWith('/subscriptions')
  const isAdmin = location.pathname.startsWith('/admin')
  const activeConversation = chat.conversations.find((c) => c.id === chat.activeConversationId)
  const title = isSettings
    ? t.shell.settings
    : isSubscriptions
      ? t.shell.subscriptions
      : isAdmin
        ? t.admin.title
        : (activeConversation?.title ?? t.shell.newChat)

  const handleSelectConversation = (id: string) => {
    void chat.selectConversation(id)
    navigate(`/chat/${id}`)
  }

  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-page text-ink">
      <Sidebar
        user={user}
        conversations={chat.conversations}
        activeConversationId={chat.activeConversationId ?? null}
        accounts={chat.accounts}
        togglingAccountId={chat.togglingAccountId}
        creatingConversation={chat.creatingConversation}
        selectingConversationId={chat.selectingConversationId}
        settingsActive={isSettings}
        subscriptionsActive={isSubscriptions}
        onNewChat={() => {
          void chat.newChat()
          navigate('/chat')
        }}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={(conv) => openDeleteConfirm(conv)}
        onToggleAccount={(id, checked) => void chat.toggleAccount(id, checked)}
        onOpenAccounts={() => ui.openModal('accounts')}
        onOpenSettings={() => navigate('/settings')}
        onOpenSubscriptions={() => navigate('/subscriptions')}
        onOpenHelp={() => ui.openModal('help')}
        onHome={() => navigate('/')}
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
      />

      <header className="z-20 flex shrink-0 flex-wrap items-center gap-3 border-b border-line bg-page px-4 py-3 md:ml-[288px] md:px-7">
        <button type="button" onClick={() => setMenuOpen(true)} className={`${iconButton} md:hidden`} aria-label={t.shell.openMenu}>
          <Icon name="menu" size={20} />
        </button>
        <h1 className="m-0 min-w-0 flex-1 truncate text-[15px] font-semibold">{title}</h1>
        {!isSettings && (
          <button
            type="button"
            onClick={() => ui.openModal('add-account')}
            className="hidden h-[38px] items-center gap-1.5 rounded-full border border-dashed border-line-strong px-3.5 text-[13px] text-muted transition-colors hover:text-ink sm:flex"
          >
            <Icon name="add" size={15} />
            {t.shell.addSource}
          </button>
        )}
        <LanguageSwitch />
        <ThemeToggle />
        {!isSettings && !isSubscriptions && !isAdmin && activeConversation && (
          <button
            type="button"
            onClick={() => openDeleteConfirm(activeConversation)}
            className={`${iconButton} max-sm:hidden`}
            aria-label={t.shell.deleteChat}
            title={t.shell.deleteChat}
          >
            <Icon name="delete" size={18} />
          </button>
        )}
        <button
          type="button"
          onClick={() => void handleLogout()}
          className={`${iconButton} hover:text-danger`}
          aria-label={t.common.logOut}
          title={t.common.logOut}
        >
          <Icon name="logout" size={18} />
        </button>
      </header>

      <main className="flex min-h-0 flex-1 flex-col overflow-y-auto md:ml-[288px]">{children}</main>

      {ui.modal === 'accounts' && (
        <ConnectedAccountsModal
          open
          onClose={ui.closeModal}
          onAdd={() => ui.openModal('add-account')}
          onManaged={() => void chat.refreshAccounts()}
        />
      )}
      {ui.modal === 'add-account' && (
        <AddAccountModal open onClose={ui.closeModal} onAdded={() => void chat.refreshAccounts()} />
      )}
      {ui.modal === 'help' && <HelpModal open onClose={ui.closeModal} />}
      <DeleteConversationModal
        open={deletingConversation !== null}
        conversationTitle={deletingConversation?.title}
        busy={deleteBusy}
        error={deleteError}
        onConfirm={() => void confirmDeleteConversation()}
        onClose={() => setDeletingConversation(null)}
      />
    </div>
  )
}
