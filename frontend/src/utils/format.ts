export function isAttackClass(className: string): boolean {
  return className !== 'BENIGN'
}

export function formatConfidence(value: number | null): string {
  return value === null ? 'Unavailable' : `${(value * 100).toFixed(2)}%`
}

export function formatTime(timestamp: string): string {
  return new Intl.DateTimeFormat(undefined, {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).format(new Date(timestamp))
}

export function getErrorMessage(error: unknown): string {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const response = (
      error as {
        response?: { data?: { detail?: unknown } }
      }
    ).response
    if (typeof response?.data?.detail === 'string') {
      return response.data.detail
    }
    if (typeof response?.data?.detail === 'object') {
      const detail = response.data.detail as {
        message?: string
        missing_features?: string[]
        extra_features?: string[]
      }
      const pieces = [detail.message]
      if (detail.missing_features?.length) {
        pieces.push(`Missing: ${detail.missing_features.join(', ')}`)
      }
      if (detail.extra_features?.length) {
        pieces.push(`Unexpected: ${detail.extra_features.join(', ')}`)
      }
      return pieces.filter(Boolean).join('. ')
    }
  }
  if (error instanceof Error) return error.message
  return 'An unexpected API error occurred.'
}
