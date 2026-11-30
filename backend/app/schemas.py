"""Validated API request and response models."""

from __future__ import annotations

from typing import Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt

NumericValue = Union[StrictFloat, StrictInt]


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    features: Dict[str, NumericValue]


class BatchPredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flows: List[PredictionRequest] = Field(min_length=1)


class PredictionResponse(BaseModel):
    predicted_class: str
    predicted_class_id: int
    confidence: Optional[float]
    probabilities: Optional[Dict[str, float]]
    model_name: str


class BatchPredictionResponse(BaseModel):
    predictions: List[PredictionResponse]
    count: int


class HealthResponse(BaseModel):
    status: str
    model_loading_status: str
    model_name: str
    model_version: Optional[str]


class MetadataResponse(BaseModel):
    model_name: str
    model_version: Optional[str]
    expected_feature_count: int
    expected_feature_names: List[str]
    model_input_dtype: str
    request_feature_count: int
    request_feature_names: List[str]
    request_value_type: str
    supported_attack_classes: List[str]
    label_mapping: Dict[str, int]
    prediction_probabilities_supported: bool
    preprocessing_applied_by_api: bool
