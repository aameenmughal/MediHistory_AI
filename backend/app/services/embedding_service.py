import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from app.model import MedicalDocument, MedicalEmbedding, MedicalEmbeddingSource

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EMBEDDING_CATEGORIES = (
    "medications",
    "diagnoses",
    "allergies",
    "symptoms",
    "vital_signs",
    "lab_results",
    "radiology",
    "procedures",
    "medical_history",
)


def generate_embedding(
    text: str,
    task_type: str = "RETRIEVAL_DOCUMENT",
) -> list[float]:
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=768,
        ),
    )
    return response.embeddings[0].values


def build_document_chunks(document: MedicalDocument) -> list[dict]:
    """Convert a MedicalDocument's normalized_data JSON into embeddable text chunks."""
    data = document.normalized_data or {}
    if not isinstance(data, dict):
        return []

    doc_meta = data.get("document") or {}
    doc_date = doc_meta.get("document_date")
    provider = doc_meta.get("healthcare_provider")
    header_parts = [
        f"Document ID: {document.id}",
        f"Type: {document.document_type}",
        f"File: {document.original_filename}",
    ]
    if doc_date:
        header_parts.append(f"Date: {doc_date}")
    if provider:
        header_parts.append(f"Provider: {provider}")
    header = " | ".join(header_parts)

    chunks = []
    for category in EMBEDDING_CATEGORIES:
        items = data.get(category) or []
        if not isinstance(items, list):
            continue
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            fields = ", ".join(
                f"{k}: {v}" for k, v in item.items() if v is not None and v != ""
            )
            if not fields:
                continue
            chunks.append(
                {
                    "event_id": f"doc-{document.id}-{category}-{idx}",
                    "content": f"{header} | Category: {category} | {fields}",
                    "metadata": {
                        "document_id": document.id,
                        "document_type": document.document_type,
                        "original_filename": document.original_filename,
                        "document_date": doc_date,
                        "category": category,
                    },
                }
            )

    if not chunks and data:
        chunks.append(
            {
                "event_id": f"doc-{document.id}-summary",
                "content": f"{header} | Data: {json.dumps(data, ensure_ascii=False, default=str)}",
                "metadata": {
                    "document_id": document.id,
                    "document_type": document.document_type,
                    "original_filename": document.original_filename,
                    "document_date": doc_date,
                    "category": "summary",
                },
            }
        )

    return chunks


def store_document_embeddings(document: MedicalDocument, db: Session) -> int:
    """Generate and persist pgvector embeddings for a single MedicalDocument."""
    if not document.normalized_data:
        return 0

    existing_ids = [
        row[0]
        for row in db.query(MedicalEmbedding.id)
        .filter(MedicalEmbedding.document_id == document.id)
        .all()
    ]
    if existing_ids:
        db.query(MedicalEmbeddingSource).filter(
            MedicalEmbeddingSource.embedding_id.in_(existing_ids)
        ).delete(synchronize_session=False)
        db.query(MedicalEmbedding).filter(
            MedicalEmbedding.id.in_(existing_ids)
        ).delete(synchronize_session=False)

    chunks = build_document_chunks(document)
    for chunk in chunks:
        vector = generate_embedding(chunk["content"], task_type="RETRIEVAL_DOCUMENT")
        emb = MedicalEmbedding(
            patient_id=document.patient_id,
            document_id=document.id,
            event_id=chunk["event_id"],
            content=chunk["content"],
            embedding=vector,
            metadata_=chunk["metadata"],
        )
        db.add(emb)
        db.flush()
        db.add(
            MedicalEmbeddingSource(
                embedding_id=emb.id,
                document_id=document.id,
            )
        )

    db.commit()
    return len(chunks)


def sync_patient_embeddings(patient_id: int, db: Session) -> int:
    """Embed all completed MedicalDocuments for a patient that don't have embeddings yet."""
    docs = (
        db.query(MedicalDocument)
        .filter(
            MedicalDocument.patient_id == patient_id,
            MedicalDocument.extraction_status == "completed",
            MedicalDocument.normalized_data.isnot(None),
        )
        .all()
    )
    total = 0
    for doc in docs:
        has_emb = (
            db.query(MedicalEmbedding.id)
            .filter(MedicalEmbedding.document_id == doc.id)
            .first()
        )
        if not has_emb:
            total += store_document_embeddings(doc, db)
    return total


def semantic_search_patient_embeddings(
    patient_id: int,
    query: str,
    db: Session,
    top_k: int = 8,
) -> list[MedicalEmbedding]:
    """Return the top_k most relevant MedicalEmbedding rows for a patient."""
    query_vector = generate_embedding(query, task_type="RETRIEVAL_QUERY")
    return (
        db.query(MedicalEmbedding)
        .filter(MedicalEmbedding.patient_id == patient_id)
        .order_by(MedicalEmbedding.embedding.cosine_distance(query_vector))
        .limit(top_k)
        .all()
    )