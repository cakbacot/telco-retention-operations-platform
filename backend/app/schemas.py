"""Skema validasi input dan output API (Pydantic v2)."""
from typing import Literal

from pydantic import BaseModel, Field

YesNo = Literal["Yes", "No"]
YesNoNoInternet = Literal["Yes", "No", "No internet service"]
RoleLiteral = Literal["admin", "lead", "agent"]
RiskLiteral = Literal["Rendah", "Sedang", "Tinggi"]
CaseStatusLiteral = Literal["Open", "Contacted", "Offer Sent", "Retained", "Churned"]
PriorityLiteral = Literal["Low", "Medium", "High"]


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=4, max_length=128)


class UserSummary(BaseModel):
    id: int
    username: str
    full_name: str
    role: RoleLiteral
    is_active: bool
    created_at: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=80)
    role: RoleLiteral
    password: str = Field(min_length=8, max_length=128)


class UserStatusUpdate(BaseModel):
    is_active: bool


class CustomerInput(BaseModel):
    gender: Literal["Female", "Male"] = "Female"
    SeniorCitizen: YesNo = "No"
    Partner: YesNo = "No"
    Dependents: YesNo = "No"
    tenure: int = Field(ge=0, le=100, description="Lama berlangganan (bulan)")
    PhoneService: YesNo = "Yes"
    MultipleLines: Literal["Yes", "No", "No phone service"] = "No"
    InternetService: Literal["DSL", "Fiber optic", "No"] = "Fiber optic"
    OnlineSecurity: YesNoNoInternet = "No"
    OnlineBackup: YesNoNoInternet = "No"
    DeviceProtection: YesNoNoInternet = "No"
    TechSupport: YesNoNoInternet = "No"
    StreamingTV: YesNoNoInternet = "No"
    StreamingMovies: YesNoNoInternet = "No"
    Contract: Literal["Month-to-month", "One year", "Two year"] = "Month-to-month"
    PaperlessBilling: YesNo = "Yes"
    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ] = "Electronic check"
    MonthlyCharges: float = Field(ge=0, le=500, description="Tagihan bulanan (USD)")
    TotalCharges: float | None = Field(
        default=None,
        ge=0,
        description="Total tagihan; kosong berarti dihitung otomatis tenure x MonthlyCharges",
    )


class CustomerUpsertRequest(CustomerInput):
    customer_code: str = Field(min_length=3, max_length=24, pattern=r"^[A-Z0-9-]+$")
    full_name: str = Field(min_length=2, max_length=80)


class Factor(BaseModel):
    feature: str
    contribution: float
    effect: str


class PredictionOutput(BaseModel):
    assessment_id: int | None = None
    churn_probability: float
    prediction: YesNo
    risk_category: RiskLiteral
    recommended_offer: str
    top_factors: list[Factor]


class BatchItem(PredictionOutput):
    index: int = Field(description="Urutan pelanggan pada permintaan awal")
    customer_code: str | None = None
    full_name: str | None = None


class CustomerRecord(BaseModel):
    id: int
    customer_code: str
    full_name: str
    tenure: int
    contract: str
    internet_service: str
    payment_method: str
    monthly_charges: float
    total_charges: float
    churn_probability: float | None = None
    prediction: str | None = None
    risk_category: str | None = None
    top_factors: list[Factor] = Field(default_factory=list)
    active_case_id: int | None = None
    active_case_number: str | None = None
    active_case_status: str | None = None


class CaseCreateRequest(BaseModel):
    customer_id: int
    assigned_to: int | None = None
    priority: PriorityLiteral | None = None
    recommended_offer: str | None = Field(default=None, max_length=240)
    note: str = Field(default="Kasus retensi dibuka berdasarkan skor risiko churn.", min_length=3, max_length=500)


class CaseUpdateRequest(BaseModel):
    status: CaseStatusLiteral | None = None
    assigned_to: int | None = None
    priority: PriorityLiteral | None = None
    recommended_offer: str | None = Field(default=None, max_length=240)
    note: str = Field(min_length=3, max_length=500)


class CaseNoteOut(BaseModel):
    id: int
    author_name: str
    status_from: str | None
    status_to: str | None
    note: str
    created_at: str


class RetentionCaseOut(BaseModel):
    id: int
    case_number: str
    customer_id: int
    customer_code: str
    customer_name: str
    monthly_charges: float
    contract: str
    tenure: int
    churn_probability: float | None
    risk_category: str | None
    assigned_to: int | None
    assignee_name: str | None
    status: CaseStatusLiteral
    priority: PriorityLiteral
    recommended_offer: str
    outcome_notes: str
    opened_at: str
    updated_at: str
    closed_at: str | None
    notes: list[CaseNoteOut] = Field(default_factory=list)


class DashboardSummary(BaseModel):
    total_customers: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    mrr_total: float
    mrr_high_risk: float
    mrr_medium_risk: float
    mrr_low_risk: float
    open_cases_count: int
    retained_cases_count: int
    churned_cases_count: int
    retention_success_rate: float
    cases_by_status: dict[str, int]
    high_risk_by_contract: dict[str, int]


class AuditLogOut(BaseModel):
    id: int
    actor_username: str | None
    actor_role: str | None
    action: str
    entity_type: str
    entity_id: str | None
    detail: dict
    created_at: str
