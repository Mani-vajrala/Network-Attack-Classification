import {
  useCallback,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import type { PredictionRecord } from '../types/session'
import { SessionContext } from './sessionContextState'

export function SessionProvider({ children }: { children: ReactNode }) {
  const [history, setHistory] = useState<PredictionRecord[]>([])
  const addRecords = useCallback((records: PredictionRecord[]) => {
    setHistory((current) => [...records].reverse().concat(current))
  }, [])
  const clearHistory = useCallback(() => setHistory([]), [])
  const value = useMemo(
    () => ({ history, addRecords, clearHistory }),
    [history, addRecords, clearHistory],
  )
  return (
    <SessionContext.Provider value={value}>
      {children}
    </SessionContext.Provider>
  )
}
