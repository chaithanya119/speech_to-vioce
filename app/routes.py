from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Transcription
from .schemas import (
    TranscriptionCreate,
    TranscriptionList,
    TranscriptionOut,
    TranscriptionUpdate,
)

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/transcriptions", response_model=TranscriptionList)
def list_transcriptions(
    search: Optional[str] = None,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Transcription)
    count_stmt = select(func.count()).select_from(Transcription)
    if search:
        cond = Transcription.text.ilike(f"%{search}%")
        stmt, count_stmt = stmt.where(cond), count_stmt.where(cond)
    total = db.scalar(count_stmt) or 0
    items = db.scalars(
        stmt.order_by(Transcription.created_at.desc(), Transcription.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return {"items": items, "total": total}


@router.post("/transcriptions", response_model=TranscriptionOut, status_code=201)
def create_transcription(payload: TranscriptionCreate, db: Session = Depends(get_db)):
    row = Transcription(**payload.model_dump(), source="manual")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/transcriptions/{item_id}", response_model=TranscriptionOut)
def get_transcription(item_id: int, db: Session = Depends(get_db)):
    row = db.get(Transcription, item_id)
    if not row:
        raise HTTPException(404, "Transcription not found")
    return row


@router.put("/transcriptions/{item_id}", response_model=TranscriptionOut)
def update_transcription(
    item_id: int, payload: TranscriptionUpdate, db: Session = Depends(get_db)
):
    row = db.get(Transcription, item_id)
    if not row:
        raise HTTPException(404, "Transcription not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/transcriptions/{item_id}", status_code=204)
def delete_transcription(item_id: int, db: Session = Depends(get_db)):
    row = db.get(Transcription, item_id)
    if not row:
        raise HTTPException(404, "Transcription not found")
    db.delete(row)
    db.commit()
