from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import InferenceLogIn, InferenceLogOut
from app.services.inference_logger import store_inference_log

router = APIRouter(prefix="/api/ingest", tags=["ingestion"])


@router.post("/inference-log", response_model=InferenceLogOut, status_code=status.HTTP_201_CREATED)
def ingest_inference_log(payload: InferenceLogIn, db: Session = Depends(get_db)):
    return store_inference_log(db, payload)
