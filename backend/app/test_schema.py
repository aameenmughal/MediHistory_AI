
from app.schemas import (
    UniversalMedicalDocument,
    DocumentInformation,
    PatientInformation,
    MedicationInformation,
    DiagnosisInformation
)

medical_data = {
    "document": {
        "document_type": "Prescription",
        "document_title": "General Prescription",
        "document_date": "2026-12-08",
        "healthcare_provider": "ABC Hospital"
    },

    "patient": {
        "patient_name": "Rahul Sharma",
        "age": 35,
        "gender": "Male"
    },

    "medications": [
        {
            "medicine_name": "Paracetamol",
            "strength": "500 mg",
            "dosage": "1 tablet",
            "frequency": "Twice daily",
            "duration": "3 days"
        },
        {
            "medicine_name": "Cetirizine",
            "strength": "10 mg",
            "dosage": "1 tablet",
            "frequency": "Once daily",
            "duration": "5 days"
        }
    ],

    "diagnoses": [
        {
            "diagnosis_name": "Viral Fever",
            "status": "Suspected"
        }
    ]
}

medical_document = UniversalMedicalDocument(**medical_data)

print(medical_document.model_dump_json(indent=4))
