import { BarChart3, ShieldAlert, ShieldCheck, Waves } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from '../components/common/Card'
import { EmptyState } from '../components/common/EmptyState'
import { useSessionHistory } from '../hooks/useSessionHistory'

const CLASS_COLORS = [
  'var(--nids-lime)', 'var(--nids-electric)', 'var(--nids-alert)', '#fb923c', 'var(--nids-analytics)',
  '#facc15', '#f472b6', '#14b8a6', '#8b5cf6', '#38bdf8',
  '#fb7185', '#f59e0b', '#818cf8', '#d946ef', '#64748b',
]

export function Analytics() {
  const { history } = useSessionHistory()
  const benign = history.filter((record) => record.result.predicted_class === 'BENIGN').length
  const attacks = history.length - benign
  const distribution = Object.entries(
    history.reduce<Record<string, number>>((acc, record) => {
      acc[record.result.predicted_class] = (acc[record.result.predicted_class] ?? 0) + 1
      return acc
    }, {}),
  ).map(([name, count]) => ({ name, count }))

  const confidenceBands = [
    { name: '0–50%', count: 0 },
    { name: '50–75%', count: 0 },
    { name: '75–90%', count: 0 },
    { name: '90–100%', count: 0 },
  ]
  history.forEach((record) => {
    const value = (record.result.confidence ?? 0) * 100
    const index = value < 50 ? 0 : value < 75 ? 1 : value < 90 ? 2 : 3
    confidenceBands[index].count += 1
  })

  const summary = [
    { label: 'Analyzed', value: history.length, icon: Waves },
    { label: 'Benign', value: benign, icon: ShieldCheck },
    { label: 'Attacks', value: attacks, icon: ShieldAlert },
  ]

  if (history.length === 0) {
    return (
      <Card>
        <EmptyState
          icon={BarChart3}
          title="No session analytics"
          description="Analytics are generated only from predictions made during this browser session."
        />
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="page-eyebrow accent-analytics">Session Intelligence</p>
        <h1 className="page-title mt-1">Analytics</h1>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        {summary.map((item) => (
          <Card key={item.label} className="flex items-center gap-4 p-5">
            <div className="grid h-11 w-11 place-items-center rounded-xl border border-analytics/20 bg-analytics/10 text-analytics">
              <item.icon size={20} />
            </div>
            <div>
              <p className="text-xs text-slate-500">{item.label}</p>
              <p className="mt-1 text-2xl font-semibold text-white">{item.value}</p>
            </div>
          </Card>
        ))}
      </div>
      <div className="grid gap-6 xl:grid-cols-2">
        <Card className="p-5">
          <h2 className="mb-4 font-semibold text-slate-100">Benign vs Attack</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={[{ name: 'Benign', value: benign }, { name: 'Attack', value: attacks }]} dataKey="value" nameKey="name" innerRadius={58} outerRadius={105}>
                  <Cell fill="var(--nids-lime)" />
                  <Cell fill="var(--nids-alert)" />
                  <Legend />
                </Pie>
                <Tooltip contentStyle={{ background: 'var(--nids-sidebar)', border: '1px solid var(--nids-border)', borderRadius: 12, color: 'var(--nids-copy)' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="p-5">
          <h2 className="mb-4 font-semibold text-slate-100">Confidence Distribution</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={confidenceBands}>
                <CartesianGrid stroke="var(--nids-border)" strokeDasharray="3 3" />
                <XAxis dataKey="name" stroke="var(--nids-muted)" />
                <YAxis stroke="var(--nids-muted)" allowDecimals={false} />
                <Tooltip contentStyle={{ background: 'var(--nids-sidebar)', border: '1px solid var(--nids-border)', borderRadius: 12, color: 'var(--nids-copy)' }} />
                <Bar dataKey="count" fill="var(--nids-electric)" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="p-5 xl:col-span-2">
          <h2 className="mb-4 font-semibold text-slate-100">Predicted Class Distribution</h2>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={distribution} layout="vertical" margin={{ left: 35 }}>
                <CartesianGrid stroke="var(--nids-border)" strokeDasharray="3 3" />
                <XAxis type="number" stroke="var(--nids-muted)" allowDecimals={false} />
                <YAxis type="category" dataKey="name" width={155} stroke="var(--nids-muted)" tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ background: 'var(--nids-sidebar)', border: '1px solid var(--nids-border)', borderRadius: 12, color: 'var(--nids-copy)' }} />
                <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                  {distribution.map((item, index) => (
                    <Cell key={item.name} fill={CLASS_COLORS[index % CLASS_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  )
}
