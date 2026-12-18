from sqlalchemy import Column, BigInteger, String, Boolean, DateTime, Integer, ForeignKey, UniqueConstraint, Numeric
from sqlalchemy.sql import func
from app.core.database import Base

class LicencePlan(Base):
    __tablename__="licence_plan"; __table_args__={"schema":"licensing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); code=Column(String(40),unique=True,nullable=False); name=Column(String(100),nullable=False)
    seat_limit=Column(Integer,nullable=False); device_limit_per_user=Column(Integer,nullable=False,default=2); price=Column(Numeric(12,2),nullable=False,default=0)
    currency=Column(String(3),nullable=False,default="INR"); is_active=Column(Boolean,nullable=False,default=True)

class LicenceSeat(Base):
    __tablename__="licence_seat"; __table_args__=(UniqueConstraint("subscription_id","user_account_id",name="uq_licence_seat_subscription_user"),{"schema":"licensing"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id",ondelete="CASCADE"),nullable=False,index=True)
    subscription_id=Column(BigInteger,ForeignKey("billing.subscription.id",ondelete="CASCADE"),nullable=False); user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="CASCADE"),nullable=False)
    allocated_at=Column(DateTime(timezone=True),server_default=func.now()); released_at=Column(DateTime(timezone=True))

class RegisteredDevice(Base):
    __tablename__="registered_device"; __table_args__=(UniqueConstraint("user_account_id","device_fingerprint",name="uq_registered_device_fingerprint"),{"schema":"licensing"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="CASCADE"),nullable=False,index=True)
    device_fingerprint=Column(String(128),nullable=False); device_name=Column(String(120)); platform=Column(String(40)); is_trusted=Column(Boolean,nullable=False,default=False)
    last_seen_at=Column(DateTime(timezone=True),server_default=func.now()); revoked_at=Column(DateTime(timezone=True))

class LicenceSession(Base):
    __tablename__="licence_session"; __table_args__={"schema":"licensing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="CASCADE"),nullable=False,index=True)
    device_id=Column(BigInteger,ForeignKey("licensing.registered_device.id",ondelete="CASCADE"),nullable=False); session_token_hash=Column(String(128),nullable=False,unique=True)
    created_at=Column(DateTime(timezone=True),server_default=func.now()); expires_at=Column(DateTime(timezone=True),nullable=False); revoked_at=Column(DateTime(timezone=True))
