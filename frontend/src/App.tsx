import { useEffect, useState } from 'react'
import { Menu, Trash2 } from 'lucide-react'
import { Sidebar, type PageName } from './components/layout/Sidebar'
import { useSessionHistory } from './hooks/useSessionHistory'
import { getHealth, getMetadata } from './services/metadataService'
import { Dashboard } from './pages/Dashboard'
import { SinglePrediction } from './pages/SinglePrediction'
import { BatchPrediction } from './pages/BatchPrediction'
import { Analytics } from './pages/Analytics'
import { ApiStatus } from './pages/ApiStatus'
import { About } from './pages/About'

function App() {
  const [activePage, setActivePage] = useState<PageName>('dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [connected, setConnected] = useState(false)
  const [modelName, setModelName] = useState('')
  const { history, clearHistory } = useSessionHistory()

  useEffect(() => {
    let mounted = true
    Promise.all([getHealth(), getMetadata()])
      .then(([health, metadata]) => {
        if (!mounted) return
        setConnected(health.status === 'ok')
        setModelName(metadata.model_name)
      })
      .catch(() => {
        if (mounted) setConnected(false)
      })
    return () => {
      mounted = false
    }
  }, [])

  const pageTitle: Record<PageName, string> = {
    dashboard: 'Dashboard',
    single: 'Single Prediction',
    batch: 'Batch Prediction',
    analytics: 'Analytics',
    status: 'API Status',
    about: 'About',
  }

  const renderPage = () => {
    switch (activePage) {
      case 'single':
        return <SinglePrediction />
      case 'batch':
        return <BatchPrediction />
      case 'analytics':
        return <Analytics />
      case 'status':
        return <ApiStatus />
      case 'about':
        return <About />
      default:
        return <Dashboard onNavigate={setActivePage} />
    }
  }

  return (
    <div className="min-h-screen bg-midnight text-primary lg:flex">
      <Sidebar
        active={activePage}
        onNavigate={setActivePage}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        connected={connected}
        modelName={modelName}
      />
      <main className="min-w-0 flex-1">
        <header className="sticky top-0 z-20 flex h-11 items-center justify-between border-b border-line bg-midnight/95 px-4 backdrop-blur lg:px-7">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg border border-line p-1.5 text-secondary hover:border-lime hover:text-lime lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={16} />
            </button>
            {activePage !== 'dashboard' && (
              <p className="font-heading text-xs font-semibold text-primary">{pageTitle[activePage]}</p>
            )}
          </div>
          {history.length > 0 && (
            <button
              onClick={clearHistory}
              className="flex items-center gap-1.5 rounded-lg border border-line px-2.5 py-1.5 text-[11px] text-secondary hover:border-lime/50 hover:text-lime"
            >
              <Trash2 size={13} /> Clear History
            </button>
          )}
        </header>
        <div className="mx-auto max-w-[1500px] p-4 md:p-5 lg:px-7 lg:py-4">
          {renderPage()}
        </div>
      </main>
    </div>
  )
}

export default App
