import type { PredictionResponse } from './api'

export interface PredictionRecord {
  id: string
  timestamp: string
  source: 'single' | 'batch'
  originalRow?: Record<string, string | number>
  rowIndex?: number
  result: PredictionResponse
}
