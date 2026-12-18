from sqlalchemy import Column, BigInteger, String, Text, Boolean, DateTime, Numeric, ForeignKey, CheckConstraint, Index
from sqlalchemy.sql import func
from app.core.database import Base

class GigWorkerProfile(Base):
    __tablename__ = "gig_worker_profile"; __table_args__ = {"schema": "gig"}
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_account_id = Column(BigInteger, ForeignKey("identity.user_account.id", ondelete="CASCADE"), unique=True, nullable=False)
    headline = Column(String(180)); bio = Column(Text); skills = Column(Text, nullable=False, default="")
    hourly_rate = Column(Numeric(12,2)); currency = Column(String(3), nullable=False, default="INR")
    verification_status = Column(String(24), nullable=False, default="pending")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

class GigAvailability(Base):
    __tablename__ = "gig_availability"; __table_args__ = (CheckConstraint("ends_at > starts_at", name="ck_gig_availability_window"), {"schema":"gig"})
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    worker_profile_id = Column(BigInteger, ForeignKey("gig.gig_worker_profile.id", ondelete="CASCADE"), nullable=False)
    starts_at = Column(DateTime(timezone=True), nullable=False); ends_at = Column(DateTime(timezone=True), nullable=False)
    availability_status = Column(String(20), nullable=False, default="available")

class GigRequest(Base):
    __tablename__ = "gig_request"; __table_args__ = {"schema":"gig"}
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    organisation_id = Column(BigInteger, ForeignKey("organisation.organisation.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by = Column(BigInteger, ForeignKey("identity.user_account.id"), nullable=False)
    title = Column(String(180), nullable=False); description = Column(Text, nullable=False)
    required_skills = Column(Text, nullable=False, default=""); location = Column(String(180))
    starts_at = Column(DateTime(timezone=True), nullable=False); ends_at = Column(DateTime(timezone=True), nullable=False)
    pay_type = Column(String(16), nullable=False, default="fixed"); budget = Column(Numeric(12,2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR"); status = Column(String(20), nullable=False, default="open")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

class GigApplication(Base):
    __tablename__ = "gig_application"; __table_args__ = (Index("uq_gig_application_worker_request", "gig_request_id", "worker_profile_id", unique=True), {"schema":"gig"})
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    gig_request_id = Column(BigInteger, ForeignKey("gig.gig_request.id", ondelete="CASCADE"), nullable=False)
    worker_profile_id = Column(BigInteger, ForeignKey("gig.gig_worker_profile.id", ondelete="CASCADE"), nullable=False)
    cover_note = Column(Text); proposed_amount = Column(Numeric(12,2)); status = Column(String(20), nullable=False, default="submitted")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

class GigAssignment(Base):
    __tablename__ = "gig_assignment"; __table_args__ = (CheckConstraint("ends_at > starts_at", name="ck_gig_assignment_window"), {"schema":"gig"})
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    gig_request_id = Column(BigInteger, ForeignKey("gig.gig_request.id"), nullable=False)
    worker_profile_id = Column(BigInteger, ForeignKey("gig.gig_worker_profile.id"), nullable=False)
    starts_at = Column(DateTime(timezone=True), nullable=False); ends_at = Column(DateTime(timezone=True), nullable=False)
    agreed_amount = Column(Numeric(12,2), nullable=False); currency = Column(String(3), nullable=False, default="INR")
    status = Column(String(20), nullable=False, default="assigned"); external_fulfilment_ref = Column(String(180))


class GigEarningSnapshot(Base):
    __tablename__ = "gig_earning_snapshot"; __table_args__ = {"schema": "gig"}
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    assignment_id = Column(BigInteger, ForeignKey("gig.gig_assignment.id", ondelete="CASCADE"), nullable=False)
    external_snapshot_ref = Column(String(180), nullable=False, unique=True)
    gross_amount = Column(Numeric(12,2), nullable=False)
    platform_fee = Column(Numeric(12,2), nullable=False, default=0)
    net_amount = Column(Numeric(12,2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    payout_status = Column(String(20), nullable=False, default="pending")
    captured_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
