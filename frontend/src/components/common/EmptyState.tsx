import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

interface EmptyStateProps {
  icon: LucideIcon
  title: string
  description: string
  action?: ReactNode
  className?: string
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  className = '',
}: EmptyStateProps) {
  return (
    <div className={`grid min-h-64 place-items-center px-6 py-10 text-center ${className}`}>
      <div>
        <div className="mx-auto grid h-12 w-12 place-items-center rounded-xl bg-slate-800/70 text-slate-400">
          <Icon size={22} />
        </div>
        <h3 className="mt-4 text-base font-semibold text-slate-200">{title}</h3>
        <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
          {description}
        </p>
        {action && <div className="mt-5">{action}</div>}
      </div>
    </div>
  )
}
