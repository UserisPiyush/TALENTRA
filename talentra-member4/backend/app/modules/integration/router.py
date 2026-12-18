import hashlib,json,os,hmac
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException,Header,Request
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import require_any_role
from .models import IntegrationEvent
router=APIRouter(prefix="/integrations",tags=["External Integrations"])
SENSITIVE_KEYS={"card","pan","cvv","cvc","account_number","password","token","secret","authorization","access_token","refresh_token"}
def sanitize_payload(value):
 if isinstance(value,dict):
  return {k:sanitize_payload(v) for k,v in value.items() if k.lower() not in SENSITIVE_KEYS}
 if isinstance(value,list): return [sanitize_payload(v) for v in value]
 return value
@router.post("/webhooks/{provider}")
async def receive_webhook(provider:str,request:Request,db:Session=Depends(get_db),x_event_id:str=Header(default=""),x_signature:str=Header(default="")):
 raw=await request.body()
 if not x_event_id: raise HTTPException(400,"Missing X-Event-ID")
 secret=os.getenv(f"{provider.upper()}_WEBHOOK_SECRET") or os.getenv("TALENTRA_WEBHOOK_SECRET")
 if not secret: raise HTTPException(503,"Webhook provider secret is not configured")
 expected=hmac.new(secret.encode(),raw,hashlib.sha256).hexdigest()
 if not hmac.compare_digest(x_signature,expected): raise HTTPException(401,"Invalid webhook signature")
 digest=hashlib.sha256(raw).hexdigest(); key=f"{provider}:{x_event_id}"
 old=db.query(IntegrationEvent).filter_by(idempotency_key=key).first()
 if old: return {"event_id":old.id,"status":"duplicate_ignored"}
 try: payload=json.loads(raw or b"{}")
 except json.JSONDecodeError: raise HTTPException(400,"Webhook body must be valid JSON")
 row=IntegrationEvent(provider_code=provider,event_type=str(payload.get("type","unknown")),external_event_id=x_event_id,idempotency_key=key,payload_hash=digest,payload_json=sanitize_payload(payload),status="received")
 db.add(row)
 try: db.commit()
 except IntegrityError:
  db.rollback(); old=db.query(IntegrationEvent).filter_by(idempotency_key=key).first()
  if old: return {"event_id":old.id,"status":"duplicate_ignored"}
  raise
 db.refresh(row)
 # A worker should dispatch the event and mark it processed/failed. Do not execute unverified provider actions here.
 return {"event_id":row.id,"status":"received","message":"Queued for provider-specific processing"}

from pydantic import BaseModel,Field
from .models import SyncCheckpoint
class CheckpointIn(BaseModel):
 provider_code:str=Field(min_length=2,max_length=60)
 entity_type:str=Field(min_length=2,max_length=60)
 direction:str
 cursor_value:str|None=None
 status:str="pending"
 error_summary:str|None=None
@router.post("/sync-checkpoints")
def upsert_checkpoint(d:CheckpointIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 require_any_role(user,"admin","platform_admin","integration_manager")
 if d.direction not in {"inbound","outbound","bidirectional"}: raise HTTPException(422,"Invalid sync direction")
 row=db.query(SyncCheckpoint).filter_by(provider_code=d.provider_code,entity_type=d.entity_type,direction=d.direction).first()
 if row:
  row.cursor_value=d.cursor_value; row.status=d.status; row.error_summary=d.error_summary; row.last_attempt_at=datetime.now(timezone.utc)
 else:
  row=SyncCheckpoint(**d.model_dump(),last_attempt_at=datetime.now(timezone.utc)); db.add(row)
 db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.get("/sync-checkpoints")
def list_checkpoints(db:Session=Depends(get_db),user=Depends(get_current_user)):
 require_any_role(user,"admin","platform_admin","integration_manager")
 rows=db.query(SyncCheckpoint).order_by(SyncCheckpoint.provider_code,SyncCheckpoint.entity_type).all()
 return [{"id":r.id,"provider_code":r.provider_code,"entity_type":r.entity_type,"direction":r.direction,"status":r.status,"last_success_at":r.last_success_at,"last_attempt_at":r.last_attempt_at,"error_summary":r.error_summary} for r in rows]
@router.get("/events")
def list_integration_events(limit:int=100,db:Session=Depends(get_db),user=Depends(get_current_user)):
 require_any_role(user,"admin","platform_admin","integration_manager")
 rows=db.query(IntegrationEvent).order_by(IntegrationEvent.received_at.desc()).limit(max(1,min(limit,500))).all()
 return [{"id":r.id,"provider_code":r.provider_code,"event_type":r.event_type,"external_event_id":r.external_event_id,"status":r.status,"received_at":r.received_at,"processed_at":r.processed_at,"failure_reason":r.failure_reason} for r in rows]
