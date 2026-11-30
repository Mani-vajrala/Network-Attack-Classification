import { useEffect, useMemo, useRef, useState, type DragEvent } from 'react'
import Papa from 'papaparse'
import {
  Download,
  Filter,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Upload,
} from 'lucide-react'
import { Card } from '../components/common/Card'
import { MAX_BATCH_SIZE } from '../services/api'
import { getMetadata } from '../services/metadataService'
import { predictBatch } from '../services/predictionService'
import type { MetadataResponse, PredictionResponse } from '../types/api'
import { useSessionHistory } from '../hooks/useSessionHistory'
import { formatConfidence, getErrorMessage } from '../utils/format'

interface BatchRow {
  original: Record<string, string>
  features: Record<string, number>
}

interface BatchResult {
  original: Record<string, string>
  rowIndex: number
  prediction: PredictionResponse
}

export function BatchPrediction() {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null)
  const [loadingMetadata, setLoadingMetadata] = useState(true)
  const [rows, setRows] = useState<BatchRow[]>([])
  const [headers, setHeaders] = useState<string[]>([])
  const [fileName, setFileName] = useState('')
  const [error, setError] = useState('')
  const [missingColumns, setMissingColumns] = useState<string[]>([])
  const [unexpectedColumns, setUnexpectedColumns] = useState<string[]>([])
  const [results, setResults] = useState<BatchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [filter, setFilter] = useState('All')
  const [sortByConfidence, setSortByConfidence] = useState(false)
  const [sortAscending, setSortAscending] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const { addRecords } = useSessionHistory()

  useEffect(() => {
    getMetadata()
      .then(setMetadata)
      .catch((caught) => setError(getErrorMessage(caught)))
      .finally(() => setLoadingMetadata(false))
  }, [])

  const parseFile = (file: File) => {
    setError('')
    setResults([])
    setRows([])
    setHeaders([])
    setMissingColumns([])
    setUnexpectedColumns([])
    setFileName(file.name)

    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Please select a CSV file.')
      return
    }
    if (!metadata) {
      setError(
        loadingMetadata
          ? 'Feature metadata is still loading. Try again shortly.'
          : 'Metadata is unavailable. Refresh API status and try again.',
      )
      return
    }

    Papa.parse<Record<string, string>>(file, {
      header: true,
      skipEmptyLines: true,
      transformHeader: (header) => header.trim(),
      complete: (output) => {
        if (output.errors.length) {
          setError(output.errors.map((item) => item.message).join(' '))
          return
        }
        const detectedHeaders = output.meta.fields ?? []
        const required = metadata.request_feature_names
        const missing = required.filter((name) => !detectedHeaders.includes(name))
        const unexpected = detectedHeaders.filter((name) => !required.includes(name))
        setHeaders(detectedHeaders)
        setMissingColumns(missing)
        setUnexpectedColumns(unexpected)
        if (!detectedHeaders.length) {
          setError('The CSV has no header or data columns.')
          return
        }
        if (missing.length || unexpected.length) return
        if (!output.data.length) {
          setError('The CSV contains no data rows.')
          return
        }

        const parsedRows: BatchRow[] = []
        const invalidRows: number[] = []
        output.data.forEach((record, index) => {
          const features: Record<string, number> = {}
          let valid = true
          for (const name of required) {
            const raw = String(record[name] ?? '').trim()
            const value = Number(raw)
            if (raw === '' || !Number.isFinite(value)) {
              valid = false
              break
            }
            features[name] = value
          }
          if (valid) parsedRows.push({ original: record, features })
          else invalidRows.push(index + 2)
        })
        if (invalidRows.length) {
          setError(`Invalid numeric values found in CSV row(s): ${invalidRows.join(', ')}`)
          setRows([])
          return
        }
        setRows(parsedRows)
      },
      error: (caught) => setError(caught.message),
    })
  }

  const submit = async () => {
    if (!rows.length) {
      setError('No valid CSV rows are available for prediction.')
      return
    }
    setLoading(true)
    setError('')
    setResults([])
    setProgress(0)
    const collected: BatchResult[] = []
    try {
      for (let start = 0; start < rows.length; start += MAX_BATCH_SIZE) {
        const chunk = rows.slice(start, start + MAX_BATCH_SIZE)
        const response = await predictBatch({
          flows: chunk.map((row) => ({ features: row.features })),
        })
        if (
          response.count !== chunk.length ||
          response.predictions.length !== chunk.length
        ) {
          throw new Error(
            `The API returned ${response.predictions.length} predictions for ${chunk.length} input rows.`,
          )
        }
        const chunkResults: BatchResult[] = []
        response.predictions.forEach((prediction, index) => {
          const rowIndex = start + index
          const result = {
            original: rows[rowIndex].original,
            rowIndex,
            prediction,
          }
          collected.push(result)
          chunkResults.push(result)
        })
        setResults([...collected])
        addRecords(
          chunkResults.map((item) => ({
            id: crypto.randomUUID(),
            timestamp: new Date().toISOString(),
            source: 'batch',
            originalRow: item.original,
            rowIndex: item.rowIndex,
            result: item.prediction,
          })),
        )
        setProgress(Math.round(Math.min(rows.length, start + chunk.length) / rows.length * 100))
      }
    } catch (caught) {
      const reason = getErrorMessage(caught)
      setError(
        collected.length
          ? `Batch stopped after ${collected.length} of ${rows.length} rows. Completed predictions are retained. ${reason}`
          : reason,
      )
    } finally {
      setLoading(false)
    }
  }

  const benignCount = results.filter((item) => item.prediction.predicted_class === 'BENIGN').length
  const attackCount = results.length - benignCount

  const distribution = useMemo(() => (
    Object.entries(
      results.reduce<Record<string, number>>((acc, item) => {
        const name = item.prediction.predicted_class
        acc[name] = (acc[name] ?? 0) + 1
        return acc
      }, {}),
    ).map(([name, count]) => ({ name, count }))
  ), [results])

  const classNames = ['All', ...(metadata?.supported_attack_classes ?? [])]
  const filteredResults = useMemo(() => {
    const filtered = filter === 'All'
      ? [...results]
      : results.filter((item) => item.prediction.predicted_class === filter)
    if (!sortByConfidence) return filtered
    return filtered.sort((a, b) => sortAscending
      ? (a.prediction.confidence ?? 0) - (b.prediction.confidence ?? 0)
      : (b.prediction.confidence ?? 0) - (a.prediction.confidence ?? 0))
  }, [results, filter, sortByConfidence, sortAscending])

  const downloadResults = () => {
    if (!results.length) return
    const exportRows = results.map((item) => ({
      ...item.original,
      predicted_class: item.prediction.predicted_class,
      predicted_class_id: item.prediction.predicted_class_id,
      confidence: item.prediction.confidence ?? '',
      model_name: item.prediction.model_name,
    }))
    const csv = Papa.unparse(exportRows)
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8;' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'prediction-results.csv'
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const drop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    const file = event.dataTransfer.files[0]
    if (file) parseFile(file)
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="page-eyebrow accent-analytics">Bulk Classification</p>
        <h1 className="page-title mt-1">Batch Prediction</h1>
      </div>

      {error && <Card className="border-red-500/30 bg-red-500/5 p-4 text-sm text-red-300">{error}</Card>}

      <Card className="p-6">
        <div
          onDragOver={(event) => event.preventDefault()}
          onDrop={drop}
          className="grid min-h-44 place-items-center rounded-2xl border border-dashed border-slate-700 bg-slate-950/30 px-4 text-center"
        >
          <div>
            <div className="mx-auto grid h-12 w-12 place-items-center rounded-xl border border-electric/20 bg-electric/10 text-electric">
              <Upload size={21} />
            </div>
            <p className="mt-3 text-sm font-medium text-slate-200">
              {fileName || 'Drop a CICIDS2017-style CSV here'}
            </p>
            <p className="mt-1 text-xs text-slate-500">CSV only · exactly {metadata?.request_feature_count ?? 65} raw feature columns</p>
            <button
              onClick={() => inputRef.current?.click()}
              disabled={!metadata || loadingMetadata}
              className="btn-primary mt-4 px-4 py-2"
            >
              {loadingMetadata ? 'Loading metadata...' : metadata ? 'Select CSV' : 'Metadata unavailable'}
            </button>
            <input ref={inputRef} type="file" accept=".csv,text/csv" className="hidden" onChange={(event) => event.target.files?.[0] && parseFile(event.target.files[0])} />
          </div>
        </div>

        {(missingColumns.length > 0 || unexpectedColumns.length > 0) && (
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-3">
              <p className="text-xs font-semibold text-red-300">Missing columns ({missingColumns.length})</p>
              <p className="mt-2 max-h-24 overflow-auto text-xs leading-5 text-red-200/70">{missingColumns.join(', ')}</p>
            </div>
            <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-3">
              <p className="text-xs font-semibold text-amber-300">Unexpected columns ({unexpectedColumns.length})</p>
              <p className="mt-2 max-h-24 overflow-auto text-xs leading-5 text-amber-200/70">{unexpectedColumns.join(', ') || 'None'}</p>
            </div>
          </div>
        )}

        {rows.length > 0 && (
          <div className="mt-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-medium text-slate-200">{rows.length} valid rows ready</p>
                <p className="mt-1 text-xs text-slate-500">Maximum batch chunk: {MAX_BATCH_SIZE} flows</p>
              </div>
              <button onClick={() => void submit()} disabled={loading} className="btn-primary px-4 py-2.5">
                {loading ? <RefreshCw size={15} className="animate-spin" /> : <Upload size={15} />}
                {loading ? `Processing ${progress}%` : 'Run Batch Prediction'}
              </button>
            </div>
            {loading && <div className="h-1.5 overflow-hidden rounded-full bg-slate-800"><div className="h-full bg-lime transition-all" style={{ width: `${progress}%` }} /></div>}
            <div className="mt-4 overflow-auto rounded-xl border border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-500">
                  <tr>{headers.slice(0, 7).map((header) => <th key={header} className="whitespace-nowrap px-3 py-2">{header}</th>)}</tr>
                </thead>
                <tbody>
                  {rows.slice(0, 5).map((row, index) => (
                    <tr key={index} className="border-t border-slate-800 text-slate-300">
                      {headers.slice(0, 7).map((header) => <td key={header} className="whitespace-nowrap px-3 py-2">{row.original[header]}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>

      {results.length > 0 && (
        <div className="space-y-4">
          <div className="grid gap-4 md:grid-cols-3">
            <Card className="p-4"><p className="text-xs text-slate-500">Rows Processed</p><p className="mt-2 text-2xl font-semibold text-primary">{results.length}</p></Card>
            <Card className="p-4"><p className="text-xs text-slate-500">Benign</p><p className="mt-2 text-2xl font-semibold text-emerald-400">{benignCount}</p></Card>
            <Card className="p-4"><p className="text-xs text-slate-500">Attacks</p><p className="mt-2 text-2xl font-semibold text-red-400">{attackCount}</p></Card>
          </div>

          <Card className="p-5">
            <h2 className="font-semibold text-primary">Predicted class distribution</h2>
            <div className="mt-3 flex flex-wrap gap-2">
              {distribution.map((item) => (
                <span key={item.name} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">{item.name}: <strong>{item.count}</strong></span>
              ))}
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-4">
              <div className="flex items-center gap-2">
                <Filter size={16} className="text-slate-500" />
                <select value={filter} onChange={(event) => setFilter(event.target.value)} className="rounded-lg border border-line bg-midnight px-3 py-2 text-xs text-primary">
                  {classNames.map((name) => <option key={name}>{name}</option>)}
                </select>
                <button
                  onClick={() => {
                    if (sortByConfidence) setSortAscending((current) => !current)
                    setSortByConfidence(true)
                  }}
                  className="btn-secondary px-3 py-2 text-xs"
                >
                  {sortByConfidence
                    ? `Confidence ${sortAscending ? '↑' : '↓'}`
                    : 'Sort by confidence'}
                </button>
              </div>
              <button onClick={downloadResults} className="btn-secondary px-3 py-2 text-xs">
                <Download size={14} /> Download CSV
              </button>
            </div>
            <div className="overflow-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900/70 text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Row</th>
                    <th className="px-4 py-3">Predicted Class</th>
                    <th className="px-4 py-3">Confidence</th>
                    <th className="px-4 py-3">Class ID</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredResults.map((item) => (
                    <tr key={item.rowIndex} className="text-slate-300">
                      <td className="px-4 py-3">{item.rowIndex + 1}</td>
                      <td className="px-4 py-3">
                        <span className="flex items-center gap-2">
                          {item.prediction.predicted_class === 'BENIGN' ? <ShieldCheck size={14} className="text-emerald-400" /> : <ShieldAlert size={14} className="text-red-400" />}
                          {item.prediction.predicted_class}
                        </span>
                      </td>
                      <td className="px-4 py-3">{formatConfidence(item.prediction.confidence)}</td>
                      <td className="px-4 py-3">{item.prediction.predicted_class_id}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
    </div>
  )
}
