"""Structured-output schemas. Gemini is asked to return JSON matching these models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

GapStatus = Literal["Met", "Partially Met", "Not Met", "Unknown"]
Level = Literal["Critical", "High", "Medium", "Low"]
Phase = Literal["Preparation", "Implementation", "Operationalization", "Audit"]


class Questions(BaseModel):
    questions: list[str]


class GapItem(BaseModel):
    control_id: str
    control_name: str
    requirement: str
    current_state: str
    status: GapStatus
    risk_level: Level
    remediation: str
    owner: str
    evidence_needed: str
    effort: Literal["S", "M", "L"]
    phase: Phase


class GapReport(BaseModel):
    executive_summary: str
    readiness_percent: int
    items: list[GapItem]


class CrosswalkRow(BaseModel):
    domain: str
    control_objective: str
    soc2: str
    iso27001: str
    cmmc: str
    iso42001: str
    hipaa: str
    cis_v8: str
    notes: str
    confidence: Literal["High", "Medium", "Low"]


class Crosswalk(BaseModel):
    rows: list[CrosswalkRow]


class RiskItem(BaseModel):
    title: str
    description: str
    asset: str
    category: str
    likelihood: int
    impact: int
    existing_controls: str
    treatment: Literal["Mitigate", "Transfer", "Accept", "Avoid"]
    treatment_plan: str
    owner: str
    related_controls: str
    target_days: int


class RiskRegister(BaseModel):
    risks: list[RiskItem]


class DataAsset(BaseModel):
    asset_name: str
    description: str
    classification: Literal["Public", "Internal", "Confidential", "Restricted"]
    data_elements: str
    system_of_record: str
    owner: str
    location: str
    retention: str
    regulations: str
    encryption: str
    access: str
    third_parties: str


class DataInventory(BaseModel):
    assets: list[DataAsset]


class AISystem(BaseModel):
    system_name: str
    purpose: str
    provider_model: str
    deployment: str
    data_used: str
    personal_data: bool
    phi: bool
    decision_impact: str
    human_oversight: str
    risk_tier: Literal["Minimal", "Limited", "High", "Prohibited"]
    impact_assessment_status: str
    vendor_training_retention_terms: str
    monitoring: str
    owner: str
    iso42001_controls: str


class AIInventory(BaseModel):
    systems: list[AISystem]
