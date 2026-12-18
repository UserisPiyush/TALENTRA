from sqlalchemy import Column, BigInteger, String, Text, DateTime, Numeric, ForeignKey, Boolean, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base

class SubscriptionPlan(Base):
    __tablename__="subscription_plan"; __table_args__={"schema":"billing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); code=Column(String(40),unique=True,nullable=False); name=Column(String(100),nullable=False)
    description=Column(Text); amount=Column(Numeric(12,2),nullable=False); currency=Column(String(3),nullable=False,default="INR"); billing_interval=Column(String(16),nullable=False,default="monthly")
    seat_limit=Column(BigInteger,nullable=False,default=1); features_json=Column(JSONB,nullable=False,default=dict); is_active=Column(Boolean,nullable=False,default=True)

class Subscription(Base):
    __tablename__="subscription"; __table_args__={"schema":"billing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id",ondelete="CASCADE"),nullable=False,index=True)
    plan_id=Column(BigInteger,ForeignKey("billing.subscription_plan.id"),nullable=False); status=Column(String(20),nullable=False,default="trialing")
    starts_at=Column(DateTime(timezone=True),nullable=False); ends_at=Column(DateTime(timezone=True)); auto_renew=Column(Boolean,nullable=False,default=True)
    gateway_customer_ref=Column(String(180)); created_at=Column(DateTime(timezone=True),server_default=func.now())

class PaymentOrder(Base):
    __tablename__="payment_order"; __table_args__=(UniqueConstraint("idempotency_key",name="uq_payment_order_idempotency"),{"schema":"billing"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id"),nullable=False,index=True)
    subscription_id=Column(BigInteger,ForeignKey("billing.subscription.id")); plan_id=Column(BigInteger,ForeignKey("billing.subscription_plan.id"),nullable=False); amount=Column(Numeric(12,2),nullable=False); currency=Column(String(3),nullable=False,default="INR")
    provider=Column(String(40),nullable=False,default="mock"); provider_order_ref=Column(String(180)); status=Column(String(20),nullable=False,default="created")
    idempotency_key=Column(String(100),nullable=False); created_at=Column(DateTime(timezone=True),server_default=func.now()); paid_at=Column(DateTime(timezone=True))

class Wallet(Base):
    __tablename__="wallet"; __table_args__={"schema":"billing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id",ondelete="CASCADE"),nullable=False,unique=True)
    currency=Column(String(3),nullable=False,default="INR"); created_at=Column(DateTime(timezone=True),server_default=func.now())

class WalletLedger(Base):
    __tablename__="wallet_ledger"; __table_args__=(UniqueConstraint("idempotency_key",name="uq_wallet_ledger_idempotency"),{"schema":"billing"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); wallet_id=Column(BigInteger,ForeignKey("billing.wallet.id",ondelete="CASCADE"),nullable=False,index=True)
    entry_type=Column(String(24),nullable=False); amount=Column(Numeric(12,2),nullable=False); currency=Column(String(3),nullable=False,default="INR")
    reference_type=Column(String(40)); reference_id=Column(String(100)); idempotency_key=Column(String(120),nullable=False); description=Column(Text)
    created_at=Column(DateTime(timezone=True),server_default=func.now())

class Invoice(Base):
    __tablename__="invoice"; __table_args__=(UniqueConstraint("invoice_number",name="uq_invoice_number"),{"schema":"billing"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id"),nullable=False,index=True)
    payment_order_id=Column(BigInteger,ForeignKey("billing.payment_order.id")); invoice_number=Column(String(50),nullable=False); amount=Column(Numeric(12,2),nullable=False)
    tax_amount=Column(Numeric(12,2),nullable=False,default=0); currency=Column(String(3),nullable=False,default="INR"); status=Column(String(20),nullable=False,default="issued")
    issued_at=Column(DateTime(timezone=True),server_default=func.now()); due_at=Column(DateTime(timezone=True)); document_url=Column(Text)

class Refund(Base):
    __tablename__="refund"; __table_args__={"schema":"billing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); payment_order_id=Column(BigInteger,ForeignKey("billing.payment_order.id"),nullable=False)
    amount=Column(Numeric(12,2),nullable=False); reason=Column(Text,nullable=False); status=Column(String(20),nullable=False,default="requested")
    provider_refund_ref=Column(String(180)); created_at=Column(DateTime(timezone=True),server_default=func.now()); processed_at=Column(DateTime(timezone=True))

class ProfileDownload(Base):
    __tablename__="profile_download"; __table_args__={"schema":"billing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id"),nullable=False)
    user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id"),nullable=False); candidate_profile_id=Column(BigInteger,ForeignKey("profile.candidate_profile.id"),nullable=False)
    credits_charged=Column(Numeric(10,2),nullable=False,default=0); idempotency_key=Column(String(120),nullable=False,unique=True); created_at=Column(DateTime(timezone=True),server_default=func.now())
