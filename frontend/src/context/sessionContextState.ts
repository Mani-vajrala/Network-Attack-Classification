import { createContext } from 'react'
import type { PredictionRecord } from '../types/session'

export interface SessionContextValue {
  history: PredictionRecord[]
  addRecords: (records: PredictionRecord[]) => void
  clearHistory: () => void
}

export const SessionContext = createContext<SessionContextValue | null>(null)
