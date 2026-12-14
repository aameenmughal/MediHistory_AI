
from sqlalchemy import String, Integer, Date, DateTime,ForeignKey,UniqueConstraint,JSON
from sqlalchemy.orm import Mapped, mapped_column,relationship
from datetime import date, datetime, timezone
from sqlalchemy.sql import func
from app.database import Base

from datetime import datetime

from sqlalchemy import Integer,String,Text,ForeignKey,DateTime,JSON,func

from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector

class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    date_of_birth: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    gender: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    phone_number: Mapped[str] = mapped_column(
        String(15),
        unique=True,
        nullable=False
    )

    blood_group: Mapped[str | None] = mapped_column(
        String(5),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    documents:Mapped[list["MedicalDocument"]] = relationship(
    "MedicalDocument",
    back_populates="patient"
    )


class MedicalDocument(Base):
    __tablename__ = "medical_documents"

    __table_args__ = (
        UniqueConstraint(
            "patient_id",
            "sha256_hash",
            name="unique_patient_document"
        ),
        )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.id"),
        nullable=False
    )

    # Original filename uploaded by the patient
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Unique filename generated using UUID
    stored_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    sha256_hash:Mapped[str]=mapped_column(
        String(64),
        nullable=False
    )

    # Actual location of the file
    file_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    document_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    normalized_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    
    extraction_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="pending",
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    patient: Mapped["Patient"] = relationship(
        "Patient",
        back_populates="documents"
    )

   
class MedicalEmbedding(Base):
    __tablename__ = "medical_embeddings"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.id"),
        nullable=False,
        index=True
    )

    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("medical_documents.id"),
        nullable=False,
        index=True
    )

    event_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    embedding: Mapped[list[float]] = mapped_column(
        Vector(768),
        nullable=False
    )

    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        nullable=False,
        default=dict
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class MedicalEmbeddingSource(Base):

    __tablename__ = "medical_embedding_sources"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    embedding_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("medical_embeddings.id"),
        nullable=False,
        index=True
    )

    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("medical_documents.id"),
        nullable=False,
        index=True
    )