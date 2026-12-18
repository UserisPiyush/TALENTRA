from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import actor_id, organisation_id, require_any_role
from .models import GigWorkerProfile, GigAvailability, GigRequest, GigApplication, GigAssignment, GigEarningSnapshot
router=APIRouter(prefix="/gig",tags=["Gig Marketplace"])
class WorkerIn(BaseModel): headline:str|None=None; bio:str|None=None; skills:list[str]=[]; hourly_rate:Decimal|None=None; currency:str="INR"
class AvailabilityIn(BaseModel): starts_at:datetime; ends_at:datetime
class GigIn(BaseModel): title:str=Field(min_length=3,max_length=180); description:str; required_skills:list[str]=[]; location:str|None=None; starts_at:datetime; ends_at:datetime; pay_type:str="fixed"; budget:Decimal=Field(gt=0); currency:str="INR"
class ApplyIn(BaseModel): cover_note:str|None=None; proposed_amount:Decimal|None=None
class AssignIn(BaseModel): application_id:int; agreed_amount:Decimal=Field(gt=0)
@router.post("/workers/me")
def upsert_worker(data:WorkerIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    item=db.query(GigWorkerProfile).filter_by(user_account_id=actor_id(user)).first()
    values={"headline":data.headline,"bio":data.bio,"skills":",".join(data.skills),"hourly_rate":data.hourly_rate,"currency":data.currency}
    if item:
        for k,v in values.items(): setattr(item,k,v)
    else: item=GigWorkerProfile(user_account_id=actor_id(user),**values); db.add(item)
    db.commit(); db.refresh(item); return {"id":item.id,"verification_status":item.verification_status,"skills":data.skills}
@router.post("/workers/me/availability")
def add_availability(data:AvailabilityIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    if data.ends_at<=data.starts_at: raise HTTPException(422,"ends_at must be after starts_at")
    worker=db.query(GigWorkerProfile).filter_by(user_account_id=actor_id(user),is_active=True).first()
    if not worker: raise HTTPException(404,"Create an active gig worker profile first")
    overlap=db.query(GigAvailability).filter(GigAvailability.worker_profile_id==worker.id,GigAvailability.starts_at<data.ends_at,GigAvailability.ends_at>data.starts_at).first()
    if overlap: raise HTTPException(409,"Availability window overlaps an existing window")
    row=GigAvailability(worker_profile_id=worker.id,starts_at=data.starts_at,ends_at=data.ends_at); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":"available"}
@router.post("/requests")
def create_request(data:GigIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    if data.ends_at<=data.starts_at: raise HTTPException(422,"Invalid gig time window")
    row=GigRequest(organisation_id=organisation_id(user),created_by=actor_id(user),title=data.title,description=data.description,required_skills=",".join(data.required_skills),location=data.location,starts_at=data.starts_at,ends_at=data.ends_at,pay_type=data.pay_type,budget=data.budget,currency=data.currency)
    db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.get("/requests")
def list_requests(db:Session=Depends(get_db),user=Depends(get_current_user)):
    return [{"id":x.id,"title":x.title,"location":x.location,"starts_at":x.starts_at,"ends_at":x.ends_at,"budget":str(x.budget),"currency":x.currency,"status":x.status} for x in db.query(GigRequest).filter_by(status="open").order_by(GigRequest.created_at.desc()).all()]
@router.post("/requests/{request_id}/apply")
def apply(request_id:int,data:ApplyIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    worker=db.query(GigWorkerProfile).filter_by(user_account_id=actor_id(user),is_active=True).first()
    if not worker: raise HTTPException(404,"Gig worker profile required")
    req=db.query(GigRequest).filter_by(id=request_id,status="open").first()
    if not req: raise HTTPException(404,"Open gig not found")
    availability=db.query(GigAvailability).filter(GigAvailability.worker_profile_id==worker.id,GigAvailability.availability_status=="available",GigAvailability.starts_at<=req.starts_at,GigAvailability.ends_at>=req.ends_at).first()
    if not availability: raise HTTPException(409,"Add availability covering the full gig window before applying")
    row=GigApplication(gig_request_id=req.id,worker_profile_id=worker.id,cover_note=data.cover_note,proposed_amount=data.proposed_amount)
    db.add(row)
    try: db.commit()
    except Exception: db.rollback(); raise HTTPException(409,"You have already applied to this gig")
    db.refresh(row); return {"id":row.id,"status":row.status}
@router.get("/requests/{request_id}/applications")
def applications(request_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    org=organisation_id(user); req=db.query(GigRequest).filter_by(id=request_id,organisation_id=org).first()
    if not req: raise HTTPException(404,"Gig request not found")
    return [{"id":a.id,"worker_profile_id":a.worker_profile_id,"cover_note":a.cover_note,"proposed_amount":str(a.proposed_amount) if a.proposed_amount else None,"status":a.status} for a in db.query(GigApplication).filter_by(gig_request_id=request_id).all()]
@router.post("/requests/{request_id}/assign")
def assign(request_id:int,data:AssignIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    org=organisation_id(user); req=db.query(GigRequest).filter_by(id=request_id,organisation_id=org,status="open").first()
    app=db.query(GigApplication).filter_by(id=data.application_id,gig_request_id=request_id,status="submitted").first()
    if not req or not app: raise HTTPException(404,"Open request or submitted application not found")
    overlap=db.query(GigAssignment).filter(GigAssignment.worker_profile_id==app.worker_profile_id,GigAssignment.status.in_(["assigned","in_progress"]),GigAssignment.starts_at<req.ends_at,GigAssignment.ends_at>req.starts_at).first()
    if overlap: raise HTTPException(409,"Worker already has an overlapping assignment")
    assignment=GigAssignment(gig_request_id=req.id,worker_profile_id=app.worker_profile_id,starts_at=req.starts_at,ends_at=req.ends_at,agreed_amount=data.agreed_amount,currency=req.currency)
    app.status="accepted"; req.status="filled"; db.add(assignment)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,"Worker has an overlapping active assignment")
    db.refresh(assignment); return {"assignment_id":assignment.id,"status":assignment.status}
@router.patch("/assignments/{assignment_id}/status")
def update_assignment(assignment_id:int,status:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    item=db.query(GigAssignment).join(GigRequest,GigRequest.id==GigAssignment.gig_request_id).filter(GigAssignment.id==assignment_id,GigRequest.organisation_id==organisation_id(user)).first()
    if not item: raise HTTPException(404,"Assignment not found")
    if status not in {"in_progress","completed","cancelled","disputed"}: raise HTTPException(422,"Unsupported assignment status")
    item.status=status; db.commit(); return {"id":item.id,"status":item.status}


@router.get("/assignments/me")
def my_assignments(db:Session=Depends(get_db),user=Depends(get_current_user)):
    worker=db.query(GigWorkerProfile).filter_by(user_account_id=actor_id(user)).first()
    if not worker: return []
    rows=db.query(GigAssignment).filter_by(worker_profile_id=worker.id).order_by(GigAssignment.starts_at.desc()).all()
    return [{"id":a.id,"gig_request_id":a.gig_request_id,"starts_at":a.starts_at,"ends_at":a.ends_at,"agreed_amount":str(a.agreed_amount),"currency":a.currency,"status":a.status} for a in rows]

class EarningSnapshotIn(BaseModel):
    external_snapshot_ref:str
    gross_amount:Decimal=Field(gt=0)
    platform_fee:Decimal=Field(default=Decimal("0"),ge=0)
    currency:str="INR"
    payout_status:str="pending"

@router.post("/assignments/{assignment_id}/earnings")
def capture_earning(assignment_id:int,d:EarningSnapshotIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    assignment=db.query(GigAssignment).join(GigRequest).filter(GigAssignment.id==assignment_id,GigRequest.organisation_id==organisation_id(user),GigAssignment.status=="completed").first()
    if not assignment: raise HTTPException(404,"Completed assignment not found")
    old=db.query(GigEarningSnapshot).filter_by(external_snapshot_ref=d.external_snapshot_ref).first()
    if old: return {"id":old.id,"status":"already_reconciled"}
    if d.platform_fee>d.gross_amount: raise HTTPException(422,"Platform fee cannot exceed gross amount")
    row=GigEarningSnapshot(assignment_id=assignment.id,external_snapshot_ref=d.external_snapshot_ref,gross_amount=d.gross_amount,platform_fee=d.platform_fee,net_amount=d.gross_amount-d.platform_fee,currency=d.currency,payout_status=d.payout_status)
    db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"net_amount":str(row.net_amount),"currency":row.currency,"payout_status":row.payout_status}

@router.get("/requests/mine")
def my_gig_requests(db:Session=Depends(get_db),user=Depends(get_current_user)):
    rows=db.query(GigRequest).filter_by(organisation_id=organisation_id(user)).order_by(GigRequest.created_at.desc()).all()
    return [{"id":r.id,"title":r.title,"status":r.status,"starts_at":r.starts_at,"ends_at":r.ends_at,"budget":str(r.budget),"currency":r.currency} for r in rows]

@router.get("/workers/me/applications")
def my_gig_applications(db:Session=Depends(get_db),user=Depends(get_current_user)):
    worker=db.query(GigWorkerProfile).filter_by(user_account_id=actor_id(user)).first()
    if not worker: return []
    rows=db.query(GigApplication).filter_by(worker_profile_id=worker.id).order_by(GigApplication.created_at.desc()).all()
    return [{"id":a.id,"gig_request_id":a.gig_request_id,"status":a.status,"proposed_amount":str(a.proposed_amount) if a.proposed_amount else None,"created_at":a.created_at} for a in rows]
