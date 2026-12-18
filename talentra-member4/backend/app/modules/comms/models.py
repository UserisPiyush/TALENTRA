from sqlalchemy import Column, BigInteger, String, Text, DateTime, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from app.core.database import Base

class NotificationPreference(Base):
    __tablename__="notification_preference"; __table_args__=(UniqueConstraint("user_account_id","channel","event_type",name="uq_notification_preference"),{"schema":"comms"})
    id=Column(BigInteger,primary_key=True,autoincrement=True); user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="CASCADE"),nullable=False,index=True)
    channel=Column(String(20),nullable=False); event_type=Column(String(60),nullable=False); enabled=Column(Boolean,nullable=False,default=True)

class Notification(Base):
    __tablename__="notification"; __table_args__={"schema":"comms"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); user_account_id=Column(BigInteger,ForeignKey("identity.user_account.id",ondelete="CASCADE"),nullable=False,index=True)
    title=Column(String(180),nullable=False); body=Column(Text,nullable=False); category=Column(String(40),nullable=False,default="general")
    channel=Column(String(20),nullable=False,default="in_app"); status=Column(String(20),nullable=False,default="queued"); read_at=Column(DateTime(timezone=True)); delivered_at=Column(DateTime(timezone=True)); created_at=Column(DateTime(timezone=True),server_default=func.now())

class CommunityPost(Base):
    __tablename__="community_post"; __table_args__={"schema":"comms"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); author_user_id=Column(BigInteger,ForeignKey("identity.user_account.id"),nullable=False,index=True)
    title=Column(String(180),nullable=False); body=Column(Text,nullable=False); category=Column(String(40),nullable=False,default="discussion"); visibility=Column(String(20),nullable=False,default="public")
    moderation_status=Column(String(20),nullable=False,default="pending"); created_at=Column(DateTime(timezone=True),server_default=func.now()); updated_at=Column(DateTime(timezone=True),onupdate=func.now())

class CommunityComment(Base):
    __tablename__="community_comment"; __table_args__={"schema":"comms"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); post_id=Column(BigInteger,ForeignKey("comms.community_post.id",ondelete="CASCADE"),nullable=False,index=True)
    author_user_id=Column(BigInteger,ForeignKey("identity.user_account.id"),nullable=False); body=Column(Text,nullable=False); moderation_status=Column(String(20),nullable=False,default="pending"); created_at=Column(DateTime(timezone=True),server_default=func.now())

class FAQ(Base):
    __tablename__="faq"; __table_args__={"schema":"comms"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); question=Column(String(300),nullable=False); answer=Column(Text,nullable=False); category=Column(String(60)); is_published=Column(Boolean,nullable=False,default=True); sort_order=Column(BigInteger,nullable=False,default=0)

class SupportTicket(Base):
    __tablename__="support_ticket"; __table_args__={"schema":"comms"}
    id=Column(BigInteger,primary_key=True,autoincrement=True); requester_user_id=Column(BigInteger,ForeignKey("identity.user_account.id"),nullable=False,index=True)
    subject=Column(String(180),nullable=False); description=Column(Text,nullable=False); category=Column(String(40),nullable=False,default="general"); priority=Column(String(16),nullable=False,default="normal")
    status=Column(String(20),nullable=False,default="open"); assigned_to=Column(BigInteger,ForeignKey("identity.user_account.id")); resolution=Column(Text); created_at=Column(DateTime(timezone=True),server_default=func.now()); updated_at=Column(DateTime(timezone=True),onupdate=func.now())
