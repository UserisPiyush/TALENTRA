from sqlalchemy import Column, BigInteger, String, Text, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base

class IntegrationEvent(Base):
    __tablename__="integration_event"; __table_args__=(UniqueConstraint("provider_code","external_event_id",name="uq_integration_provider_event"),UniqueConstraint("idempotency_key",name="uq_integration_idempotency"),{"schema":"integration"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); provider_code=Column(String(60),nullable=False); event_type=Column(String(100),nullable=False)
    external_event_id=Column(String(180),nullable=False); idempotency_key=Column(String(180),nullable=False); payload_hash=Column(String(64),nullable=False); payload_json=Column(JSONB,nullable=False,default=dict)
    status=Column(String(20),nullable=False,default="received"); failure_reason=Column(Text); received_at=Column(DateTime(timezone=True),server_default=func.now()); processed_at=Column(DateTime(timezone=True))

class SyncCheckpoint(Base):
    __tablename__="sync_checkpoint"; __table_args__=(UniqueConstraint("provider_code","entity_type","direction",name="uq_sync_checkpoint"),{"schema":"integration"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); provider_code=Column(String(60),nullable=False); entity_type=Column(String(60),nullable=False); direction=Column(String(20),nullable=False)
    cursor_value=Column(Text); status=Column(String(20),nullable=False,default="pending"); last_success_at=Column(DateTime(timezone=True)); last_attempt_at=Column(DateTime(timezone=True)); error_summary=Column(Text)
