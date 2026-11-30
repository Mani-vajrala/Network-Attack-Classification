import { api } from './api'
import type { HealthResponse, MetadataResponse } from '../types/api'

export async function getHealth(): Promise<HealthResponse> {
  const response = await api.get<HealthResponse>('/health')
  return response.data
}

export async function getMetadata(): Promise<MetadataResponse> {
  const response = await api.get<MetadataResponse>('/api/v1/metadata')
  return response.data
}
