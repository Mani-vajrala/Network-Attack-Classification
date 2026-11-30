import {
  Activity,
  BarChart3,
  Info,
  LayoutDashboard,
  ServerCog,
  Shield,
  ShieldCheck,
  Upload,
  X,
} from 'lucide-react'

export type PageName =
  | 'dashboard'
  | 'single'
  | 'batch'
  | 'analytics'
  | 'status'
  | 'about'

interface SidebarProps {
  active: PageName
  onNavigate: (page: PageName) => void
  open: boolean
  onClose: () => void
  connected: boolean
  modelName: string
}

const navItems: { id: PageName; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'single', label: 'Single Prediction', icon: Activity },
  { id: 'batch', label: 'Batch Prediction', icon: Upload },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'status', label: 'API Status', icon: ServerCog },
  { id: 'about', label: 'About', icon: Info },
]

export function Sidebar({
  active,
  onNavigate,
  open,
  onClose,
  connected,
  modelName,
}: SidebarProps) {
  return (
    <>
      {open && (
        <button
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-midnight/80 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`sidebar-shell fixed inset-y-0 left-0 z-40 flex w-[clamp(216px,18vw,260px)] flex-col border-r border-line px-3 py-4 transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <img className="sidebar-wave-art" src="/sidebar-wave.svg" alt="" aria-hidden="true" />
        <div className="relative z-10 flex items-center justify-between px-2">
          <div className="flex items-center gap-2.5">
            <div className="grid h-9 w-9 shrink-0 place-items-center text-lime">
              <Shield size={29} strokeWidth={1.8} aria-hidden="true" />
            </div>
            <div>
              <p className="font-heading text-sm font-bold leading-tight text-primary">
                NIDS <span className="text-lime">Console</span>
              </p>
              <p className="mt-0.5 text-[9px] font-medium uppercase tracking-[0.14em] text-secondary">
                Network Defense
              </p>
            </div>
          </div>
          <button
            className="rounded-lg p-2 text-secondary hover:bg-panel hover:text-primary lg:hidden"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="relative z-10 mt-7 space-y-1.5" aria-label="Main navigation">
          {navItems.map((item) => {
            const Icon = item.icon
            const selected = active === item.id
            return (
              <button
                key={item.id}
                aria-current={selected ? 'page' : undefined}
                onClick={() => {
                  onNavigate(item.id)
                  onClose()
                }}
                className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-[13px] transition ${
                  selected
                    ? 'border-lime bg-lime font-semibold text-midnight shadow-[0_0_20px_rgba(163,241,42,0.12)]'
                    : 'border border-transparent text-secondary hover:bg-panel hover:text-primary'
                }`}
              >
                <Icon size={18} />
                {item.label}
              </button>
            )
          })}
        </nav>

        <div className="relative z-10 mt-auto space-y-3">
          <div className="rounded-xl border border-line bg-midnight/85 p-3">
            <div className="flex items-center gap-2">
              <span
                className={`h-2 w-2 rounded-full ${
                  connected
                    ? 'bg-lime shadow-[0_0_10px_rgba(163,241,42,0.55)]'
                    : 'bg-alert'
                }`}
              />
              <span className="text-xs text-secondary">Backend</span>
            </div>
            <p className={`mt-1 text-sm font-semibold ${connected ? 'text-lime' : 'text-alert'}`}>
              {connected ? 'Connected' : 'Unavailable'}
            </p>
          </div>
          <div className="flex items-start gap-2 px-2 text-xs text-secondary">
            <ShieldCheck size={15} className="text-lime" />
            <span className="break-words">{modelName || 'Model loading'}</span>
          </div>
        </div>
      </aside>
    </>
  )
}
