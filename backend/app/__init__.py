from app.database import Base
from app.database import engine
from app.model import MedicalEmbedding
Base.metadata.create_all(bind=engine)