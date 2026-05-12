"""Pydantic schemas for ClaimMate analysis output."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Deadline(BaseModel):
    date: str = ""
    what: str = ""
    consequence_if_missed: str = ""


class Action(BaseModel):
    step: int = 0
    do_this: str = ""
    why: str = ""


class Amount(BaseModel):
    label: str = ""
    value: str = ""


class LetterAnalysis(BaseModel):
    doc_type: str = "other"
    sender: str = ""
    recipient: str = ""
    issued_date: str = ""
    one_line: str = ""
    summary: str = ""
    stakes: Literal["critical", "high", "medium", "low"] = "medium"
    deadlines: list[Deadline] = Field(default_factory=list)
    actions: list[Action] = Field(default_factory=list)
    needs_legal_help: bool = False
    legal_help_reason: str = ""
    amounts: list[Amount] = Field(default_factory=list)
    case_or_reference_numbers: list[str] = Field(default_factory=list)
    phone_numbers_on_letter: list[str] = Field(default_factory=list)
    language_of_letter: str = "en"
    confidence: float = 0.0


class AnalyzeResponse(BaseModel):
    analysis: LetterAnalysis
    perf: dict
    raw_model_output: str = ""


class LegalAidOrg(BaseModel):
    name: str
    phone: str
    website: str = ""
    states: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    notes: str = ""


class DraftRequest(BaseModel):
    analysis: LetterAnalysis
    user_situation: str


class DraftResponse(BaseModel):
    letter: str
    perf: dict


class TranslateRequest(BaseModel):
    text: str
    target_language: str  # e.g. "Spanish", "Vietnamese"


class TranslateResponse(BaseModel):
    translation: str
    perf: dict
