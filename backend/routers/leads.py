import re
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import ReturnDocument

from database import db
from routers.auth import get_current_user
from schemas.lead import LeadCreate, LeadUpdate, LeadResponse

router = APIRouter(prefix="/leads", tags=["Leads"])


def to_object_id(lead_id: str) -> ObjectId:
    try:
        return ObjectId(lead_id)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=400, detail="Invalid lead id")


def serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(data: LeadCreate, current_user=Depends(get_current_user)):
    doc = data.model_dump()
    doc["owner_id"] = str(current_user["id"])
    doc["created_at"] = datetime.now(timezone.utc)
    result = await db.leads.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize(doc)


@router.get("")
async def list_leads(
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    current_user=Depends(get_current_user),
):
    query = {"owner_id": str(current_user["id"])}
    if status_filter:
        query["status"] = status_filter
    if search:
        pattern = {"$regex": re.escape(search), "$options": "i"}
        query["$or"] = [{"name": pattern}, {"company": pattern}]

    total = await db.leads.count_documents(query)
    cursor = db.leads.find(query).sort("created_at", -1).skip(skip).limit(limit)
    items = [serialize(d) async for d in cursor]
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(lead_id: str, current_user=Depends(get_current_user)):
    doc = await db.leads.find_one(
        {"_id": to_object_id(lead_id), "owner_id": str(current_user["id"])}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Lead not found")
    return serialize(doc)


@router.put("/{lead_id}", response_model=LeadResponse)
async def update_lead(lead_id: str, data: LeadUpdate, current_user=Depends(get_current_user)):
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update")
    changes["updated_at"] = datetime.now(timezone.utc)

    doc = await db.leads.find_one_and_update(
        {"_id": to_object_id(lead_id), "owner_id": str(current_user["id"])},
        {"$set": changes},
        return_document=ReturnDocument.AFTER,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Lead not found")
    return serialize(doc)


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(lead_id: str, current_user=Depends(get_current_user)):
    result = await db.leads.delete_one(
        {"_id": to_object_id(lead_id), "owner_id": str(current_user["id"])}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
