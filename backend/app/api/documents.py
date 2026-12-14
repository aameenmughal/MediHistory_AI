import hashlib
from io import BytesIO
import logging
import os
from datetime import date
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from google import genai
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.model import MedicalDocument, MedicalEmbedding, MedicalEmbeddingSource, Patient
from app.schemas import MedicalDocumentResponse
from app.services.document_processor import process_medical_document
from app.services.gemini_client import generate_content_with_fallback
from app.services.embedding_service import (
    semantic_search_patient_embeddings,
    store_document_embeddings,
    sync_patient_embeddings,
)
from app.services.medical_history_generator import (
    get_patient_medical_records,
    analyze_medical_history
)


router = APIRouter(tags=["Medical Documents"])
logger = logging.getLogger(__name__)

UPLOAD_DIR = (
    Path(__file__).resolve().parents[2]
    / "storage"
    / "uploads"
)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png"]
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/patients/{patient_id}/documents")
async def upload_document(
    patient_id: int,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(
        Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format",
        )

    contents = await file.read(MAX_FILE_SIZE + 1)

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty file",
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File exceeds 10 MB limit",
        )

    sha256_hash = hashlib.sha256(contents).hexdigest()

    existing_document = db.query(MedicalDocument).filter(
        MedicalDocument.patient_id == patient_id,
        MedicalDocument.sha256_hash == sha256_hash,
    ).first()

    if existing_document:
        raise HTTPException(
            status_code=409,
            detail="This document has already been uploaded",
        )

    unique_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / unique_filename

    try:
        file_path.write_bytes(contents)
    except OSError:
        raise HTTPException(
            status_code=500,
            detail="Could not save the uploaded file",
        )

    try:
        new_document = MedicalDocument(
            patient_id=patient_id,
            original_filename=file.filename or unique_filename,
            stored_filename=unique_filename,
            sha256_hash=sha256_hash,
            file_path=str(file_path),
            document_type=document_type,
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        try:
            store_document_embeddings(new_document, db)
        except Exception:
            logger.exception(
                "Failed to store embeddings for document_id=%s",
                new_document.id,
            )

    except IntegrityError:
        db.rollback()
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=409,
            detail="This document has already been uploaded",
        )

    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Document database operation failed",
        )

    try:
        normalized_document = await run_in_threadpool(
            process_medical_document,
            str(file_path),
        )

        new_document.normalized_data = normalized_document.model_dump(
            mode="json"
        )
        new_document.extraction_status = "completed"

        db.commit()
        db.refresh(new_document)

        try:
            store_document_embeddings(new_document, db)
        except Exception:
            logger.exception(
                "Failed to store embeddings for document_id=%s",
                new_document.id,
            )

    except Exception as error:
        db.rollback()

        failed_document = db.get(
            MedicalDocument,
            new_document.id,
        )

        if failed_document:
            failed_document.extraction_status = "failed"
            db.commit()

        raise HTTPException(
            status_code=500,
            detail=(
                "Document uploaded, but extraction failed: "
                f"{error}"
            ),
        )

    return {
        "message": "Document uploaded and extracted successfully",
        "document_id": new_document.id,
        "patient_id": new_document.patient_id,
        "original_file_name": new_document.original_filename,
        "stored_filename": new_document.stored_filename,
        "document_type": new_document.document_type,
        "extraction_status": new_document.extraction_status,
    }


@router.get(
    "/patients/{patient_id}/documents",
    response_model=list[MedicalDocumentResponse],
)
def get_patient_documents(
    patient_id: int,
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(
        Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    return db.query(MedicalDocument).filter(
        MedicalDocument.patient_id == patient_id
    ).all()


@router.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
):
    document = db.query(MedicalDocument).filter(
        MedicalDocument.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    file_path = Path(document.file_path)

    if file_path.exists():
        file_path.unlink()

    db.delete(document)
    db.commit()

    return {
        "message": "Document deleted successfully",
    }




@router.get("/patients/{patient_id}/medical-history")
def generate_medical_history(patient_id: int,
    db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(
        Patient.id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )
    try:
        medical_records = get_patient_medical_records(
            patient_id, db
        )

        history = analyze_medical_history(medical_records)

        if patient.date_of_birth:
            today = date.today()
            age = (
                today.year
                - patient.date_of_birth.year
                - (
                    (today.month, today.day)
                    < (patient.date_of_birth.month, patient.date_of_birth.day)
                )
            )
        else:
            age = None

        history.patient_information.patient_name = patient.full_name
        history.patient_information.date_of_birth = patient.date_of_birth
        history.patient_information.gender = patient.gender
        history.patient_information.age = age

        return history

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception:
        logger.exception(
            "Medical-history generation failed for patient_id=%s",
            patient_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to generate medical history"
        )


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)


@router.post("/patients/{patient_id}/embeddings/sync")
def sync_embeddings(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    created_count = sync_patient_embeddings(patient_id, db)
    return {
        "patient_id": patient_id,
        "embeddings_created": created_count,
    }


@router.post("/patients/{patient_id}/chat")
def chat_with_patient_records(
    patient_id: int,
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    has_embeddings = (
        db.query(MedicalEmbedding.id)
        .filter(MedicalEmbedding.patient_id == patient_id)
        .first()
    )
    if not has_embeddings:
        sync_patient_embeddings(patient_id, db)

    matches = semantic_search_patient_embeddings(
        patient_id=patient_id,
        query=request.question,
        db=db,
        top_k=8,
    )
    if not matches:
        return {
            "patient_id": patient_id,
            "question": request.question,
            "answer": "No processed medical records were found for this patient.",
            "sources": [],
        }

    patient_info = (
        f"Patient Name: {patient.full_name}\n"
        f"Date of Birth: {patient.date_of_birth}\n"
        f"Gender: {patient.gender}\n"
        f"Blood Group: {patient.blood_group or 'Not recorded'}"
    )
    context = "\n".join(f"- {match.content}" for match in matches)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is not configured")

    client = genai.Client(api_key=api_key)
    prompt = (
        "You are a clinical assistant helping a doctor review a patient's records.\n"
        "Answer the doctor's question using ONLY the patient details and retrieved patient record excerpts below.\n"
        "If the answer is not in the provided information, say so clearly. Do not fabricate facts.\n"
        "Cite the relevant Document IDs when referencing record excerpts.\n\n"
        f"Patient Details:\n{patient_info}\n\n"
        f"Patient Record Excerpts:\n{context}\n\n"
        f"Doctor's Question: {request.question}"
    )

    try:
        response = generate_content_with_fallback(
            client,
            contents=prompt,
        )
    except Exception:
        logger.exception("Chatbot generation failed for patient_id=%s", patient_id)
        raise HTTPException(status_code=500, detail="Failed to generate chatbot response")

    return {
        "patient_id": patient_id,
        "question": request.question,
        "answer": response.text or "",
        "sources": [
            {
                "document_id": m.document_id,
                "event_id": m.event_id,
                "metadata": m.metadata_,
            }
            for m in matches
        ],
    }


@router.delete("/patients/{patient_id}")
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    embedding_ids = [
        row[0]
        for row in db.query(MedicalEmbedding.id)
        .filter(MedicalEmbedding.patient_id == patient_id)
        .all()
    ]
    documents = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.patient_id == patient_id)
        .all()
    )
    document_ids = [doc.id for doc in documents]

    if embedding_ids:
        db.query(MedicalEmbeddingSource).filter(
            MedicalEmbeddingSource.embedding_id.in_(embedding_ids)
        ).delete(synchronize_session=False)
    if document_ids:
        db.query(MedicalEmbeddingSource).filter(
            MedicalEmbeddingSource.document_id.in_(document_ids)
        ).delete(synchronize_session=False)

    db.query(MedicalEmbedding).filter(
        MedicalEmbedding.patient_id == patient_id
    ).delete(synchronize_session=False)

    for doc in documents:
        file_path = Path(doc.file_path)
        if file_path.exists():
            file_path.unlink()

    db.query(MedicalDocument).filter(
        MedicalDocument.patient_id == patient_id
    ).delete(synchronize_session=False)

    db.delete(patient)
    db.commit()

    return {
        "message": "Patient and all related documents and embeddings deleted successfully",
        "patient_id": patient_id,
        "deleted_documents": len(documents),
        "deleted_embeddings": len(embedding_ids),
    }


@router.get("/documents")
def list_all_documents(
    patient_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(MedicalDocument)
    if patient_id is not None:
        query = query.filter(MedicalDocument.patient_id == patient_id)
    documents = query.order_by(MedicalDocument.uploaded_at.desc()).all()
    return [
        {
            "id": doc.id,
            "patient_id": doc.patient_id,
            "original_filename": doc.original_filename,
            "document_type": doc.document_type,
            "extraction_status": doc.extraction_status,
            "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
        }
        for doc in documents
    ]


@router.get("/documents/{document_id}/details")
def get_document_details(
    document_id: int,
    db: Session = Depends(get_db),
):
    document = db.get(MedicalDocument, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return {
        "id": document.id,
        "patient_id": document.patient_id,
        "original_filename": document.original_filename,
        "document_type": document.document_type,
        "extraction_status": document.extraction_status,
        "uploaded_at": document.uploaded_at.isoformat() if document.uploaded_at else None,
        "normalized_data": document.normalized_data,
    }


@router.get("/documents/{document_id}/file")
def get_document_file(document_id: int, db: Session = Depends(get_db)):
    document = db.get(MedicalDocument, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    file_path = Path(document.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Document file not found on disk")

    if Path(document.original_filename).suffix.lower() in {".jpg", ".jpeg", ".png"}:
        with Image.open(file_path) as image:
            if image.format == "TIFF":
                has_alpha = "A" in image.getbands() or "transparency" in image.info
                preview = image.convert("RGBA" if has_alpha else "RGB")
                output = BytesIO()
                preview.save(output, format="PNG")
                return Response(content=output.getvalue(), media_type="image/png")

    return FileResponse(
        path=str(file_path),
        filename=document.original_filename,
        content_disposition_type="inline",
    )


@router.get("/documents/unextracted")
def get_unextracted_documents(
    patient_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(MedicalDocument).filter(
        MedicalDocument.extraction_status != "completed"
    )
    if patient_id is not None:
        query = query.filter(MedicalDocument.patient_id == patient_id)

    documents = query.order_by(MedicalDocument.uploaded_at.desc()).all()
    return [
        {
            "document_id": doc.id,
            "patient_id": doc.patient_id,
            "original_filename": doc.original_filename,
            "document_type": doc.document_type,
            "extraction_status": doc.extraction_status,
            "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
        }
        for doc in documents
    ]


@router.post("/documents/{document_id}/reprocess")
async def reprocess_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(MedicalDocument, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if not Path(document.file_path).exists():
        raise HTTPException(status_code=404, detail="Uploaded file not found on disk")

    try:
        normalized_document = await run_in_threadpool(
            process_medical_document,
            document.file_path,
        )
        document.normalized_data = normalized_document.model_dump(mode="json")
        document.extraction_status = "completed"
        db.commit()
        db.refresh(document)

        try:
            store_document_embeddings(document, db)
        except Exception:
            logger.exception(
                "Failed to store embeddings for document_id=%s",
                document.id,
            )

        return {
            "document_id": document.id,
            "extraction_status": document.extraction_status,
            "normalized_data": document.normalized_data,
        }
    except Exception:
        db.rollback()
        failed_doc = db.get(MedicalDocument, document_id)
        if failed_doc:
            failed_doc.extraction_status = "failed"
            db.commit()
        logger.exception("Reprocessing failed for document_id=%s", document_id)
        raise HTTPException(
            status_code=500,
            detail="Failed to extract data from document",
        )