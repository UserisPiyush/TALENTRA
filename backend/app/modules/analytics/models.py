from sqlalchemy import Column, BigInteger, String, Date, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base

class AnalyticsEvent(Base):
    __tablename__="analytics_event"; __table_args__={"schema":"analytics"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,ForeignKey("organisation.organisation.id",ondelete="SET NULL"),index=True); actor_user_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="SET NULL"))
    event_name=Column(String(80),nullable=False,index=True); entity_type=Column(String(60)); entity_id=Column(String(100)); properties_json=Column(JSONB,nullable=False,default=dict)
    occurred_at=Column(DateTime(timezone=True),server_default=func.now(),nullable=False,index=True)

class DailyOrganisationMetric(Base):
    __tablename__="daily_organisation_metric"; __table_args__={"schema":"analytics"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); organisation_id=Column(BigInteger,nullable=False,index=True); metric_date=Column(Date,nullable=False,index=True)
    metric_name=Column(String(80),nullable=False); metric_value=Column(Numeric(18,2),nullable=False); dimensions_json=Column(JSONB,nullable=False,default=dict)
