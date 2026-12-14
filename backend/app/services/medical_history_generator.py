import json
import os
import re
from datetime import date
from typing import Any

import logging
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from app.model import MedicalDocument
from app.schemas import MedicalHistoryResponse
from app.services.gemini_client import generate_content_with_fallback
from pydantic import ValidationError

load_dotenv()


# Maps each event type to the matching MedicalEventDetails field.
EXPECTED_DETAILS = {
    "diagnosis": "diagnosis",
    "medication": "medication",
    "lab_result": "lab_result",
    "vital_signs": "vital_signs",
    "allergy": "allergy",
    "symptom": "symptom",
    "radiology": "radiology",
    "procedure": "procedure",
    "medical_history": "medical_history",
}

# Maps extracted-document categories to the identifier field used for
# the completeness audit.
CATEGORY_MAPPING = {
    "medications": ("medication", "medicine_name"),
    "diagnoses": ("diagnosis", "diagnosis_name"),
    "allergies": ("allergy", "allergen"),
    "symptoms": ("symptom", "symptom_name"),
    "lab_results": ("lab_result", "test_name"),
    "vital_signs": ("vital_signs", None),
    "radiology": ("radiology", "imaging_type"),
    "procedures": ("procedure", "procedure_name"),
    "medical_history": ("medical_history", "condition_name"),
}


def get_patient_medical_records(patient_id: int, db: Session) -> list[dict]:
    """Return successfully extracted documents belonging to one patient."""

    documents = (
        db.query(MedicalDocument)
        .filter(
            MedicalDocument.patient_id == patient_id,
            MedicalDocument.extraction_status == "completed",
            MedicalDocument.normalized_data.isnot(None),
        )
        .order_by(MedicalDocument.uploaded_at.asc())
        .all()
    )

    if not documents:
        raise ValueError("No processed medical documents found for this patient")

    medical_records = []

    for document in documents:
        if not document.normalized_data:
            continue

        medical_records.append(
            {
                "document_id": document.id,
                "document_type": document.document_type,
                "original_filename": document.original_filename,
                "uploaded_at": (
                    document.uploaded_at.isoformat()
                    if document.uploaded_at
                    else None
                ),
                "normalized_data": document.normalized_data,
            }
        )

    if not medical_records:
        raise ValueError("No usable extracted medical records found for this patient")

    return medical_records


def analyze_medical_history(medical_records: list[dict]) -> MedicalHistoryResponse:
    """Generate, validate, and completeness-audit the prescribing-focused summary."""

    if not medical_records:
        raise ValueError("No medical records were supplied for analysis")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    client = genai.Client(api_key=api_key)

    analysis_prompt = """
You are a medical-record organization system preparing a concise,
prescribing-focused briefing for a doctor.

Use ONLY the supplied extracted records. Do not diagnose, prescribe, infer
missing facts, or treat missing information as normal.

Include only documented abnormalities, clinically significant conditions,
allergies/adverse reactions, medication information, and other information
that could affect medication selection, dosage, contraindications, or
prescribing safety. Do not produce a complete routine medical history.

Important rules:
- Preserve documented names, values, units, reference ranges, dates, doses,
  frequencies, reactions, and uncertainty.
- Do not infer that a historical prescription is a current medication.
- Do not infer an allergy-free status from missing allergy information.
- Do not label a laboratory value abnormal unless the source includes an
  abnormal flag or a reference range that supports that classification.
- Keep priority and abnormality_status independent.
- Use priority "critical" only when the supplied record explicitly supports
  critical clinical importance. An abnormal result is not automatically
  critical.
- Use only the permitted priority values:
  critical, high, moderate, low, informational, unknown.
- Use only the permitted abnormality_status values:
  abnormal, normal, not_applicable, unknown.
- Distinguish confirmed diagnoses, suspected conditions, and symptoms.
- Do not assume a historical condition has resolved unless the records say so.
- Merge only clearly identical clinical events. Never merge separate lab
  measurements or separate prescriptions. Preserve conflicts and all
  relevant source document references.
- Every event must have at least one source reference. Each source
  document_id must exactly match an ID in the supplied records.
- Reuse the same event_id when the same event appears in medical_events and
  one finding section.
- medical_events must contain every selected relevant event.
- critical_findings must contain only events whose priority is "critical".
- other_findings must contain all remaining selected events; do not put a
  critical event there.
- Every event in medical_events must appear in exactly one of the two finding
  sections, with identical event content and sources.
- Sort dated medical_events newest to oldest. Put undated events last.
- Do not use uploaded_at as the event date.
- Include only supported patient information. Use null for unavailable values.
- Put important conflicts, missing data, and uncertainty affecting
  prescribing safety in data_quality_notes.
- Do not add treatment recommendations.
- Return JSON strictly conforming to the supplied MedicalHistoryResponse
  schema. Do not add properties.
"""

    medical_data = json.dumps(
        medical_records,
        ensure_ascii=False,
        default=str,
    )

    schema_json = json.dumps(MedicalHistoryResponse.model_json_schema(), indent=2)

    try:
        response = generate_content_with_fallback(
            client,
            contents=[
                analysis_prompt,
                f"JSON Schema:\n{schema_json}",
                medical_data,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
    except Exception as error:
        raise RuntimeError("Gemini medical-history generation failed") from error

    if not response.text:
        raise ValueError("Gemini returned an empty medical-history response")

    


    try:
        history = MedicalHistoryResponse.model_validate_json(
        response.text
    )

    except ValidationError as error:
        print("\n--- MEDICAL HISTORY VALIDATION ERRORS ---")

        for issue in error.errors(include_input=False):
            print(
            f"Field: {issue['loc']}\n"
            f"Error: {issue['msg']}\n"
            f"Type: {issue['type']}\n"
        )

        raise ValueError(
        "Gemini returned JSON that does not match MedicalHistoryResponse"
    ) from error

    validate_medical_history(history, medical_records)

    completeness_warnings = audit_medical_completeness(history, medical_records)

    for warning in completeness_warnings:
        message = (
            "Completeness review required: "
            f"{warning['missing_item']} from document "
            f"{warning['document_id']}. "
            f"Category: {warning['category']}. "
            f"Reason: {warning['reason']}."
        )
        if message not in history.data_quality_notes:
            history.data_quality_notes.append(message)

    return history




logger = logging.getLogger(__name__)


def validate_medical_history(
    history: MedicalHistoryResponse,
    medical_records: list[dict],
) -> MedicalHistoryResponse:
    """
    Automatically repair structural validation issues.
    Does not invent medical information.
    """

    warnings = []

    valid_documents = {
        record["document_id"]: record
        for record in medical_records
    }

    if not valid_documents:
        logger.warning("No source documents available.")
        return history.model_copy(
            update={
                "medical_events": [],
                "critical_findings": [],
                "other_findings": [],
            }
        )

    valid_events = []
    seen_event_ids = set()

    # STEP 1: Validate and repair individual events
    for event in history.medical_events:

        # Remove duplicate events
        if event.event_id in seen_event_ids:
            warnings.append(
                f"Duplicate event removed: {event.event_id}"
            )
            continue

        seen_event_ids.add(event.event_id)

        # Validate event type
        if event.event_type not in EXPECTED_DETAILS:
            warnings.append(
                f"Unsupported event type: {event.event_type}"
            )
            continue

        # Validate event details
        expected_field = EXPECTED_DETAILS[event.event_type]

        expected_detail = getattr(
            event.details,
            expected_field,
            None,
        )

        if expected_detail is None:
            warnings.append(
                f"Missing {expected_field} in event {event.event_id}"
            )
            continue

        # STEP 2: Validate source documents
        valid_sources = []
        seen_source_ids = set()

        for source in event.sources:

            document_id = source.document_id

            if document_id not in valid_documents:
                warnings.append(
                    f"Unknown document reference removed: {document_id}"
                )
                continue

            if document_id in seen_source_ids:
                warnings.append(
                    f"Duplicate source removed: {document_id}"
                )
                continue

            seen_source_ids.add(document_id)

            source_record = valid_documents[document_id]

            # Correct document metadata using database records
            corrected_source = source.model_copy(
                update={
                    "document_type": source_record["document_type"],
                    "original_filename": source_record["original_filename"],
                }
            )

            valid_sources.append(corrected_source)

        # Events without traceable sources cannot be trusted
        if not valid_sources:
            warnings.append(
                f"Event removed because it has no valid sources: "
                f"{event.event_id}"
            )
            continue

        # Update event with corrected sources
        corrected_event = event.model_copy(
            update={
                "sources": valid_sources
            }
        )

        valid_events.append(corrected_event)

    # STEP 3: Sort events newest to oldest
    valid_events.sort(
        key=lambda event: (
            event.event_date is not None,
            event.event_date
        ),
        reverse=True,
    )

    # STEP 4: Automatically rebuild finding sections
    # This guarantees consistency with medical_events.

    critical_findings = []
    other_findings = []

    for event in valid_events:

        if event.priority == "critical":
            critical_findings.append(event)
        else:
            other_findings.append(event)

    # STEP 5: Generate corrected history
    corrected_history = history.model_copy(
        update={
            "medical_events": valid_events,
            "critical_findings": critical_findings,
            "other_findings": other_findings,
        }
    )

    if warnings:
        logger.warning(
            "Medical history validation corrections: %s",
            warnings,
        )

    return corrected_history


def normalize_text(value: Any) -> str:
    """Normalize text for conservative identifier matching."""

    if value is None:
        return ""

    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def _to_plain_dict(value: Any) -> dict:
    """Convert extracted data to a dictionary without changing its content."""

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as error:
            raise ValueError("A document contains invalid normalized_data JSON") from error

    if not isinstance(value, dict):
        raise ValueError("A document's normalized_data must be a JSON object")

    return value


def _event_text(event) -> str:
    """Build searchable text from the event's authored fields and details."""

    payload = {
        "title": event.title,
        "summary": event.summary,
        "clinical_significance": event.clinical_significance,
        "details": event.details.model_dump(mode="json"),
    }
    return normalize_text(json.dumps(payload, ensure_ascii=False, default=str))


def audit_medical_completeness(
    history: MedicalHistoryResponse,
    medical_records: list[dict],
) -> list[dict]:
    """
    Identify extracted items not clearly represented in an event linked
    to the same source document.

    This is a warning-based audit, not proof of clinical completeness.
    """

    missing_findings = []

    for record in medical_records:
        document_id = record["document_id"]
        normalized_data = _to_plain_dict(record["normalized_data"])

        for category, (event_type, identifier_field) in CATEGORY_MAPPING.items():
            source_items = normalized_data.get(category, [])

            if not isinstance(source_items, list):
                missing_findings.append(
                    {
                        "document_id": document_id,
                        "category": category,
                        "missing_item": category,
                        "reason": "Extracted category is not a list; manual review required",
                    }
                )
                continue

            for index, item in enumerate(source_items):
                if hasattr(item, "model_dump"):
                    item = item.model_dump(mode="json")

                if not isinstance(item, dict):
                    missing_findings.append(
                        {
                            "document_id": document_id,
                            "category": category,
                            "missing_item": f"{category} item {index + 1}",
                            "reason": "Extracted item has an unexpected structure",
                        }
                    )
                    continue

                if identifier_field is None:
                    # Vital signs have several possible identifiers. Compare
                    # their documented values against the linked event details.
                    identifiers = [
                        value for key, value in item.items()
                        if key not in {"notes"} and value not in (None, "")
                    ]
                    identifier = ", ".join(str(value) for value in identifiers)
                else:
                    identifier = item.get(identifier_field)

                if not identifier:
                    continue

                normalized_identifier = normalize_text(identifier)
                if not normalized_identifier:
                    continue

                found = False

                for event in history.medical_events:
                    if event.event_type != event_type:
                        continue

                    source_ids = {
                        source.document_id for source in event.sources
                    }
                    if document_id not in source_ids:
                        continue

                    event_content = _event_text(event)

                    # Require a meaningful identifier length to avoid treating
                    # very short strings as reliable matches.
                    if (
                        len(normalized_identifier) >= 3
                        and normalized_identifier in event_content
                    ):
                        found = True
                        break

                if not found:
                    missing_findings.append(
                        {
                            "document_id": document_id,
                            "category": category,
                            "missing_item": str(identifier),
                            "reason": (
                                "Extracted item was not clearly identified in "
                                "the generated event linked to this document"
                            ),
                        }
                    )

    return missing_findings
