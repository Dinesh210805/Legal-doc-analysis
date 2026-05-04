from pydantic import BaseModel, Field
from typing import Literal
from enum import Enum


class RiskLevel(str, Enum):
    HIGH   = "High"
    MEDIUM = "Medium"
    LOW    = "Low"


class ClauseType(str, Enum):
    LIABILITY      = "Liability"
    TERMINATION    = "Termination"
    IP_OWNERSHIP   = "IP Ownership"
    PAYMENT        = "Payment Terms"
    CONFIDENTIALITY= "Confidentiality"
    INDEMNIFICATION= "Indemnification"
    DISPUTE        = "Dispute Resolution"
    NON_COMPETE    = "Non-Compete"
    GOVERNING_LAW  = "Governing Law"
    OTHER          = "Other"


class Clause(BaseModel):
    clause_type:  ClauseType = Field(description="Category of this clause")
    summary:      str        = Field(description="1-2 sentence plain English summary")
    exact_quote:  str        = Field(description="Verbatim excerpt from the document (max 300 chars)")
    page_number:  int | None = Field(default=None, description="Page where clause appears")


class RiskFlag(BaseModel):
    title:        str        = Field(description="Short name for this risk (e.g. 'Uncapped liability')")
    severity:     RiskLevel  = Field(description="Risk severity level")
    risk_type:    ClauseType = Field(description="Which clause category this risk belongs to")
    explanation:  str        = Field(description="Why this is risky in plain English (2-3 sentences)")
    exact_quote:  str        = Field(description="The specific problematic language from the document")
    recommendation: str      = Field(description="What to negotiate or watch out for")


class AnalysisReport(BaseModel):
    document_title:   str              = Field(description="Inferred name/title of the document")
    document_type:    str              = Field(description="e.g. Employment Agreement, NDA, SaaS Contract")
    executive_summary: str             = Field(description="3-5 sentence overall assessment for a non-lawyer")
    overall_risk:     RiskLevel        = Field(description="Aggregate risk level of the entire document")
    clauses:          list[Clause]     = Field(description="All major clauses identified")
    risk_flags:       list[RiskFlag]   = Field(description="Specific risky provisions found")
    missing_clauses:  list[str]        = Field(description="Important clauses typically expected but absent")
    recommendations:  list[str]        = Field(description="Top 3-5 actionable recommendations")