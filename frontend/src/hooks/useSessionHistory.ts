import { useContext } from 'react'
import { SessionContext } from '../context/sessionContextState'

export function useSessionHistory() {
  const context = useContext(SessionContext)
  if (!context) {
    throw new Error('useSessionHistory must be used within SessionProvider')
  }
  return context
}
