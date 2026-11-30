export interface HealthResponse {
  status: string
  model_loading_status: string
  model_name: string
  model_version: string | null
}

export interface MetadataResponse {
  model_name: string
  model_version: string | null
  expected_feature_count: number
  expected_feature_names: string[]
  model_input_dtype: string
  request_feature_count: number
  request_feature_names: string[]
  request_value_type: string
  supported_attack_classes: string[]
  label_mapping: Record<string, number>
  prediction_probabilities_supported: boolean
  preprocessing_applied_by_api: boolean
}

export interface PredictionRequest {
  features: Record<string, number>
}

export interface PredictionResponse {
  predicted_class: string
  predicted_class_id: number
  confidence: number | null
  probabilities: Record<string, number> | null
  model_name: string
}

export interface BatchPredictionRequest {
  flows: PredictionRequest[]
}

export interface BatchPredictionResponse {
  predictions: PredictionResponse[]
  count: number
}
