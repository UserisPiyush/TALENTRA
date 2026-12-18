from datetime import datetime,timedelta,timezone
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import actor_id,organisation_id
from .models import AnalyticsEvent
router=APIRouter(prefix="/analytics",tags=["Analytics & Reporting"])
class EventIn(BaseModel): event_name:str=Field(min_length=2,max_length=80); entity_type:str|None=None; entity_id:str|None=None; properties:dict={}
@router.post("/events")
def record_event(d:EventIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=AnalyticsEvent(organisation_id=organisation_id(user),actor_user_id=actor_id(user),event_name=d.event_name,entity_type=d.entity_type,entity_id=d.entity_id,properties_json=d.properties)
 db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"recorded":True}
@router.get("/overview")
def overview(days:int=30,db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); since=datetime.now(timezone.utc)-timedelta(days=max(1,min(days,365)))
 rows=db.query(AnalyticsEvent.event_name,func.count(AnalyticsEvent.id)).filter(AnalyticsEvent.organisation_id==org,AnalyticsEvent.occurred_at>=since).group_by(AnalyticsEvent.event_name).all()
 counts={name:int(count) for name,count in rows}
 return {"period_days":days,"events":counts,"total_events":sum(counts.values()),"generated_at":datetime.now(timezone.utc).isoformat()}
@router.get("/revenue")
def revenue(db:Session=Depends(get_db),user=Depends(get_current_user)):
 from app.modules.billing.models import PaymentOrder
 rows=db.query(PaymentOrder.currency,func.sum(PaymentOrder.amount)).filter(PaymentOrder.organisation_id==organisation_id(user),PaymentOrder.status=="paid").group_by(PaymentOrder.currency).all()
 return {"paid_revenue_by_currency":{c:str(v) for c,v in rows}}
@router.get("/gig-performance")
def gig_performance(db:Session=Depends(get_db),user=Depends(get_current_user)):
 from app.modules.gig.models import GigRequest,GigAssignment
 org=organisation_id(user); requests=db.query(GigRequest).filter_by(organisation_id=org).count(); filled=db.query(GigRequest).filter_by(organisation_id=org,status="filled").count()
 return {"requests":requests,"filled":filled,"fill_rate":round(filled/requests,4) if requests else 0}

@router.get("/recruitment-funnel")
def recruitment_funnel(db:Session=Depends(get_db),user=Depends(get_current_user)):
    org=organisation_id(user)
    rows=db.query(AnalyticsEvent.event_name,func.count(AnalyticsEvent.id)).filter_by(organisation_id=org).group_by(AnalyticsEvent.event_name).all()
    all_counts={k:int(v) for k,v in rows}
    keys=("application_submitted","application_reviewed","candidate_shortlisted","interview_scheduled","offer_issued","candidate_hired")
    return {"funnel":[{"stage":k,"count":all_counts.get(k,0)} for k in keys]}

@router.get("/sourcing-performance")
def sourcing_performance(db:Session=Depends(get_db),user=Depends(get_current_user)):
    from app.modules.sourcing.models import SourcingRequest,SourcingSubmission
    org=organisation_id(user)
    requests=db.query(SourcingRequest).filter_by(organisation_id=org).all(); ids=[r.id for r in requests]
    submissions=db.query(SourcingSubmission).filter(SourcingSubmission.sourcing_request_id.in_(ids)).all() if ids else []
    return {"requests":len(requests),"submissions":len(submissions),"shortlisted":sum(s.status=="shortlisted" for s in submissions),"hired":sum(s.status=="hired" for s in submissions)}

@router.get("/subscriptions")
def subscription_metrics(db:Session=Depends(get_db),user=Depends(get_current_user)):
    from app.modules.billing.models import Subscription
    rows=db.query(Subscription.status,func.count(Subscription.id)).filter_by(organisation_id=organisation_id(user)).group_by(Subscription.status).all()
    return {"subscriptions_by_status":{k:int(v) for k,v in rows}}
