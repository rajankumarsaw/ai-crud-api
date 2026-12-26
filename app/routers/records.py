"""CRUD endpoints for records."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/records", tags=["records"])


@router.get("", response_model=list[schemas.RecordOut], summary="List records")
def list_records(
    skip: int = Query(0, ge=0, description="How many records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    return crud.list_records(db, skip=skip, limit=limit)


@router.post("", response_model=schemas.RecordOut, status_code=status.HTTP_201_CREATED, summary="Create a record")
def create_record(payload: schemas.RecordCreate, db: Session = Depends(get_db)):
    return crud.create_record(db, title=payload.title, content=payload.content)


@router.get("/{record_id}", response_model=schemas.RecordOut, summary="Get one record")
def get_record(record_id: int, db: Session = Depends(get_db)):
    record = crud.get_record(db, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Record {record_id} not found")
    return record


@router.put("/{record_id}", response_model=schemas.RecordOut, summary="Update a record")
def update_record(record_id: int, payload: schemas.RecordUpdate, db: Session = Depends(get_db)):
    record = crud.get_record(db, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Record {record_id} not found")
    return crud.update_record(db, record, title=payload.title, content=payload.content)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a record")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    record = crud.get_record(db, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Record {record_id} not found")
    crud.delete_record(db, record)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
