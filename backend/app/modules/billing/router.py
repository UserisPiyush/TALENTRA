from datetime import datetime,timezone,timedelta
import os
from decimal import Decimal
from uuid import uuid4
from fastapi import APIRouter,Depends,HTTPException,Header
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import actor_id,organisation_id
from .models import SubscriptionPlan,Subscription,PaymentOrder,Wallet,WalletLedger,Invoice,Refund,ProfileDownload
router=APIRouter(prefix="/billing",tags=["Subscriptions & Payments"])
class CheckoutIn(BaseModel): plan_id:int; idempotency_key:str=Field(min_length=8,max_length=100)
class WalletEntryIn(BaseModel): amount:Decimal=Field(gt=0); description:str; idempotency_key:str=Field(min_length=8,max_length=120)
class RefundIn(BaseModel): amount:Decimal=Field(gt=0); reason:str=Field(min_length=5)
@router.get("/plans")
def get_plans(db:Session=Depends(get_db)):
 return [{"id":p.id,"code":p.code,"name":p.name,"description":p.description,"amount":str(p.amount),"currency":p.currency,"interval":p.billing_interval,"seat_limit":p.seat_limit} for p in db.query(SubscriptionPlan).filter_by(is_active=True).all()]
@router.post("/checkout")
def checkout(d:CheckoutIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); old=db.query(PaymentOrder).filter_by(idempotency_key=d.idempotency_key).first()
 if old:
  if old.organisation_id != org: raise HTTPException(409,"Idempotency key already belongs to another organisation")
  return {"order_id":old.id,"status":old.status,"provider_order_ref":old.provider_order_ref}
 plan=db.query(SubscriptionPlan).filter_by(id=d.plan_id,is_active=True).first()
 if not plan: raise HTTPException(404,"Plan not found")
 row=PaymentOrder(organisation_id=org,plan_id=plan.id,amount=plan.amount,currency=plan.currency,provider="mock",provider_order_ref="mock_"+uuid4().hex,status="created",idempotency_key=d.idempotency_key)
 db.add(row); db.commit(); db.refresh(row); return {"order_id":row.id,"status":row.status,"provider":"mock","provider_order_ref":row.provider_order_ref,"message":"Development mock checkout; configure a real gateway adapter for live payments."}
@router.post("/webhooks/mock")
def mock_payment_webhook(order_id:int,status:str,signature:str=Header(default=""),db:Session=Depends(get_db)):
 if os.getenv("APP_ENV","development").lower() not in {"development","test","local"}: raise HTTPException(404,"Mock payment webhook is disabled")
 if signature!="local-development-only": raise HTTPException(401,"Invalid webhook signature")
 row=db.query(PaymentOrder).filter_by(id=order_id).with_for_update().first()
 if not row: raise HTTPException(404,"Order not found")
 if row.status=="paid": return {"status":"already_processed"}
 if status not in {"paid","failed"}: raise HTTPException(422,"Invalid payment status")
 row.status=status
 if status=="paid":
  row.paid_at=datetime.now(timezone.utc); plan=db.query(SubscriptionPlan).filter_by(id=row.plan_id).first(); sub=Subscription(organisation_id=row.organisation_id,plan_id=row.plan_id,status="active",starts_at=datetime.now(timezone.utc),ends_at=datetime.now(timezone.utc)+timedelta(days=365 if plan and plan.billing_interval=="yearly" else 30)); db.add(sub); db.flush(); row.subscription_id=sub.id; invoice=Invoice(organisation_id=row.organisation_id,payment_order_id=row.id,invoice_number="INV-"+uuid4().hex[:12].upper(),amount=row.amount,currency=row.currency)
  db.add(invoice)
 db.commit(); return {"order_id":row.id,"status":row.status}
@router.post("/wallet")
def ensure_wallet(db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); row=db.query(Wallet).filter_by(organisation_id=org).first()
 if not row: row=Wallet(organisation_id=org); db.add(row); db.commit(); db.refresh(row)
 return {"wallet_id":row.id,"currency":row.currency}
@router.get("/wallet/balance")
def wallet_balance(db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); wallet=db.query(Wallet).filter_by(organisation_id=org).first()
 if not wallet: return {"balance":"0.00","currency":"INR"}
 total=db.query(func.coalesce(func.sum(WalletLedger.amount),0)).filter_by(wallet_id=wallet.id).scalar()
 return {"wallet_id":wallet.id,"balance":str(total),"currency":wallet.currency}
@router.post("/wallet/credit")
def credit_wallet(d:WalletEntryIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); wallet=db.query(Wallet).filter_by(organisation_id=org).with_for_update().first()
 if not wallet: wallet=Wallet(organisation_id=org); db.add(wallet); db.flush()
 old=db.query(WalletLedger).filter_by(idempotency_key=d.idempotency_key).first()
 if old:
  if old.wallet_id != wallet.id: raise HTTPException(409,"Idempotency key belongs to another wallet")
  return {"ledger_id":old.id,"status":"already_processed"}
 row=WalletLedger(wallet_id=wallet.id,entry_type="credit",amount=d.amount,currency=wallet.currency,idempotency_key=d.idempotency_key,description=d.description); db.add(row); db.commit(); db.refresh(row); return {"ledger_id":row.id,"status":"credited"}
@router.post("/wallet/debit")
def debit_wallet(d:WalletEntryIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); wallet=db.query(Wallet).filter_by(organisation_id=org).with_for_update().first()
 if not wallet: raise HTTPException(409,"Wallet has insufficient balance")
 old=db.query(WalletLedger).filter_by(idempotency_key=d.idempotency_key).first()
 if old:
  if old.wallet_id != wallet.id: raise HTTPException(409,"Idempotency key belongs to another wallet")
  return {"ledger_id":old.id,"status":"already_processed"}
 balance=db.query(func.coalesce(func.sum(WalletLedger.amount),0)).filter_by(wallet_id=wallet.id).scalar()
 if Decimal(str(balance))<d.amount: raise HTTPException(409,"Wallet has insufficient balance")
 row=WalletLedger(wallet_id=wallet.id,entry_type="debit",amount=-d.amount,currency=wallet.currency,idempotency_key=d.idempotency_key,description=d.description); db.add(row); db.commit(); db.refresh(row); return {"ledger_id":row.id,"status":"debited"}
@router.get("/invoices")
def invoices(db:Session=Depends(get_db),user=Depends(get_current_user)):
 return [{"id":i.id,"invoice_number":i.invoice_number,"amount":str(i.amount),"currency":i.currency,"status":i.status,"issued_at":i.issued_at,"document_url":i.document_url} for i in db.query(Invoice).filter_by(organisation_id=organisation_id(user)).order_by(Invoice.issued_at.desc()).all()]
@router.post("/payments/{order_id}/refunds")
def request_refund(order_id:int,d:RefundIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 order=db.query(PaymentOrder).filter_by(id=order_id,organisation_id=organisation_id(user),status="paid").first()
 already=db.query(func.coalesce(func.sum(Refund.amount),0)).filter_by(payment_order_id=order_id).scalar()
 if not order or Decimal(str(already))+d.amount>order.amount: raise HTTPException(409,"Paid order not found or cumulative refunds exceed payment")
 row=Refund(payment_order_id=order.id,amount=d.amount,reason=d.reason); db.add(row); db.commit(); db.refresh(row); return {"refund_id":row.id,"status":row.status}
@router.get("/downloads/history")
def download_history(db:Session=Depends(get_db),user=Depends(get_current_user)):
 return [{"id":x.id,"candidate_profile_id":x.candidate_profile_id,"credits_charged":str(x.credits_charged),"created_at":x.created_at} for x in db.query(ProfileDownload).filter_by(organisation_id=organisation_id(user)).order_by(ProfileDownload.created_at.desc()).all()]


class DownloadIn(BaseModel):
 candidate_profile_id:int
 credits_charged:Decimal=Field(default=Decimal("0"),ge=0)
 idempotency_key:str=Field(min_length=8,max_length=120)

@router.post("/downloads")
def record_profile_download(d:DownloadIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 org=organisation_id(user); uid=actor_id(user)
 from app.modules.billing.models import WalletLedger
 existing=db.query(ProfileDownload).filter_by(idempotency_key=d.idempotency_key).first()
 if existing:
  if existing.organisation_id != org or existing.user_account_id != uid: raise HTTPException(409,"Idempotency key belongs to another account")
  return {"download_id":existing.id,"status":"already_recorded"}
 wallet=db.query(Wallet).filter_by(organisation_id=org).with_for_update().first()
 if d.credits_charged>0:
  if not wallet: raise HTTPException(409,"Wallet is not funded")
  balance=db.query(func.coalesce(func.sum(WalletLedger.amount),0)).filter_by(wallet_id=wallet.id).scalar()
  if Decimal(str(balance))<d.credits_charged: raise HTTPException(409,"Insufficient wallet credits")
  debit=WalletLedger(wallet_id=wallet.id,entry_type="debit",amount=-d.credits_charged,currency=wallet.currency,idempotency_key=d.idempotency_key,reference_type="profile_download",reference_id=str(d.candidate_profile_id),description="Candidate profile download")
  db.add(debit)
 row=ProfileDownload(organisation_id=org,user_account_id=uid,candidate_profile_id=d.candidate_profile_id,credits_charged=d.credits_charged,idempotency_key=d.idempotency_key)
 db.add(row); db.commit(); db.refresh(row); return {"download_id":row.id,"status":"recorded"}


@router.get("/subscriptions/me")
def my_subscriptions(db:Session=Depends(get_db),user=Depends(get_current_user)):
    rows=db.query(Subscription).filter_by(organisation_id=organisation_id(user)).order_by(Subscription.created_at.desc()).all()
    return [{"id":s.id,"plan_id":s.plan_id,"status":s.status,"starts_at":s.starts_at,"ends_at":s.ends_at,"auto_renew":s.auto_renew} for s in rows]

@router.post("/subscriptions/{subscription_id}/cancel")
def cancel_subscription(subscription_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row=db.query(Subscription).filter_by(id=subscription_id,organisation_id=organisation_id(user),status="active").with_for_update().first()
    if not row: raise HTTPException(404,"Active subscription not found")
    row.auto_renew=False; row.status="cancelled"; db.commit(); return {"id":row.id,"status":row.status,"auto_renew":False}
