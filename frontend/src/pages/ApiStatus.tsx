import { useEffect, useState } from 'react'
import { CheckCircle2, RefreshCw, Server, XCircle } from 'lucide-react'
import { Card } from '../components/common/Card'
import { getHealth, getMetadata } from '../services/metadataService'
import type { HealthResponse, MetadataResponse } from '../types/api'
import { API_BASE_URL } from '../services/api'
import { getErrorMessage } from '../utils/format'

export function ApiStatus() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refresh = async () => {
    setLoading(true)
    setError('')
    try {
      const [healthResponse, metadataResponse] = await Promise.all([
        getHealth(),
        getMetadata(),
      ])
      setHealth(healthResponse)
      setMetadata(metadataResponse)
    } catch (caught) {
      setHealth(null)
      setMetadata(null)
      setError(getErrorMessage(caught))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let mounted = true
    Promise.all([getHealth(), getMetadata()])
      .then(([healthResponse, metadataResponse]) => {
        if (!mounted) return
        setHealth(healthResponse)
        setMetadata(metadataResponse)
      })
      .catch((caught) => {
        if (!mounted) return
        setHealth(null)
        setMetadata(null)
        setError(getErrorMessage(caught))
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [])

  const connected = Boolean(health && health.status === 'ok' && metadata)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="page-eyebrow">Infrastructure</p>
          <h1 className="page-title mt-1">API Status</h1>
        </div>
        <button onClick={() => void refresh()} disabled={loading} className="btn-secondary px-4 py-2 text-sm disabled:opacity-50">
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Refresh Status
        </button>
      </div>

      {error && (
        <Card className="border-red-500/30 bg-red-500/5 p-4 text-sm text-red-300">
          {error}
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <Card className="p-5">
          <div className="flex items-center gap-3">
            {connected ? <CheckCircle2 className="text-emerald-400" /> : <XCircle className="text-red-400" />}
            <div>
              <p className="text-xs text-slate-500">Connection</p>
              <p className="mt-1 text-sm font-semibold text-slate-100">{connected ? 'Connected' : loading ? 'Checking' : 'Unavailable'}</p>
            </div>
          </div>
        </Card>
        <Card className="p-5">
          <p className="text-xs text-slate-500">Backend URL</p>
          <p className="mt-2 break-all text-sm text-slate-200">{API_BASE_URL}</p>
        </Card>
        <Card className="p-5">
          <p className="text-xs text-slate-500">Model</p>
          <p className="mt-2 text-sm text-slate-200">{health?.model_name ?? metadata?.model_name ?? 'Unavailable'}</p>
        </Card>
      </div>

      {health && (
        <Card className="p-5">
          <div className="mb-4 flex items-center gap-2">
            <Server size={18} className="text-electric" />
            <h2 className="font-semibold text-primary">Health response</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['API status', health.status],
              ['Model loading', health.model_loading_status],
              ['Model name', health.model_name],
              ['Version', health.model_version ?? 'Not provided'],
            ].map(([label, value]) => (
              <div key={label} className="rounded-xl border border-slate-800 p-3">
                <p className="text-xs text-slate-500">{label}</p>
                <p className="mt-1 text-sm text-slate-200">{value}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      {metadata && (
        <Card className="p-5">
          <h2 className="font-semibold text-primary">Metadata</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-800 p-3"><p className="text-xs text-slate-500">Raw features</p><p className="mt-1 text-xl font-semibold text-primary">{metadata.request_feature_count}</p></div>
            <div className="rounded-xl border border-slate-800 p-3"><p className="text-xs text-slate-500">Transformed features</p><p className="mt-1 text-xl font-semibold text-primary">{metadata.expected_feature_count}</p></div>
            <div className="rounded-xl border border-slate-800 p-3"><p className="text-xs text-slate-500">Supported classes</p><p className="mt-1 text-xl font-semibold text-primary">{metadata.supported_attack_classes.length}</p></div>
            <div className="rounded-xl border border-slate-800 p-3"><p className="text-xs text-slate-500">Probabilities</p><p className="mt-1 text-sm font-semibold text-emerald-400">{metadata.prediction_probabilities_supported ? 'Supported' : 'Unavailable'}</p></div>
          </div>
          <div className="mt-5">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Supported classes</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {metadata.supported_attack_classes.map((name) => (
                <span key={name} className="rounded-lg border border-slate-700 bg-slate-800/40 px-2.5 py-1.5 text-xs text-slate-300">{name}</span>
              ))}
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}
