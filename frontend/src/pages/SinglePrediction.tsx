import { useEffect, useMemo, useState } from 'react'
import { ChevronDown, RefreshCw, ScanSearch, ShieldAlert, ShieldCheck } from 'lucide-react'
import { Card } from '../components/common/Card'
import { getMetadata } from '../services/metadataService'
import { predictOne } from '../services/predictionService'
import type { MetadataResponse, PredictionResponse } from '../types/api'
import { useSessionHistory } from '../hooks/useSessionHistory'
import { groupFeature, type FeatureGroup } from '../utils/features'
import { formatConfidence, getErrorMessage, isAttackClass } from '../utils/format'

const GROUPS: FeatureGroup[] = [
  'Flow Information',
  'Forward Packet Information',
  'Backward Packet Information',
  'Packet Length Information',
  'Inter-Arrival Time Information',
  'TCP Flags',
  'Active and Idle Statistics',
]

export function SinglePrediction() {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null)
  const [values, setValues] = useState<Record<string, string>>({})
  const [sampleLabels, setSampleLabels] = useState<string[]>([])
  const [selectedSampleLabel, setSelectedSampleLabel] = useState('BENIGN')
  const [sampleBundle, setSampleBundle] = useState<
    Record<
      string,
      {
        original_label: string
        source_file: string
        source_row_zero_based: number
        features: Record<string, number>
      }
    >
  >({})
  const [loadingSamples, setLoadingSamples] = useState(true)
  const [openGroups, setOpenGroups] = useState<Record<FeatureGroup, boolean>>({
    'Flow Information': true,
    'Forward Packet Information': false,
    'Backward Packet Information': false,
    'Packet Length Information': false,
    'Inter-Arrival Time Information': false,
    'TCP Flags': false,
    'Active and Idle Statistics': false,
  })
  const [loadingMetadata, setLoadingMetadata] = useState(true)
  const [predicting, setPredicting] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<PredictionResponse | null>(null)
  const [showDetails, setShowDetails] = useState(false)
  const { addRecords } = useSessionHistory()

  useEffect(() => {
    getMetadata()
      .then((response) => {
        setMetadata(response)
        setValues(Object.fromEntries(response.request_feature_names.map((name) => [name, ''])))
      })
      .catch((caught) => setError(getErrorMessage(caught)))
      .finally(() => setLoadingMetadata(false))

    fetch('/training_samples.json')
      .then((response) => {
        if (!response.ok) throw new Error('The real training samples are unavailable.')
        return response.json() as Promise<{
          samples: Record<
            string,
            {
              original_label: string
              source_file: string
              source_row_zero_based: number
              features: Record<string, number>
            }
          >
        }>
      })
      .then((payload) => {
        setSampleBundle(payload.samples)
        setSampleLabels(Object.keys(payload.samples))
      })
      .catch((caught) => setError(getErrorMessage(caught)))
      .finally(() => setLoadingSamples(false))
  }, [])

  const groupedFeatures = useMemo(() => {
    const source = metadata?.request_feature_names ?? []
    return Object.fromEntries(
      GROUPS.map((group) => [group, source.filter((name) => groupFeature(name) === group)]),
    ) as Record<FeatureGroup, string[]>
  }, [metadata])

  const reset = () => {
    if (!metadata) return
    setValues(Object.fromEntries(metadata.request_feature_names.map((name) => [name, ''])))
    setResult(null)
    setError('')
  }

  const loadSelectedSample = () => {
    if (!metadata) return
    const sample = sampleBundle[selectedSampleLabel]
    if (!sample) {
      setError('The selected training sample is unavailable.')
      return
    }

    const missing = metadata.request_feature_names.filter(
      (name) => !(name in sample.features),
    )
    const unexpected = Object.keys(sample.features).filter(
      (name) => !metadata.request_feature_names.includes(name),
    )
    if (missing.length || unexpected.length) {
      setError(
        `Sample schema mismatch. Missing: ${missing.join(', ') || 'none'}; Unexpected: ${unexpected.join(', ') || 'none'}`,
      )
      return
    }

    setValues(
      Object.fromEntries(
        metadata.request_feature_names.map((name) => [
          name,
          String(sample.features[name]),
        ]),
      ),
    )
    setOpenGroups(
      Object.fromEntries(GROUPS.map((group) => [group, true])) as Record<
        FeatureGroup,
        boolean
      >,
    )
    setResult(null)
    setError('')
  }

  const submit = async () => {
    if (!metadata) return
    const missing = metadata.request_feature_names.filter((name) => values[name]?.trim() === '')
    const invalid: string[] = []
    const features: Record<string, number> = {}
    for (const name of metadata.request_feature_names) {
      const value = Number(values[name])
      if (values[name]?.trim() === '' || !Number.isFinite(value)) invalid.push(name)
      else features[name] = value
    }
    if (missing.length || invalid.length) {
      setError(
        missing.length
          ? `Missing required features: ${missing.join(', ')}`
          : `Invalid numeric features: ${invalid.join(', ')}`,
      )
      return
    }
    setPredicting(true)
    setError('')
    setResult(null)
    try {
      const prediction = await predictOne({ features })
      setResult(prediction)
      addRecords([{
        id: crypto.randomUUID(),
        timestamp: new Date().toISOString(),
        source: 'single',
        result: prediction,
      }])
    } catch (caught) {
      setError(getErrorMessage(caught))
    } finally {
      setPredicting(false)
    }
  }

  if (loadingMetadata) {
    return <Card className="p-8 text-sm text-slate-400">Loading feature metadata...</Card>
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="page-eyebrow">Flow Classification</p>
          <h1 className="page-title mt-1">Single Prediction</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-2 text-xs text-slate-400">
            Sample
            <select
              value={selectedSampleLabel}
              onChange={(event) => setSelectedSampleLabel(event.target.value)}
              disabled={loadingSamples || sampleLabels.length === 0}
              className="rounded-xl border border-line bg-midnight px-3 py-2 text-xs text-primary outline-none focus:border-lime"
            >
              {sampleLabels.map((label) => (
                <option key={label} value={label}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={loadSelectedSample}
            disabled={loadingSamples || sampleLabels.length === 0}
            className="btn-secondary px-3 py-2 text-xs disabled:cursor-not-allowed disabled:opacity-50"
          >
            Load Sample
          </button>
        </div>
      </div>

      {error && <Card className="border-red-500/30 bg-red-500/5 p-4 text-sm text-red-300">{error}</Card>}

      <div className="grid gap-6 xl:grid-cols-[1.45fr_0.55fr]">
        <Card className="overflow-hidden">
          <div className="border-b border-slate-800 px-5 py-4">
            <h2 className="font-semibold text-primary">Network flow features</h2>
            <p className="mt-1 text-xs text-slate-500">{metadata?.request_feature_count ?? 65} raw features required</p>
          </div>
          <div className="divide-y divide-slate-800/80">
            {GROUPS.map((group) => (
              <section key={group}>
                <button
                  type="button"
                  onClick={() => setOpenGroups((current) => ({ ...current, [group]: !current[group] }))}
                  className="flex w-full items-center justify-between px-5 py-4 text-left hover:bg-midnight/40"
                >
                  <span className="text-sm font-medium text-slate-200">{group}</span>
                  <ChevronDown size={17} className={`text-slate-500 transition ${openGroups[group] ? 'rotate-180' : ''}`} />
                </button>
                {openGroups[group] && (
                  <div className="grid gap-3 px-5 pb-5 sm:grid-cols-2">
                    {groupedFeatures[group].map((name) => (
                      <label key={name} className="block">
                        <span className="mb-1.5 block text-xs text-slate-400">{name}</span>
                        <input
                          type="number"
                          step="any"
                          value={values[name] ?? ''}
                          onChange={(event) => setValues((current) => ({ ...current, [name]: event.target.value }))}
                          className="w-full rounded-lg border border-slate-700 bg-slate-950/50 px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-blue-500"
                        />
                      </label>
                    ))}
                  </div>
                )}
              </section>
            ))}
          </div>
          <div className="flex gap-3 border-t border-slate-800 px-5 py-4">
            <button onClick={reset} className="btn-secondary px-4 py-2.5">
              <RefreshCw size={15} /> Reset
            </button>
            <button onClick={() => void submit()} disabled={predicting} className="btn-primary px-5 py-2.5">
              <ScanSearch size={16} /> {predicting ? 'Analyzing...' : 'Predict'}
            </button>
          </div>
        </Card>

        <div className="space-y-4">
          {result ? (
            <Card className={`border p-5 ${isAttackClass(result.predicted_class) ? 'border-red-500/30' : 'border-emerald-500/30'}`}>
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs uppercase tracking-wider text-slate-500">Prediction</p>
                  <h2 className={`mt-2 text-xl font-semibold ${isAttackClass(result.predicted_class) ? 'text-red-300' : 'text-emerald-300'}`}>
                    {result.predicted_class}
                  </h2>
                </div>
                {isAttackClass(result.predicted_class) ? <ShieldAlert className="text-red-400" /> : <ShieldCheck className="text-emerald-400" />}
              </div>
              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-xl border border-slate-800 p-3">
                  <p className="text-xs text-slate-500">Class ID</p>
                  <p className="mt-1 text-lg font-semibold text-primary">{result.predicted_class_id}</p>
                </div>
                <div className="rounded-xl border border-slate-800 p-3">
                  <p className="text-xs text-slate-500">Confidence</p>
                  <p className="mt-1 text-lg font-semibold text-primary">{formatConfidence(result.confidence)}</p>
                </div>
              </div>
              <p className="mt-4 text-xs text-slate-500">Model: {result.model_name}</p>
              <button onClick={() => setShowDetails((current) => !current)} className="mt-4 text-xs font-medium text-blue-400">
                {showDetails ? 'Hide probability details' : 'View full probability details'}
              </button>
            </Card>
          ) : (
            <Card className="p-6 text-center">
              <ScanSearch className="mx-auto text-slate-600" size={28} />
              <p className="mt-3 text-sm font-medium text-slate-300">Awaiting prediction</p>
              <p className="mt-1 text-xs text-slate-500">Complete all 65 raw flow features.</p>
            </Card>
          )}

          {showDetails && result?.probabilities && (
            <Card className="p-5">
              <h3 className="text-sm font-semibold text-slate-200">Class probabilities</h3>
              <div className="mt-4 space-y-3">
                {Object.entries(result.probabilities)
                  .sort((a, b) => b[1] - a[1])
                  .map(([name, probability]) => (
                    <div key={name}>
                      <div className="mb-1 flex justify-between text-xs">
                        <span className="text-slate-400">{name}</span>
                        <span className="text-slate-300">{(probability * 100).toFixed(2)}%</span>
                      </div>
                      <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full ${isAttackClass(name) ? 'bg-red-400' : 'bg-emerald-400'}`}
                          style={{ width: `${Math.max(0, probability * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
              </div>
              <p className="mt-4 border-t border-slate-800 pt-3 text-xs leading-5 text-slate-500">
                Confidence is model output, not a guarantee of real-world safety.
              </p>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
