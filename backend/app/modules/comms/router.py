from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.modules.member4_shared.common import actor_id
from .models import Notification,NotificationPreference,CommunityPost,CommunityComment,FAQ,SupportTicket
router=APIRouter(prefix="/comms",tags=["Notifications & Community"])
class PreferenceIn(BaseModel): channel:str; event_type:str; enabled:bool=True
class PostIn(BaseModel): title:str=Field(min_length=3,max_length=180); body:str=Field(min_length=1); category:str="discussion"
class CommentIn(BaseModel): body:str=Field(min_length=1)
class TicketIn(BaseModel): subject:str; description:str; category:str="general"; priority:str="normal"
@router.get("/notifications")
def notifications(db:Session=Depends(get_db),user=Depends(get_current_user)):
 rows=db.query(Notification).filter_by(user_account_id=actor_id(user)).order_by(Notification.created_at.desc()).limit(100).all()
 return [{"id":n.id,"title":n.title,"body":n.body,"category":n.category,"status":n.status,"read":n.read_at is not None,"created_at":n.created_at} for n in rows]
@router.patch("/notifications/{notification_id}/read")
def mark_read(notification_id:int,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=db.query(Notification).filter_by(id=notification_id,user_account_id=actor_id(user)).first()
 if not row: raise HTTPException(404,"Notification not found")
 row.read_at=datetime.now(timezone.utc); row.status="read"; db.commit(); return {"id":row.id,"read":True}
@router.put("/preferences")
def set_preference(d:PreferenceIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=db.query(NotificationPreference).filter_by(user_account_id=actor_id(user),channel=d.channel,event_type=d.event_type).first()
 if row: row.enabled=d.enabled
 else: row=NotificationPreference(user_account_id=actor_id(user),**d.model_dump()); db.add(row)
 db.commit(); return {"channel":d.channel,"event_type":d.event_type,"enabled":d.enabled}
@router.get("/preferences")
def preferences(db:Session=Depends(get_db),user=Depends(get_current_user)):
 return [{"channel":p.channel,"event_type":p.event_type,"enabled":p.enabled} for p in db.query(NotificationPreference).filter_by(user_account_id=actor_id(user)).all()]
@router.post("/community/posts")
def create_post(d:PostIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=CommunityPost(author_user_id=actor_id(user),**d.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"moderation_status":row.moderation_status}
@router.get("/community/posts")
def list_posts(db:Session=Depends(get_db)):
 rows=db.query(CommunityPost).filter_by(moderation_status="approved",visibility="public").order_by(CommunityPost.created_at.desc()).limit(100).all()
 return [{"id":p.id,"author_user_id":p.author_user_id,"title":p.title,"body":p.body,"category":p.category,"created_at":p.created_at} for p in rows]
@router.post("/community/posts/{post_id}/comments")
def comment(post_id:int,d:CommentIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 if not db.query(CommunityPost).filter_by(id=post_id,moderation_status="approved").first(): raise HTTPException(404,"Post not found")
 row=CommunityComment(post_id=post_id,author_user_id=actor_id(user),body=d.body); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"moderation_status":row.moderation_status}
@router.get("/faqs")
def faqs(db:Session=Depends(get_db)):
 return [{"id":f.id,"question":f.question,"answer":f.answer,"category":f.category} for f in db.query(FAQ).filter_by(is_published=True).order_by(FAQ.sort_order).all()]
@router.post("/support/tickets")
def create_ticket(d:TicketIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
 row=SupportTicket(requester_user_id=actor_id(user),**d.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"status":row.status}
@router.get("/support/tickets/me")
def my_tickets(db:Session=Depends(get_db),user=Depends(get_current_user)):
 return [{"id":t.id,"subject":t.subject,"priority":t.priority,"status":t.status,"created_at":t.created_at} for t in db.query(SupportTicket).filter_by(requester_user_id=actor_id(user)).order_by(SupportTicket.created_at.desc()).all()]

class NotificationIn(BaseModel):
    user_account_id:int
    title:str
    body:str
    category:str="general"
    channel:str="in_app"
@router.post("/notifications")
def send_notification(d:NotificationIn,db:Session=Depends(get_db),user=Depends(get_current_user)):
    from app.modules.member4_shared.common import require_any_role
    require_any_role(user,"admin","platform_admin","organisation_admin","recruiter")
    pref=db.query(NotificationPreference).filter_by(user_account_id=d.user_account_id,channel=d.channel,event_type=d.category).first()
    if pref and not pref.enabled: return {"status":"suppressed_by_preference"}
    row=Notification(user_account_id=d.user_account_id,title=d.title,body=d.body,category=d.category,channel=d.channel,status="queued")
    db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"status":"queued"}

@router.patch("/community/posts/{post_id}/moderation")
def moderate_post(post_id:int,status:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    from app.modules.member4_shared.common import require_any_role
    require_any_role(user,"admin","platform_admin","moderator")
    row=db.query(CommunityPost).filter_by(id=post_id).first()
    if not row: raise HTTPException(404,"Post not found")
    if status not in {"approved","rejected","pending"}: raise HTTPException(422,"Invalid moderation status")
    row.moderation_status=status; db.commit(); return {"id":row.id,"moderation_status":status}

@router.patch("/support/tickets/{ticket_id}")
def update_ticket(ticket_id:int,status:str,resolution:str|None=None,db:Session=Depends(get_db),user=Depends(get_current_user)):
    from app.modules.member4_shared.common import require_any_role
    require_any_role(user,"admin","platform_admin","support_agent")
    row=db.query(SupportTicket).filter_by(id=ticket_id).first()
    if not row: raise HTTPException(404,"Ticket not found")
    if status not in {"open","in_progress","waiting_for_user","resolved","closed"}: raise HTTPException(422,"Invalid ticket status")
    row.status=status; row.resolution=resolution; db.commit(); return {"id":row.id,"status":row.status}

@router.post("/faqs")
def create_faq(question:str,answer:str,category:str|None=None,db:Session=Depends(get_db),user=Depends(get_current_user)):
    from app.modules.member4_shared.common import require_any_role
    require_any_role(user,"admin","platform_admin","support_agent")
    row=FAQ(question=question,answer=answer,category=category); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"published":row.is_published}
