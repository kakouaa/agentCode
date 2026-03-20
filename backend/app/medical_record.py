from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Gender(str, Enum):
    male = "male"
    female = "female"
    other = "other"
    unknown = "unknown"


class VisitType(str, Enum):
    outpatient = "outpatient"
    emergency = "emergency"
    inpatient = "inpatient"
    telemedicine = "telemedicine"


class AllergySeverity(str, Enum):
    mild = "mild"
    moderate = "moderate"
    severe = "severe"
    unknown = "unknown"


class LabFlag(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"
    critical = "critical"


class SafetyLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Disposition(str, Enum):
    home = "home"
    observation = "observation"
    emergency_transfer = "emergency_transfer"
    admission = "admission"
    specialist_referral = "specialist_referral"


class SourceType(str, Enum):
    guideline = "guideline"
    drug_label = "drug_label"
    journal = "journal"
    textbook = "textbook"
    local_protocol = "local_protocol"
    other = "other"


class ContactPerson(BaseModel):
    name: str
    relation: Optional[str] = None
    phone: Optional[str] = None


class PatientInfo(BaseModel):
    patient_id: Optional[str] = None
    full_name: str
    gender: Gender = Gender.unknown
    date_of_birth: Optional[date] = None
    age_years: Optional[int] = Field(default=None, ge=0, le=130)
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[ContactPerson] = None


class EncounterInfo(BaseModel):
    encounter_id: Optional[str] = None
    visit_type: VisitType = VisitType.outpatient
    chief_complaint: str
    symptom_onset_at: Optional[datetime] = None
    arrived_at: datetime
    triage_level: Optional[int] = Field(default=None, ge=1, le=5)
    department: Optional[str] = None
    source: Optional[str] = None


class SymptomItem(BaseModel):
    name: str
    onset_at: Optional[datetime] = None
    duration_hours: Optional[int] = Field(default=None, ge=0)
    severity_0_to_10: Optional[int] = Field(default=None, ge=0, le=10)
    progression: Optional[str] = None
    associated_symptoms: List[str] = Field(default_factory=list)
    aggravating_factors: List[str] = Field(default_factory=list)
    relieving_factors: List[str] = Field(default_factory=list)


class AllergyItem(BaseModel):
    allergen: str
    reaction: Optional[str] = None
    severity: AllergySeverity = AllergySeverity.unknown
    verified: bool = False


class MedicationItem(BaseModel):
    name: str
    dose: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    indication: Optional[str] = None
    last_taken_at: Optional[datetime] = None


class HistorySection(BaseModel):
    present_illness_summary: str
    symptom_items: List[SymptomItem] = Field(default_factory=list)
    past_medical_history: List[str] = Field(default_factory=list)
    surgical_history: List[str] = Field(default_factory=list)
    family_history: List[str] = Field(default_factory=list)
    social_history: List[str] = Field(default_factory=list)
    allergy_history: List[AllergyItem] = Field(default_factory=list)
    medication_history: List[MedicationItem] = Field(default_factory=list)


class VitalSigns(BaseModel):
    temperature_c: Optional[float] = None
    heart_rate_bpm: Optional[int] = None
    respiratory_rate_bpm: Optional[int] = None
    systolic_bp_mmhg: Optional[int] = None
    diastolic_bp_mmhg: Optional[int] = None
    spo2_percent: Optional[float] = Field(default=None, ge=0, le=100)
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None


class PhysicalFinding(BaseModel):
    system: str
    finding: str
    value: Optional[str] = None
    abnormal: bool = False


class ExamSection(BaseModel):
    vital_signs: VitalSigns
    physical_findings: List[PhysicalFinding] = Field(default_factory=list)


class LabResult(BaseModel):
    test_name: str
    value: str
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    flag: LabFlag = LabFlag.normal
    sampled_at: Optional[datetime] = None


class ImagingResult(BaseModel):
    modality: str
    body_part: Optional[str] = None
    impression: str
    performed_at: Optional[datetime] = None


class InvestigationSection(BaseModel):
    lab_results: List[LabResult] = Field(default_factory=list)
    imaging_results: List[ImagingResult] = Field(default_factory=list)


class DifferentialDiagnosis(BaseModel):
    diagnosis: str
    likelihood: float = Field(ge=0, le=1)
    evidence_for: List[str] = Field(default_factory=list)
    evidence_against: List[str] = Field(default_factory=list)


class AssessmentSection(BaseModel):
    differential_diagnoses: List[DifferentialDiagnosis] = Field(default_factory=list)
    most_likely_diagnosis: Optional[str] = None
    reasoning_summary: str
    confidence: float = Field(ge=0, le=1)
    icd10_codes: List[str] = Field(default_factory=list)
    red_flags: List[str] = Field(default_factory=list)


class ReviewSection(BaseModel):
    safety_level: SafetyLevel = SafetyLevel.medium
    consistency_checks: List[str] = Field(default_factory=list)
    risk_alerts: List[str] = Field(default_factory=list)
    blocked_recommendations: List[str] = Field(default_factory=list)
    reviewer_notes: Optional[str] = None


class MedicationRecommendation(BaseModel):
    name: str
    dose: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None
    contraindication_notes: List[str] = Field(default_factory=list)


class FollowUpItem(BaseModel):
    action: str
    timeframe: Optional[str] = None
    trigger_condition: Optional[str] = None


class PlanSection(BaseModel):
    disposition: Disposition
    recommended_tests: List[str] = Field(default_factory=list)
    medications: List[MedicationRecommendation] = Field(default_factory=list)
    follow_up: List[FollowUpItem] = Field(default_factory=list)
    patient_education: List[str] = Field(default_factory=list)


class Citation(BaseModel):
    source_id: str
    source_type: SourceType
    title: str
    section: Optional[str] = None
    url: Optional[str] = None
    published_at: Optional[date] = None
    snippet: Optional[str] = None
    relevance_score: float = Field(ge=0, le=1)


class AgentStage(str, Enum):
    triage = "triage"
    diagnosis = "diagnosis"
    review = "review"
    report = "report"


class AgentTraceStep(BaseModel):
    stage: AgentStage
    model: Optional[str] = None
    prompt_version: Optional[str] = None
    started_at: datetime
    finished_at: datetime
    input_summary: str
    output_summary: str
    confidence: Optional[float] = Field(default=None, ge=0, le=1)
    citations: List[Citation] = Field(default_factory=list)


class StructuredMedicalRecord(BaseModel):
    schema_version: str = "1.0.0"
    record_id: str
    case_id: Optional[int] = None
    language: str = "zh-CN"
    created_at: datetime
    updated_at: datetime
    patient: PatientInfo
    encounter: EncounterInfo
    history: HistorySection
    exam: ExamSection
    investigations: InvestigationSection
    assessment: AssessmentSection
    review: ReviewSection
    plan: PlanSection
    citations: List[Citation] = Field(default_factory=list)
    agent_trace: List[AgentTraceStep] = Field(default_factory=list)
    disclaimer: str = (
        "For clinical decision support only. Final diagnosis must be made by a "
        "licensed clinician."
    )


def build_medical_record_example() -> StructuredMedicalRecord:
    now = datetime.utcnow()
    return StructuredMedicalRecord(
        record_id="mr_20260318_0001",
        case_id=1,
        created_at=now,
        updated_at=now,
        patient=PatientInfo(
            patient_id="P00012345",
            full_name="Zhang San",
            gender=Gender.male,
            age_years=36,
            phone="+86-13800001111",
        ),
        encounter=EncounterInfo(
            encounter_id="E00067890",
            visit_type=VisitType.telemedicine,
            chief_complaint="Fever and cough for 2 days",
            arrived_at=now,
            triage_level=3,
            department="Respiratory",
        ),
        history=HistorySection(
            present_illness_summary=(
                "Fever up to 38.7C with dry cough, no dyspnea at rest."
            ),
            symptom_items=[
                SymptomItem(
                    name="fever",
                    duration_hours=48,
                    severity_0_to_10=6,
                    associated_symptoms=["dry cough", "fatigue"],
                )
            ],
            past_medical_history=["Hypertension"],
            allergy_history=[
                AllergyItem(
                    allergen="Penicillin",
                    reaction="Rash",
                    severity=AllergySeverity.moderate,
                    verified=True,
                )
            ],
            medication_history=[
                MedicationItem(
                    name="Amlodipine",
                    dose="5 mg",
                    frequency="once daily",
                )
            ],
        ),
        exam=ExamSection(
            vital_signs=VitalSigns(
                temperature_c=38.2,
                heart_rate_bpm=98,
                respiratory_rate_bpm=20,
                systolic_bp_mmhg=132,
                diastolic_bp_mmhg=84,
                spo2_percent=97,
            ),
            physical_findings=[
                PhysicalFinding(
                    system="respiratory",
                    finding="Lung auscultation",
                    value="No obvious crackles",
                    abnormal=False,
                )
            ],
        ),
        investigations=InvestigationSection(
            lab_results=[
                LabResult(
                    test_name="WBC",
                    value="8.9",
                    unit="x10^9/L",
                    reference_range="3.5-9.5",
                    flag=LabFlag.normal,
                )
            ],
            imaging_results=[],
        ),
        assessment=AssessmentSection(
            differential_diagnoses=[
                DifferentialDiagnosis(
                    diagnosis="Upper respiratory tract infection",
                    likelihood=0.72,
                    evidence_for=["Acute onset fever and cough", "No severe red flags"],
                ),
                DifferentialDiagnosis(
                    diagnosis="Acute bronchitis",
                    likelihood=0.21,
                    evidence_for=["Persistent cough"],
                ),
            ],
            most_likely_diagnosis="Upper respiratory tract infection",
            reasoning_summary=(
                "Symptoms and vitals suggest uncomplicated respiratory infection."
            ),
            confidence=0.78,
            icd10_codes=["J06.9"],
            red_flags=["Persistent high fever > 39C", "Shortness of breath"],
        ),
        review=ReviewSection(
            safety_level=SafetyLevel.medium,
            consistency_checks=[
                "No contradiction found between symptoms and preliminary diagnosis"
            ],
            risk_alerts=[
                "Avoid penicillin-class antibiotics due to documented allergy"
            ],
        ),
        plan=PlanSection(
            disposition=Disposition.home,
            recommended_tests=["Influenza A/B antigen if fever persists > 72h"],
            medications=[
                MedicationRecommendation(
                    name="Acetaminophen",
                    dose="500 mg",
                    route="PO",
                    frequency="q6-8h prn fever",
                    duration="up to 3 days",
                )
            ],
            follow_up=[
                FollowUpItem(
                    action="Re-evaluate in clinic",
                    timeframe="24-48h",
                    trigger_condition="If fever worsens or dyspnea occurs",
                )
            ],
            patient_education=[
                "Hydration and rest",
                "Seek urgent care for chest pain or SpO2 < 94%",
            ],
        ),
        citations=[
            Citation(
                source_id="guide_respiratory_2025_001",
                source_type=SourceType.guideline,
                title="Adult Acute Respiratory Infection Guideline",
                section="Initial assessment",
                relevance_score=0.93,
            )
        ],
        agent_trace=[
            AgentTraceStep(
                stage=AgentStage.triage,
                model="gpt-5.4",
                prompt_version="triage.v1",
                started_at=now,
                finished_at=now,
                input_summary="Patient free-text symptoms",
                output_summary="Captured structured symptoms and risk level",
                confidence=0.84,
            )
        ],
    )

