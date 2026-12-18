from sqlalchemy import Column, BigInteger, String, Text, DateTime, Numeric, ForeignKey, Boolean
from sqlalchemy.sql import func
from app.core.database import Base

class ConsultantProfile(Base):
    __tablename__="consultant_profile"; __table_args__={"schema":"sourcing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="CASCADE"),unique=True,nullable=False)
    organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id",ondelete="SET NULL")); display_name=Column(String(160),nullable=False)
    specialisations=Column(Text,nullable=False,default=""); regions=Column(Text,nullable=False,default=""); verification_status=Column(String(24),nullable=False,default="pending")
    commission_rate=Column(Numeric(5,2),nullable=False,default=0); is_active=Column(Boolean,nullable=False,default=True); created_at=Column(DateTime(timezone=True),server_default=func.now())

class SourcingRequest(Base):
    __tablename__="sourcing_request"; __table_args__={"schema":"sourcing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id",ondelete="CASCADE"),nullable=False,index=True)
    job_requirement_id=Column(BigInteger,ForeignKey("jobs.job_requirement.id",ondelete="CASCADE"),nullable=False); created_by=Column(BigInteger,ForeignKey("identity.user_account.id"),nullable=False)
    title=Column(String(180),nullable=False); target_hires=Column(BigInteger,nullable=False,default=1); deadline=Column(DateTime(timezone=True)); fee_per_hire=Column(Numeric(12,2)); currency=Column(String(3),nullable=False,default="INR")
    status=Column(String(20),nullable=False,default="open"); created_at=Column(DateTime(timezone=True),server_default=func.now())

class ConsultantRequest(Base):
    __tablename__="consultant_request"; __table_args__={"schema":"sourcing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); sourcing_request_id=Column(BigInteger,ForeignKey("sourcing.sourcing_request.id",ondelete="CASCADE"),nullable=False)
    consultant_profile_id=Column(BigInteger,ForeignKey("sourcing.consultant_profile.id",ondelete="CASCADE"),nullable=False); status=Column(String(20),nullable=False,default="invited")
    accepted_at=Column(DateTime(timezone=True)); created_at=Column(DateTime(timezone=True),server_default=func.now())

class SourcingSubmission(Base):
    __tablename__="sourcing_submission"; __table_args__={"schema":"sourcing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); sourcing_request_id=Column(BigInteger,ForeignKey("sourcing.sourcing_request.id",ondelete="CASCADE"),nullable=False)
    consultant_profile_id=Column(BigInteger,ForeignKey("sourcing.consultant_profile.id"),nullable=False); candidate_profile_id=Column(BigInteger,ForeignKey("profile.candidate_profile.id"),nullable=False)
    note=Column(Text); status=Column(String(24),nullable=False,default="submitted"); external_candidate_ref=Column(String(180)); created_at=Column(DateTime(timezone=True),server_default=func.now())

class OutreachEvent(Base):
    __tablename__="outreach_event"; __table_args__={"schema":"sourcing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); consultant_profile_id=Column(BigInteger,ForeignKey("sourcing.consultant_profile.id"),nullable=False)
    candidate_profile_id=Column(BigInteger,ForeignKey("profile.candidate_profile.id"),nullable=False); channel=Column(String(24),nullable=False); message=Column(Text)
    status=Column(String(24),nullable=False,default="queued"); sent_at=Column(DateTime(timezone=True)); created_at=Column(DateTime(timezone=True),server_default=func.now())


class ConsultantCommission(Base):
    __tablename__="consultant_commission"; __table_args__={"schema":"sourcing"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); submission_id=Column(BigInteger,ForeignKey("sourcing.sourcing_submission.id"),nullable=False,unique=True)
    consultant_profile_id=Column(BigInteger,ForeignKey("sourcing.consultant_profile.id"),nullable=False); amount=Column(Numeric(12,2),nullable=False)
    currency=Column(String(3),nullable=False,default="INR"); status=Column(String(20),nullable=False,default="pending"); created_at=Column(DateTime(timezone=True),server_default=func.now())
