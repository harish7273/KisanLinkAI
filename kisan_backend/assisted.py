"""Authorised officer intake for callers or in-person visitors.
An intake is a request, not an identity, account approval, order or payment.
"""
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from .auth import require_staff_roles, normalize_phone
from .database import db_session
from .config import DATA_MODE
from .state_machine import record_audit_log

router=APIRouter(prefix="/api/v1/admin/assisted",tags=["Assisted access"])
staff_access=require_staff_roles(["super_admin","ops_manager","support_agent","field_officer","ai_review"])

def ensure_table(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS assisted_requests (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
        role TEXT NOT NULL, purpose TEXT NOT NULL, channel TEXT NOT NULL,
        district TEXT NOT NULL, notes TEXT NOT NULL, status TEXT NOT NULL,
        data_mode TEXT NOT NULL, officer_id TEXT NOT NULL, created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL)""")

class Intake(BaseModel):
    name: str = Field(min_length=2,max_length=100)
    phone: str = Field(min_length=10,max_length=15)
    role: Literal["farmer","buyer","delivery_partner"]
    purpose: Literal["registration","listing","buying","delivery","account_help"]
    channel: Literal["call","in_person"]
    district: str = Field(min_length=2,max_length=100)
    notes: str = Field(default="",max_length=400)
    consent: bool

@router.get("")
def list_assisted(staff=Depends(staff_access)):
    with db_session() as conn:
        ensure_table(conn)
        return [dict(r) for r in conn.execute(
            "SELECT * FROM assisted_requests WHERE data_mode=? ORDER BY created_at DESC LIMIT 150",
            (DATA_MODE,)).fetchall()]

@router.post("")
def create_assisted(req:Intake,staff=Depends(staff_access)):
    if not req.consent:
        raise HTTPException(400,"Record the participant's consent first.")
    phone=normalize_phone(req.phone)
    if len(phone)!=13 or not phone.startswith("+91") or not phone[1:].isdigit():
        raise HTTPException(400,"Enter a valid ten-digit contact number.")
    name,district=req.name.strip(),req.district.strip()
    if len(name)<2 or len(district)<2:
        raise HTTPException(400,"Name and district are required.")
    now=datetime.now(timezone.utc).isoformat()
    ident="assisted_"+uuid4().hex[:14]
    with db_session() as conn:
        ensure_table(conn)
        conn.execute("""INSERT INTO assisted_requests VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
         (ident,name,phone,req.role,req.purpose,req.channel,district,req.notes.strip(),
         "OPEN",DATA_MODE,staff["user_id"],now,now))
        record_audit_log(conn.cursor(),"ASSISTED_REQUEST_CREATED",staff["user_id"],"staff",f"assisted/{ident}","Consent recorded; staff follow-up required")
    return {"id":ident,"status":"OPEN"}

class StatusUpdate(BaseModel):
    status: Literal["IN_PROGRESS","RESOLVED","OPEN"]

@router.patch("/{request_id}")
def update_assisted(request_id:str, req:StatusUpdate, staff=Depends(staff_access)):
    with db_session() as conn:
        ensure_table(conn)
        row=conn.execute("SELECT id FROM assisted_requests WHERE id=? AND data_mode=?",(request_id,DATA_MODE)).fetchone()
        if not row: raise HTTPException(404,"Assisted request not found.")
        conn.execute("UPDATE assisted_requests SET status=?,updated_at=? WHERE id=?",(req.status,datetime.now(timezone.utc).isoformat(),request_id))
        record_audit_log(conn.cursor(),"ASSISTED_REQUEST_UPDATED",staff["user_id"],"staff",f"assisted/{request_id}",req.status)
    return {"id":request_id,"status":req.status}

