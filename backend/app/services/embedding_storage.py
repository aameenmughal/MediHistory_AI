from sqlalchemy import text
from app.database import engine

import json

from sqlalchemy import text
from app.database import engine


def store_embedding(
    patient_id: int,
    document_id: int,
    content: str,
    embedding: list[float],
    metadata: dict | None = None
):
    if len(embedding) != 768:
        raise ValueError("Embedding must contain exactly 768 dimensions")

    vector_string = "[" + ",".join(
        str(float(value)) for value in embedding
    ) + "]"

    metadata_json = json.dumps(metadata or {})

    query = text("""
        INSERT INTO medical_embeddings (
            patient_id,
            document_id,
            content,
            embedding,
            metadata
        )
        VALUES (
            :patient_id,
            :document_id,
            :content,
            CAST(:embedding AS vector(768)),
            CAST(:metadata AS jsonb)
        )
        RETURNING id
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {
                "patient_id": patient_id,
                "document_id": document_id,
                "content": content,
                "embedding": vector_string,
                "metadata": metadata_json
            }
        )

        return result.scalar_one()
