from datetime import datetime,timezone,timedelta
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import actor_id,organisation_id
from .models import LicencePlan,LicenceSeat,RegisteredDevice,LicenceSession
from app.modules.billing.models import Subscription,SubscriptionPlan
router=APIRouter(prefix="/licensing",tags=["Licences & Devices"])
class DeviceIn(BaseModel): device_fingerprint:str=Field(min_length=16,max_length=128); device_name:str|None=None; platform:str|None=None
class SeatIn(BaseModel): user_account_id:int; subscription_id:int
@router.get("/plans")
def plans(db:Session=Depends(get_db)):
 return [{"id":p.id,"code":p.code,"name":p.name,"seat_limit":p.seat_limit,"device_limit_per_user":p.device_limit_per_user,"price":p.price,"currency":p.currency} for p in db.query(LicencePlan).filter_by(is_active=True).all()]
@router.post("/seats")
def allocate_seat(d:SeatIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); sub=db.query(Subscription).filter_by(id=d.subscription_id,organisation_id=org,status="active").with_for_update().first()
 if not sub: raise HTTPException(404,"Active subscription not found")
 plan=db.query(SubscriptionPlan).filter_by(id=sub.plan_id).first()
 seat_limit=plan.seat_limit if plan else 1
 active=db.query(LicenceSeat).filter_by(subscription_id=sub.id).filter(LicenceSeat.released_at.is_(None)).count()
 if active>=seat_limit: raise HTTPException(409,"Subscription seat limit reached")
 row=LicenceSeat(organisation_id=org,subscription_id=sub.id,user_account_id=d.user_account_id); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":"allocated"}
@router.delete("/seats/{seat_id}")
def release_seat(seat_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=db.query(LicenceSeat).filter_by(id=seat_id,organisation_id=organisation_id(user)).first()
 if not row: raise HTTPException(404,"Seat not found")
 if row.released_at is None: row.released_at=datetime.now(timezone.utc); db.commit()
 return {"id":row.id,"status":"released"}
@router.post("/devices/register")
def register_device(d:DeviceIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 uid=actor_id(user); row=db.query(RegisteredDevice).filter_by(user_account_id=uid,device_fingerprint=d.device_fingerprint).first()
 if row:
  row.last_seen_at=datetime.now(timezone.utc); row.revoked_at=None; row.device_name=d.device_name; row.platform=d.platform
 else:
  active=db.query(RegisteredDevice).filter_by(user_account_id=uid).filter(RegisteredDevice.revoked_at.is_(None)).count()
  seat=(db.query(LicenceSeat).filter_by(user_account_id=uid).filter(LicenceSeat.released_at.is_(None)).first())
  subscription=db.query(Subscription).filter_by(id=seat.subscription_id,status="active").first() if seat else None
  plan=db.query(SubscriptionPlan).filter_by(id=subscription.plan_id).first() if subscription else None
  device_limit=2
  if plan:
   licence_plan=db.query(LicencePlan).filter_by(code=plan.code,is_active=True).first()
   if licence_plan: device_limit=licence_plan.device_limit_per_user
  if active>=device_limit: raise HTTPException(409,"Device limit reached; revoke an old device first")
  row=RegisteredDevice(user_account_id=uid,device_fingerprint=d.device_fingerprint,device_name=d.device_name,platform=d.platform); db.add(row)
 db.commit(); db.refresh(row); return {"id":row.id,"trusted":row.is_trusted}
@router.get("/devices/me")
def my_devices(db:Session=Depends(get_db),user=Depends(get_current_user)):
 return [{"id":d.id,"device_name":d.device_name,"platform":d.platform,"last_seen_at":d.last_seen_at,"revoked":d.revoked_at is not None} for d in db.query(RegisteredDevice).filter_by(user_account_id=actor_id(user)).all()]
@router.delete("/devices/{device_id}")
def revoke_device(device_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=db.query(RegisteredDevice).filter_by(id=device_id,user_account_id=actor_id(user)).first()
 if not row: raise HTTPException(404,"Device not found")
 row.revoked_at=datetime.now(timezone.utc); db.query(LicenceSession).filter_by(device_id=row.id).filter(LicenceSession.revoked_at.is_(None)).update({"revoked_at":datetime.now(timezone.utc)}); db.commit(); return {"status":"revoked"}
