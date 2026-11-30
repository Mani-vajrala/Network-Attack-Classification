import { api } from './api'
import type {
  BatchPredictionRequest,
  BatchPredictionResponse,
  PredictionRequest,
  PredictionResponse,
} from '../types/api'

export async function predictOne(
  request: PredictionRequest,
): Promise<PredictionResponse> {
  const response = await api.post<PredictionResponse>(
    '/api/v1/predict',
    request,
  )
  return response.data
}

export async function predictBatch(
  request: BatchPredictionRequest,
): Promise<BatchPredictionResponse> {
  const response = await api.post<BatchPredictionResponse>(
    '/api/v1/predict/batch',
    request,
  )
  return response.data
}
