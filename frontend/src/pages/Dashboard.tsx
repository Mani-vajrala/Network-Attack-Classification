import {
  Activity,
  ArrowRight,
  BarChart3,
  ChevronRight,
  ShieldAlert,
  ShieldCheck,
  Upload,
} from 'lucide-react'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { Card } from '../components/common/Card'
import { EmptyState } from '../components/common/EmptyState'
import { useSessionHistory } from '../hooks/useSessionHistory'
import { formatConfidence, formatTime, isAttackClass } from '../utils/format'
import type { PageName } from '../components/layout/Sidebar'

interface DashboardProps {
  onNavigate: (page: PageName) => void
}

interface DistributionEntry {
  name: string
  value: number
  color: string
}

const CHART_COLORS = [
  '#A3F12A',
  '#2997FF',
  '#F04452',
  '#A66BFF',
  '#F59E0B',
  '#2DD4BF',
  '#F472B6',
  '#60A5FA',
  '#F97316',
]

const SUMMARY_TONES = {
  blue: 'bg-electric/10 text-electric',
  lime: 'bg-lime/10 text-lime',
  red: 'bg-alert/10 text-alert',
  purple: 'bg-analytics/10 text-analytics',
}

function getAttackDistribution(
  counts: Record<string, number>,
): DistributionEntry[] {
  const attackClasses = Object.entries(counts)
    .filter(([name]) => isAttackClass(name))
    .sort((left, right) => right[1] - left[1])
  const topClasses = attackClasses.slice(0, 4).map(([name, value], index) => ({
    name,
    value,
    color: CHART_COLORS[index + 2] ?? CHART_COLORS[2],
  }))
  const otherCount = attackClasses
    .slice(4)
    .reduce((sum, [, value]) => sum + value, 0)

  if (otherCount > 0) {
    topClasses.push({
      name: 'Others',
      value: otherCount,
      color: '#64748B',
    })
  }

  return topClasses
}

function getFlowId(id: string): string {
  return id.replace(/-/g, '').slice(0, 8).toUpperCase()
}

export function Dashboard({ onNavigate }: DashboardProps) {
  const { history } = useSessionHistory()
  const benign = history.filter(
    (record) => record.result.predicted_class === 'BENIGN',
  ).length
  const attacks = history.length - benign
  const attackPercentage = history.length
    ? (attacks / history.length) * 100
    : 0

  const counts = history.reduce<Record<string, number>>((acc, record) => {
    const name = record.result.predicted_class
    acc[name] = (acc[name] ?? 0) + 1
    return acc
  }, {})
  const attackDistribution = getAttackDistribution(counts)

  const summaryCards: Array<{
    label: string
    value: string | number
    icon: typeof Activity
    tone: keyof typeof SUMMARY_TONES
  }> = [
    { label: 'Total Flows Analyzed', value: history.length, icon: Activity, tone: 'blue' },
    { label: 'Benign Flows', value: benign, icon: ShieldCheck, tone: 'lime' },
    { label: 'Detected Attacks', value: attacks, icon: ShieldAlert, tone: 'red' },
    { label: 'Attack Percentage', value: `${attackPercentage.toFixed(1)}%`, icon: BarChart3, tone: 'purple' },
  ]

  return (
    <div className="space-y-4">
      <section className="dashboard-hero" aria-labelledby="dashboard-title">
        <img
          className="dashboard-hero-art"
          src="/cyber-hero.svg"
          alt=""
          aria-hidden="true"
        />
        <div className="relative z-10">
          <p className="page-eyebrow">SOC Overview</p>
          <h1 id="dashboard-title" className="page-title mt-0.5">
            Session Dashboard
          </h1>
          <p className="mt-1 text-xs text-secondary sm:text-sm">
            Real-time network traffic analysis and attack detection.
          </p>
        </div>
      </section>

      <section
        aria-label="Session prediction metrics"
        className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
      >
        {summaryCards.map((card) => (
          <Card key={card.label} className="metric-card p-3.5">
            <div className="flex items-center gap-3">
              <div className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${SUMMARY_TONES[card.tone]}`}>
                <card.icon size={20} aria-hidden="true" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-medium text-secondary">{card.label}</p>
                <p className="mt-0.5 font-heading text-2xl font-bold leading-tight text-primary">
                  {card.value}
                </p>
              </div>
            </div>
          </Card>
        ))}
      </section>

      <section
        aria-label="Session prediction analytics"
        className="grid gap-4 lg:grid-cols-[0.92fr_1.08fr]"
      >
        <Card className="dashboard-panel">
          <div className="dashboard-panel-heading">
            <div className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-lime/10 text-lime">
              <BarChart3 size={18} aria-hidden="true" />
            </div>
            <div>
              <h2 className="font-heading text-base font-semibold text-primary">
                Attack Distribution
              </h2>
              <p className="mt-0.5 text-[11px] text-secondary">
                Predicted classes in this session
              </p>
            </div>
          </div>

          {attacks === 0 ? (
            <div className="px-4">
              <EmptyState
                icon={Activity}
                title={history.length ? 'No attacks predicted' : 'No predictions yet'}
                className="compact-dashboard-empty"
                description={
                  history.length
                    ? 'Attack distribution will appear when an attack is predicted.'
                    : 'Run a single or batch prediction to populate session analytics.'
                }
              />
            </div>
          ) : (
            <div className="grid min-h-[11.5rem] grid-cols-[minmax(112px,0.95fr)_minmax(120px,1.05fr)] items-center gap-1 px-2 py-2 sm:px-3">
              <div
                className="relative h-44 min-w-0"
                role="img"
                aria-label={`Attack distribution for ${attacks} predicted attacks`}
              >
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={attackDistribution}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={51}
                      outerRadius={72}
                      paddingAngle={3}
                      stroke="none"
                    >
                      {attackDistribution.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        background: 'var(--nids-sidebar)',
                        border: '1px solid var(--nids-border)',
                        borderRadius: 10,
                        color: 'var(--nids-copy)',
                        fontSize: 12,
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                  <span className="font-heading text-2xl font-bold text-primary">
                    {attacks}
                  </span>
                  <span className="text-[10px] text-secondary">attacks</span>
                </div>
              </div>
              <ul className="space-y-2 pr-2" aria-label="Attack class percentages">
                {attackDistribution.map((entry) => (
                  <li key={entry.name} className="attack-legend-row text-[11px]">
                    <span className="flex min-w-0 items-center gap-2">
                      <span
                        className="h-2 w-2 shrink-0 rounded-full"
                        style={{ backgroundColor: entry.color }}
                        aria-hidden="true"
                      />
                      <span className="truncate text-secondary" title={entry.name}>
                        {entry.name}
                      </span>
                    </span>
                    <span className="font-medium tabular-nums text-primary">
                      {((entry.value / attacks) * 100).toFixed(1)}%
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>

        <Card className="dashboard-panel">
          <div className="dashboard-panel-heading">
            <div className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-lime/10 text-lime">
              <Activity size={18} aria-hidden="true" />
            </div>
            <div>
              <h2 className="font-heading text-base font-semibold text-primary">
                Recent Activity
              </h2>
              <p className="mt-0.5 text-[11px] text-secondary">
                Latest session predictions
              </p>
            </div>
          </div>
          {history.length === 0 ? (
            <div className="px-4">
              <EmptyState
                icon={Activity}
                title="No recent activity"
                className="compact-dashboard-empty"
                description="Predictions submitted in this browser session will appear here."
              />
            </div>
          ) : (
            <div className="overflow-x-auto px-2 py-1.5 sm:px-3">
              <table className="activity-table">
                <thead>
                  <tr>
                    <th scope="col">Time</th>
                    <th scope="col">Flow ID</th>
                    <th scope="col">Prediction</th>
                    <th scope="col" className="text-right">Confidence</th>
                  </tr>
                </thead>
                <tbody>
                  {history.slice(0, 5).map((record) => {
                    const predictedClass = record.result.predicted_class
                    const attack = isAttackClass(predictedClass)
                    return (
                      <tr key={record.id}>
                        <td className="tabular-nums text-secondary">
                          {formatTime(record.timestamp)}
                        </td>
                        <td className="font-mono text-[10px] text-secondary">
                          {getFlowId(record.id)}
                        </td>
                        <td>
                          <span
                            className={`inline-flex max-w-36 items-center truncate rounded-full px-2 py-1 text-[10px] font-semibold ${
                              attack
                                ? 'bg-alert/10 text-alert'
                                : 'bg-lime/10 text-lime'
                            }`}
                            title={predictedClass}
                          >
                            {predictedClass}
                          </span>
                        </td>
                        <td className="text-right font-medium tabular-nums text-primary">
                          {formatConfidence(record.result.confidence)}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </section>

      <Card className="px-4 py-3.5 sm:px-5">
        <div className="mb-3 flex items-center justify-between">
          <p className="font-heading text-sm font-semibold text-primary">Quick Actions</p>
          <span className="text-[10px] uppercase tracking-[0.12em] text-secondary">
            Session tools
          </span>
        </div>
        <div className="grid gap-2.5 md:grid-cols-3">
          <button
            onClick={() => onNavigate('single')}
            className="quick-action quick-action-primary w-full text-left"
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <Activity size={17} className="shrink-0 text-lime" aria-hidden="true" />
              <span className="truncate">Make Single Prediction</span>
            </span>
            <ArrowRight size={16} className="shrink-0 text-lime" aria-hidden="true" />
          </button>
          <button
            onClick={() => onNavigate('batch')}
            className="quick-action w-full text-left"
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <Upload size={17} className="shrink-0 text-secondary" aria-hidden="true" />
              <span className="truncate">Upload CSV</span>
            </span>
            <ChevronRight size={16} className="shrink-0 text-secondary" aria-hidden="true" />
          </button>
          <button
            onClick={() => onNavigate('analytics')}
            className="quick-action w-full text-left"
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <BarChart3 size={17} className="shrink-0 text-secondary" aria-hidden="true" />
              <span className="truncate">View Analytics</span>
            </span>
            <ChevronRight size={16} className="shrink-0 text-secondary" aria-hidden="true" />
          </button>
        </div>
      </Card>
    </div>
  )
}
