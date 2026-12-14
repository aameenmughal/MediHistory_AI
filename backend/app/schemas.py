from datetime import date as DateType, datetime, timezone
from pydantic import BaseModel, ConfigDict,Field
from typing import Literal,Annotated, Union

class PatientCreate(BaseModel):
    full_name: str
    date_of_birth: DateType
    gender: str
    phone_number: str
    blood_group: str | None = None


class PatientResponse(BaseModel):
    id: int
    full_name: str
    date_of_birth: DateType
    gender: str
    phone_number: str
    blood_group: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class PatientUpdate(BaseModel):
     full_name: str | None = None
     date_of_birth: DateType | None = None
     gender: str | None = None
     phone_number: str | None = None
     blood_group: str | None = None



class MedicalDocumentResponse(BaseModel):
    id: int
    patient_id: int
    original_filename: str
    stored_filename:str
    document_type: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentInformation(BaseModel):
    document_type: str | None = None
    document_title: str | None = None
    document_date: DateType | None = None
    healthcare_provider: str | None = None

class PatientInformation(BaseModel):
    patient_name: str | None = None
    age: int | None = None
    date_of_birth: DateType | None = None
    gender: str | None = None

class MedicationInformation(BaseModel):
    medicine_name: str | None = None
    generic_name: str | None = None

    strength: str | None = None
    dosage: str | None = None
    dosage_form: str | None = None

    frequency: str | None = None
    duration: str | None = None

    timing: str | None = None
    instructions: str | None = None

    quantity: str | None = None
    refills: int | None = None

    is_prn: bool | None = None
    prn_reason: str | None = None

    prescribed_by: str | None = None
    notes: str | None = None

class MedicalHistoryInformation(BaseModel):
    condition_name: str | None = None
    history_type: str | None = None
    date: DateType | None = None
    status: str | None = None
    notes: str | None = None


class LabResultInformation(BaseModel):
    test_name: str | None = None
    result: str | None = None
    unit: str | None = None
    reference_range: str | None = None
    status: str | None = None
    test_date: DateType | None = None
    notes: str | None = None



class AllergyInformation(BaseModel):
    allergen: str | None = None
    allergy_type: str | None = None
    allergy_status: str | None = None
    reaction: str | None = None
    severity: str | None = None
    notes: str | None = None


class ProcedureInformation(BaseModel):
    procedure_name: str | None = None
    procedure_type: str | None = None
    procedure_date: DateType | None = None
    body_part: str | None = None
    indication: str | None = None
    findings: str | None = None
    outcome: str | None = None
    performed_by: str | None = None
    healthcare_provider: str | None = None
    notes: str | None = None


class SymptomInformation(BaseModel):
    symptom_name: str | None = None
    description: str | None = None
    onset_date: DateType | None = None
    duration: str | None = None
    severity: str | None = None
    notes: str | None = None


class DiagnosisInformation(BaseModel):
    diagnosis_name: str | None = None
    diagnosis_code: str | None = None
    diagnosis_date: DateType | None = None
    status: str | None = None
    description: str | None = None
    notes: str | None = None



class VitalSignsInformation(BaseModel):
    blood_pressure: str | None = None
    heart_rate: str | None = None
    temperature: str | None = None
    respiratory_rate: str | None = None
    oxygen_saturation: str | None = None
    weight: str | None = None
    height: str | None = None
    bmi: str | None = None
    recorded_at: DateType | None = None
    notes: str | None = None


class RadiologyInformation(BaseModel):
    imaging_type: str | None = None
    body_part: str | None = None
    study_date: DateType | None = None
    findings: str | None = None
    impression: str | None = None
    recommendations: str | None = None
    notes: str | None = None


class UniversalMedicalDocument(BaseModel):

    document: DocumentInformation | None = None
    patient: PatientInformation | None = None

    medications: list[MedicationInformation] = Field(default_factory=list)
    diagnoses: list[DiagnosisInformation] = Field(default_factory=list)
    allergies: list[AllergyInformation] = Field(default_factory=list)
    symptoms: list[SymptomInformation] = Field(default_factory=list)

    vital_signs: list[VitalSignsInformation] = Field(default_factory=list)
    lab_results: list[LabResultInformation] = Field(default_factory=list)
    radiology: list[RadiologyInformation] = Field(default_factory=list)
    procedures: list[ProcedureInformation] = Field(default_factory=list)
    medical_history: list[MedicalHistoryInformation] = Field(default_factory=list)


class ExtractedField(BaseModel):
    value: str | int | float | bool | None = None

    status: Literal[
        "extracted",
        "not_found",
        "unreadable",
        "uncertain"
    ]

    original_text: str | None = None


class RawMedicationInformation(BaseModel):

    medicine_name: ExtractedField
    generic_name: ExtractedField

    strength: ExtractedField
    dosage: ExtractedField
    dosage_form: ExtractedField

    frequency: ExtractedField
    duration: ExtractedField

    timing: ExtractedField
    instructions: ExtractedField

    quantity: ExtractedField
    refills: ExtractedField

    is_prn: ExtractedField
    prn_reason: ExtractedField

    prescribed_by: ExtractedField
    notes: ExtractedField

    medication_status: ExtractedField
    original_prescription_notation: ExtractedField


class RawDocumentInformation(BaseModel):
    document_type: ExtractedField
    document_title: ExtractedField
    document_date: ExtractedField
    healthcare_provider: ExtractedField


class RawPatientInformation(BaseModel):
    patient_name: ExtractedField
    age: ExtractedField
    date_of_birth: ExtractedField
    gender: ExtractedField
    patient_id: ExtractedField
    contact_information: ExtractedField
    blood_group: ExtractedField


class RawDiagnosisInformation(BaseModel):
    diagnosis_name: ExtractedField
    diagnosis_code: ExtractedField
    diagnosis_date: ExtractedField
    status: ExtractedField
    description: ExtractedField
    notes: ExtractedField


class RawAllergyInformation(BaseModel):
    allergen: ExtractedField
    allergy_type: ExtractedField
    allergy_status: ExtractedField
    reaction: ExtractedField
    severity: ExtractedField
    notes: ExtractedField


class RawSymptomInformation(BaseModel):
    symptom_name: ExtractedField
    description: ExtractedField
    onset_date: ExtractedField
    duration: ExtractedField
    severity: ExtractedField
    notes: ExtractedField


class RawVitalSignsInformation(BaseModel):
    blood_pressure: ExtractedField
    heart_rate: ExtractedField
    temperature: ExtractedField
    respiratory_rate: ExtractedField
    oxygen_saturation: ExtractedField
    weight: ExtractedField
    height: ExtractedField
    bmi: ExtractedField
    recorded_at: ExtractedField
    notes: ExtractedField


class RawLabResultInformation(BaseModel):
    test_name: ExtractedField
    result: ExtractedField
    unit: ExtractedField
    reference_range: ExtractedField
    status: ExtractedField
    test_date: ExtractedField
    notes: ExtractedField


class RawRadiologyInformation(BaseModel):
    imaging_type: ExtractedField
    body_part: ExtractedField
    study_date: ExtractedField
    findings: ExtractedField
    impression: ExtractedField
    recommendations: ExtractedField
    notes: ExtractedField


class RawProcedureInformation(BaseModel):
    procedure_name: ExtractedField
    procedure_type: ExtractedField
    procedure_date: ExtractedField
    body_part: ExtractedField
    indication: ExtractedField
    findings: ExtractedField
    outcome: ExtractedField
    performed_by: ExtractedField
    healthcare_provider: ExtractedField
    notes: ExtractedField


class RawMedicalHistoryInformation(BaseModel):
    condition_name: ExtractedField
    history_type: ExtractedField
    date: ExtractedField
    status: ExtractedField
    notes: ExtractedField

class RawUniversalMedicalDocument(BaseModel):

    document: RawDocumentInformation
    patient: RawPatientInformation

    medical_history: list[RawMedicalHistoryInformation] = Field(
        default_factory=list
    )

    medications: list[RawMedicationInformation] = Field(
        default_factory=list
    )

    diagnoses: list[RawDiagnosisInformation] = Field(
        default_factory=list
    )

    allergies: list[RawAllergyInformation] = Field(
        default_factory=list
    )

    symptoms: list[RawSymptomInformation] = Field(
        default_factory=list
    )

    vital_signs: list[RawVitalSignsInformation] = Field(
        default_factory=list
    )

    lab_results: list[RawLabResultInformation] = Field(
        default_factory=list
    )

    radiology: list[RawRadiologyInformation] = Field(
        default_factory=list
    )

    procedures: list[RawProcedureInformation] = Field(
        default_factory=list
    )



class MedicalSource(BaseModel):
    document_id: int
    document_type: str | None = None
    original_filename: str | None = None



class MedicalEventDetails(BaseModel):
    diagnosis: DiagnosisInformation | None = None
    medication: MedicationInformation | None = None
    lab_result: LabResultInformation | None = None
    vital_signs: VitalSignsInformation | None = None
    medical_history: MedicalHistoryInformation | None = None
    allergy: AllergyInformation | None = None
    symptom: SymptomInformation | None = None
    radiology: RadiologyInformation | None = None
    procedure: ProcedureInformation | None = None


class MedicalEventBase(BaseModel):
    event_id: str

    event_type: Literal[
        "diagnosis",
        "medication",
        "lab_result",
        "vital_signs",
        "allergy",
        "symptom",
        "radiology",
        "procedure",
        "medical_history"
    ]

    event_date: DateType | None = None

    title: str
    summary: str

    clinical_significance: str | None = None

    priority: Literal[
        "critical",
        "high",
        "moderate",
        "low",
        "informational",
        "unknown"
    ] = "unknown"
    abnormality_status: Literal[
    "abnormal",
    "normal",
    "not_applicable",
    "unknown"
    ] = "unknown"
    details: MedicalEventDetails = Field(
        default_factory=MedicalEventDetails
    )

    sources: list[MedicalSource] = Field(min_length=1)




class MedicalHistoryResponse(BaseModel):

    patient_information: PatientInformation

    critical_findings: list[MedicalEventBase] = Field(
        default_factory=list
    )

    other_findings: list[MedicalEventBase] = Field(
        default_factory=list
    )

    medical_events: list[MedicalEventBase] = Field(
        default_factory=list
    )

    data_quality_notes: list[str] = Field(
        default_factory=list
    )

    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
