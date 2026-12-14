
from google import genai
from google.genai import types
from dotenv import load_dotenv
import os
from app.schemas import RawUniversalMedicalDocument,UniversalMedicalDocument
from app.services.gemini_client import generate_content_with_fallback

load_dotenv()


def universal_extractor(filepath)-> RawUniversalMedicalDocument:
    api_key=os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    # Initialize Gemini client
    client = genai.Client(
        api_key=api_key
    )

    # Upload medical document
    uploaded_document = client.files.upload(
        file=filepath
    )

    # Universal medical extraction instructions
    extraction_prompt = """
You are a medical-document extraction system.

Read the uploaded document carefully. Extract only information that is
explicitly present in the document. Do not provide medical advice, make a
diagnosis, recommend treatment, infer missing values, or silently correct
medical text.

Look for a date printed or handwritten beside labels such as Date,
Prescription Date, Consultation Date, or Visit Date.

Store this value in document.document_date.

Do not confuse it with date_of_birth, laboratory test dates,
medication dates, or follow-up dates.

Follow the supplied response schema exactly.

For every individual field, return an ExtractedField object containing:

- value
- status
- original_text

Allowed status values:

- extracted: clearly readable and explicitly documented
- not_found: not present in the document
- unreadable: present but cannot be read reliably
- uncertain: partially readable or ambiguous

For a missing field, use:

value: null
status: "not_found"
original_text: null

Use only these top-level keys:

- document
- patient
- medical_history
- medications
- diagnoses
- allergies
- symptoms
- vital_signs
- lab_results
- radiology
- procedures

Never use other top-level keys, including:

- document_identification
- patient_information
- laboratory_investigations
- symptoms_and_clinical_findings
- treatment_and_recommendations
- document_chronology
- uncertainty_and_data_quality

document and patient must always be objects.

medical_history, medications, diagnoses, allergies, symptoms,
vital_signs, lab_results, radiology, and procedures must always be arrays.
Use an empty array when there are no entries.

DOCUMENT

Extract:

- document_type
- document_title
- document_date
- healthcare_provider

PATIENT

Extract:

- patient_name
- age
- date_of_birth
- gender
- patient_id
- contact_information
- blood_group

Never confuse the patient with a doctor, relative, hospital staff member,
or another person named in the document.

MEDICAL HISTORY

For each documented history entry, extract:

- condition_name
- history_type
- date
- status
- notes

MEDICATIONS

For every medication, extract:

- medicine_name
- generic_name
- strength
- dosage
- dosage_form
- frequency
- duration
- timing
- instructions
- quantity
- refills
- is_prn
- prn_reason
- prescribed_by
- notes
- medication_status
- original_prescription_notation

Preserve original prescription abbreviations exactly, including OD, BD, TDS,
SOS, PRN, and 1-0-1.

Do not guess unclear medicine names, strengths, doses, or frequencies.

DIAGNOSES

For every documented diagnosis, extract:

- diagnosis_name
- diagnosis_code
- diagnosis_date
- status
- description
- notes

Do not create diagnoses that are not documented.

ALLERGIES

For every documented allergy, extract:

- allergen
- allergy_type
- allergy_status
- reaction
- severity
- notes

Do not interpret absent allergy information as “no allergies.”

SYMPTOMS

For every documented symptom or clinical complaint, extract:

- symptom_name
- description
- onset_date
- duration
- severity
- notes

Do not convert symptoms into diagnoses.

VITAL SIGNS

For every set of vital signs, extract:

- blood_pressure
- heart_rate
- temperature
- respiratory_rate
- oxygen_saturation
- weight
- height
- bmi
- recorded_at
- notes

Preserve original units and values.

LAB RESULTS

For every laboratory result, extract:

- test_name
- result
- unit
- reference_range
- status
- test_date
- notes

Preserve original units, reference ranges, and values.
Do not independently label results as normal or abnormal.

RADIOLOGY

For every radiology entry, extract:

- imaging_type
- body_part
- study_date
- findings
- impression
- recommendations
- notes

PROCEDURES

For every documented procedure, extract:

- procedure_name
- procedure_type
- procedure_date
- body_part
- indication
- findings
- outcome
- performed_by
- healthcare_provider
- notes

Examine every available page of the uploaded document.

Return JSON only. Do not include Markdown, code fences, explanations,
or extra keys outside the supplied response schema.
"""

    # Generate extraction response
    response = generate_content_with_fallback(
        client,
        contents=[
            uploaded_document,
            extraction_prompt
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        ),
    )

    extracted_data = RawUniversalMedicalDocument.model_validate_json(
    response.text
)

    return extracted_data

def normalize_medical_document(
    raw_document: RawUniversalMedicalDocument,
)-> UniversalMedicalDocument:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    client = genai.Client(api_key=api_key)

    normalizer_prompt = """
You are a Medical Data Normalization System.

Convert the supplied raw medical extraction into the required output schema.

Map raw document.document_date to final document.document_date.

When the prescription is clearly from an Indian healthcare provider and
a date is written as DD/MM/YY or DD/MM/YYYY, convert it to YYYY-MM-DD.

Rules:

- Use only information present in the raw extraction.
- Never invent, infer, diagnose, or recommend medical information.
- Use null when a final value cannot be safely determined.
- Convert dates to YYYY-MM-DD only when the date is clear and unambiguous.
- Convert age to an integer only when it is clearly stated.
- Convert refills to an integer only when clearly stated.
- Convert is_prn to true or false only when it is explicit.
- Preserve medication abbreviations such as OD, BD, TDS, SOS, and PRN.
- Do not include fields that are not in the required output schema.
- Return JSON only.
"""
    normalizer_input = f"""
    {normalizer_prompt}

==================================================
RAW DOCUMENT TO NORMALIZE
==================================================

{raw_document.model_dump_json()}
"""
    response = generate_content_with_fallback(
        client,
        contents=normalizer_input,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=UniversalMedicalDocument,
        ),
    )

    return UniversalMedicalDocument.model_validate_json(
    response.text
)

def process_medical_document(
    filepath: str,
) -> UniversalMedicalDocument:

    raw_document = universal_extractor(filepath)

    normalized_document = normalize_medical_document(
        raw_document
    )

    return normalized_document
