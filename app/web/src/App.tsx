import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ChatProvider } from './context/ChatContext'
import { PreferencesProvider, usePreferences } from './context/PreferencesContext'
import { UIProvider } from './context/UIContext'
import { AppShell } from './layout/AppShell'
import { FullScreenLoader } from './components/FullScreenLoader'
import { Landing } from './pages/Landing'
import { Chat } from './pages/Chat'
import { Settings } from './pages/Settings'
import { Subscriptions } from './pages/Subscriptions'
import { AuthCallback } from './pages/AuthCallback'
import { Legal } from './pages/Legal'
import { Admin } from './pages/Admin'

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/auth/callback" element={<AuthCallback />} />
      <Route path="/privacy" element={<Legal kind="privacy" />} />
      <Route path="/terms" element={<Legal kind="terms" />} />
      <Route path="/*" element={<ProtectedApp />} />
    </Routes>
  )
}

function ProtectedApp() {
  const { user, loading } = useAuth()
  const { t } = usePreferences()
  if (loading) return <FullScreenLoader label={t.signin.waking} />
  if (!user) return <Navigate to="/" replace />

  return (
    <UIProvider>
      <ChatProvider>
        <AppShell>
          <Routes>
            <Route path="/chat" element={<Chat />} />
            <Route path="/chat/:conversationId" element={<Chat />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/subscriptions" element={<Subscriptions />} />
            <Route path="/admin" element={<Admin />} />
            <Route path="*" element={<Navigate to="/chat" replace />} />
          </Routes>
        </AppShell>
      </ChatProvider>
    </UIProvider>
  )
}

export default function App() {
  return (
    <PreferencesProvider>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </PreferencesProvider>
  )
}
