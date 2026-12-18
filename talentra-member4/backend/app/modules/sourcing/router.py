from datetime import datetime,timezone
from decimal import Decimal
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import actor_id,organisation_id
from .models import ConsultantProfile,SourcingRequest,ConsultantRequest,SourcingSubmission,OutreachEvent,ConsultantCommission
router=APIRouter(prefix="/sourcing",tags=["Sourcing & Consultants"])
class ConsultantIn(BaseModel): display_name:str; specialisations:list[str]=[]; regions:list[str]=[]; commission_rate:Decimal=Field(default=Decimal("0"),ge=0,le=100)
class RequestIn(BaseModel): job_requirement_id:int; title:str; target_hires:int=Field(default=1,ge=1); deadline:datetime|None=None; fee_per_hire:Decimal|None=None; currency:str="INR"
class SubmissionIn(BaseModel): candidate_profile_id:int; note:str|None=None; external_candidate_ref:str|None=None
class OutreachIn(BaseModel): candidate_profile_id:int; channel:str; message:str
@router.post("/consultants/me")
def register_consultant(d:ConsultantIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user)).first(); vals=dict(display_name=d.display_name,specialisations=",".join(d.specialisations),regions=",".join(d.regions),commission_rate=d.commission_rate)
    if row:
        for k,v in vals.items(): setattr(row,k,v)
    else: row=ConsultantProfile(user_account_id=actor_id(user),**vals); db.add(row)
    db.commit(); db.refresh(row); return {"id":row.id,"verification_status":row.verification_status}
@router.post("/requests")
def create_sourcing_request(d:RequestIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row=SourcingRequest(organisation_id=organisation_id(user),created_by=actor_id(user),**d.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.get("/requests")
def list_sourcing_requests(db:Session=Depends(get_db),user=Depends(get_current_user)):
    rows=db.query(SourcingRequest).filter_by(organisation_id=organisation_id(user)).order_by(SourcingRequest.created_at.desc()).all()
    return [{"id":r.id,"job_requirement_id":r.job_requirement_id,"title":r.title,"target_hires":r.target_hires,"status":r.status,"deadline":r.deadline} for r in rows]
@router.post("/requests/{request_id}/invite/{consultant_id}")
def invite(request_id:int,consultant_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    req=db.query(SourcingRequest).filter_by(id=request_id,organisation_id=organisation_id(user),status="open").first(); con=db.query(ConsultantProfile).filter_by(id=consultant_id,is_active=True,verification_status="verified").first()
    if not req or not con: raise HTTPException(404,"Open sourcing request or verified consultant not found")
    row=db.query(ConsultantRequest).filter_by(sourcing_request_id=req.id,consultant_profile_id=con.id).first()
    if row: raise HTTPException(409,"Consultant has already been invited")
    row=ConsultantRequest(sourcing_request_id=req.id,consultant_profile_id=con.id); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.post("/requests/{request_id}/submissions")
def submit_candidate(request_id:int,d:SubmissionIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    con=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user),is_active=True,verification_status="verified").first()
    req=db.query(SourcingRequest).filter_by(id=request_id,status="open").first()
    if not con or not req: raise HTTPException(403,"Verified consultant and open sourcing request required")
    invited=db.query(ConsultantRequest).filter_by(sourcing_request_id=request_id,consultant_profile_id=con.id,status="accepted").first()
    if not invited: raise HTTPException(403,"Accept the sourcing invitation before submitting candidates")
    row=SourcingSubmission(sourcing_request_id=request_id,consultant_profile_id=con.id,**d.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.post("/outreach")
def log_outreach(d:OutreachIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    con=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user)).first()
    if not con: raise HTTPException(403,"Consultant profile required")
    row=OutreachEvent(consultant_profile_id=con.id,candidate_profile_id=d.candidate_profile_id,channel=d.channel,message=d.message,status="logged",sent_at=datetime.now(timezone.utc)); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.patch("/submissions/{submission_id}/status")
def review_submission(submission_id:int,status:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row=db.query(SourcingSubmission).join(SourcingRequest).filter(SourcingSubmission.id==submission_id,SourcingRequest.organisation_id==organisation_id(user)).first()
    if not row: raise HTTPException(404,"Submission not found")
    if status not in {"reviewing","shortlisted","rejected","hired"}: raise HTTPException(422,"Invalid submission status")
    row.status=status
    if status=="hired":
        existing=db.query(ConsultantCommission).filter_by(submission_id=row.id).first()
        if not existing:
            consultant=db.query(ConsultantProfile).filter_by(id=row.consultant_profile_id).first()
            request=db.query(SourcingRequest).filter_by(id=row.sourcing_request_id).first()
            base=Decimal(str(request.fee_per_hire or 0)); commission=(base*Decimal(str(consultant.commission_rate))/Decimal("100")).quantize(Decimal("0.01"))
            db.add(ConsultantCommission(submission_id=row.id,consultant_profile_id=consultant.id,amount=commission,currency=request.currency))
    db.commit(); return {"id":row.id,"status":row.status}


@router.post("/requests/{request_id}/invitations/{invitation_id}/accept")
def accept_invitation(request_id:int,invitation_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    con=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user),is_active=True,verification_status="verified").first()
    if not con: raise HTTPException(403,"Verified consultant profile required")
    invitation=db.query(ConsultantRequest).filter_by(id=invitation_id,sourcing_request_id=request_id,consultant_profile_id=con.id,status="invited").first()
    if not invitation: raise HTTPException(404,"Invitation not found")
    invitation.status="accepted"; invitation.accepted_at=datetime.now(timezone.utc); db.commit(); return {"id":invitation.id,"status":"accepted"}

@router.get("/consultants/me/invitations")
def my_invitations(db:Session=Depends(get_db),user=Depends(get_current_user)):
    con=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user)).first()
    if not con: raise HTTPException(404,"Consultant profile not found")
    rows=db.query(ConsultantRequest,SourcingRequest).join(SourcingRequest,SourcingRequest.id==ConsultantRequest.sourcing_request_id).filter(ConsultantRequest.consultant_profile_id==con.id).order_by(ConsultantRequest.created_at.desc()).all()
    return [{"invitation_id":i.id,"request_id":r.id,"title":r.title,"target_hires":r.target_hires,"deadline":r.deadline,"invitation_status":i.status,"request_status":r.status} for i,r in rows]

@router.get("/consultants/me/submissions")
def my_submissions(db:Session=Depends(get_db),user=Depends(get_current_user)):
    con=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user)).first()
    if not con: raise HTTPException(404,"Consultant profile not found")
    rows=db.query(SourcingSubmission).filter_by(consultant_profile_id=con.id).order_by(SourcingSubmission.created_at.desc()).all()
    return [{"id":s.id,"request_id":s.sourcing_request_id,"candidate_profile_id":s.candidate_profile_id,"status":s.status,"created_at":s.created_at} for s in rows]

@router.get("/requests/{request_id}/submissions")
def list_submissions(request_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    req=db.query(SourcingRequest).filter_by(id=request_id,organisation_id=organisation_id(user)).first()
    if not req: raise HTTPException(404,"Sourcing request not found")
    rows=db.query(SourcingSubmission).filter_by(sourcing_request_id=request_id).order_by(SourcingSubmission.created_at.desc()).all()
    return [{"id":s.id,"consultant_profile_id":s.consultant_profile_id,"candidate_profile_id":s.candidate_profile_id,"status":s.status,"note":s.note,"created_at":s.created_at} for s in rows]

@router.get("/consultants/me/commissions")
def my_commissions(db:Session=Depends(get_db),user=Depends(get_current_user)):
    con=db.query(ConsultantProfile).filter_by(user_account_id=actor_id(user)).first()
    if not con: raise HTTPException(404,"Consultant profile not found")
    rows=db.query(ConsultantCommission).filter_by(consultant_profile_id=con.id).order_by(ConsultantCommission.created_at.desc()).all()
    return [{"id":c.id,"submission_id":c.submission_id,"amount":str(c.amount),"currency":c.currency,"status":c.status,"created_at":c.created_at} for c in rows]
