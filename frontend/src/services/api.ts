import axios from 'axios'

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ??
  'http://localhost:8001'

export const MAX_BATCH_SIZE = Math.max(
  1,
  Number(import.meta.env.VITE_MAX_BATCH_SIZE ?? 256) || 256,
)

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30_000,
  headers: { 'Content-Type': 'application/json' },
})
