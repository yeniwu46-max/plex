"""Idempotent background generation of teacher question drafts."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import uuid
from flask import current_app
from sqlalchemy.exc import IntegrityError
from app.models import db
from app.models.ebook import TrialDraftJob
from app.services.ai_question_generator import AiQuestionGenerator
from app.services.tutor_context import TutorContextError
from app.utils.time import utc_now

workers=ThreadPoolExecutor(max_workers=2,thread_name_prefix='trial-draft')
def view(row):
    return {'request_id':row.request_id,'status':row.status,'questions':row.questions or []}

def execute(app,uid,key,attempt):
    with app.app_context():
        row=db.session.get(TrialDraftJob,(uid,key))
        if not row or row.attempt!=attempt:return
        body=row.options
        try:
            result=AiQuestionGenerator.generate(**body)
            changes={'status':'done','questions':result}
        except Exception:
            db.session.rollback()
            current_app.logger.exception('Trial question generation failed')
            changes={'status':'failed'}
        TrialDraftJob.query.filter_by(user_id=uid,request_id=key,attempt=attempt).update(changes)
        db.session.commit()

def submit(uid,data):
    if not isinstance(data,dict):raise TutorContextError('无效的出题请求')
    try:key=str(uuid.UUID(data.get('request_id','')))
    except (ValueError,TypeError,AttributeError):raise TutorContextError('请求编号需为 UUID')
    keys=data.get('knowledge_keys',[]);types=data.get('question_types',data.get('question_type',['mcq']))
    if isinstance(types,str):types=[types]
    if not isinstance(keys,list) or len(keys)>24 or any(not isinstance(k,str) or len(k)>80 for k in keys):raise TutorContextError('知识点无效')
    if not isinstance(types,list) or not types or any(t not in ('mcq','multiple','coding') for t in types):raise TutorContextError('题型无效')
    count=data.get('count',3);level=data.get('difficulty',60)
    if type(count) is not int or not 1<=count<=20 or type(level) is not int or not 0<=level<=100:raise TutorContextError('题量或难度无效')
    options={'knowledge_keys':keys,'count':count,'question_types':types,'difficulty':level}
    row=db.session.get(TrialDraftJob,(uid,key))
    new=False
    if not row:
        row=TrialDraftJob(user_id=uid,request_id=key,options=options,status='running',attempt=1,started_at=utc_now())
        db.session.add(row)
        try:db.session.commit();new=True
        except IntegrityError:db.session.rollback();row=db.session.get(TrialDraftJob,(uid,key))
    if row.options!=options:raise TutorContextError('同一请求编号的出题内容发生变化',409)
    if not new and (row.status=='failed' or row.status=='running' and row.started_at<utc_now()-timedelta(minutes=5)):
        attempt=row.attempt
        new=bool(TrialDraftJob.query.filter_by(user_id=uid,request_id=key,attempt=attempt,status=row.status).update({'attempt':attempt+1,'started_at':utc_now(),'status':'running'}))
        db.session.commit()
    if new: workers.submit(execute,current_app._get_current_object(),uid,key,row.attempt)
    return view(row)
