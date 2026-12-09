"""Student-owned textbook records and class-scoped observations."""
from collections import Counter
from datetime import date, datetime, time
import re
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from app.models import Class, User, db
from app.models.ebook import BookEvent, BookPlan
from app.utils.decorators import role_required
from app.utils.response import error_response, success_response

ebook_bp = Blueprint('ebook', __name__, url_prefix='/api/v1/ebook')
LABELS = {'read':'阅读', 'start':'开始实验', 'complete':'完成实验', 'correct':'答对', 'incorrect':'答错'}
SECTION = re.compile(r'[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*')
def identity():
    return int(get_jwt_identity())


@ebook_bp.post('/events')
@jwt_required()
@role_required('student')
def record_event():
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return error_response('事件格式无效')
    key, kind, section, target = (body.get(k) for k in ('key','kind','section','target'))
    if not all(isinstance(x,str) for x in (key,kind,section,target)) or not 1 <= len(key) <= 160 or kind not in LABELS or len(section)>140 or not SECTION.fullmatch(section) or len(target)>100:
        return error_response('无效的教材事件')
    uid = identity()
    row = BookEvent(user_id=uid,event_key=key,kind=kind,section=section,target=target)
    db.session.add(row)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        previous = BookEvent.query.filter_by(user_id=uid,event_key=key).first()
        if not previous or (previous.kind,previous.section,previous.target)!=(kind,section,target):
            return error_response('事件编号已用于其他操作',40901,None,409)
    return success_response({'saved':True})


@ebook_bp.route('/plan', methods=['GET','PUT'])
@jwt_required()
@role_required('student')
def plan():
    uid = identity()
    existing = db.session.get(BookPlan,uid)
    if request.method == 'GET':
        recent = BookEvent.query.filter_by(user_id=uid).order_by(BookEvent.id.desc()).limit(300).all()
        return success_response({'plan':existing.content if existing else None,
            'visited':list(dict.fromkeys(e.section for e in recent if e.kind=='read')),
            'review':list(dict.fromkeys(e.section for e in recent if e.kind=='incorrect'))})
    body = request.get_json(silent=True)
    if not isinstance(body,dict) or not isinstance(body.get('goal'),str) or len(body['goal'])>120 or type(body.get('minutes')) is not int or not 5<=body['minutes']<=120:
        return error_response('请填写目标与 5–120 分钟的学习时间')
    steps = body.get('steps')
    if not isinstance(steps,list) or not 1<=len(steps)<=8 or any(not isinstance(s,dict) or not isinstance(s.get('title'),str) or not 1<=len(s['title'])<=120 or not isinstance(s.get('section'),str) or len(s['section'])>140 or not SECTION.fullmatch(s['section']) or type(s.get('done')) is not bool for s in steps):
        return error_response('学习步骤无效')
    content = {'goal':body['goal'],'minutes':body['minutes'],'steps':[{k:s[k] for k in ('title','section','done')} for s in steps]}
    if existing: existing.content=content
    else: db.session.add(BookPlan(user_id=uid,content=content))
    try: db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response('计划已在其他页面创建，请重新载入',40901,None,409)
    return success_response(content)


@ebook_bp.get('/overview')
@jwt_required()
@role_required('admin','teacher')
def overview():
    actor = db.session.get(User,identity())
    classes = Class.query
    query = db.session.query(BookEvent,User).join(User,User.id==BookEvent.user_id)
    if actor.role.name=='teacher':
        classes=classes.filter_by(teacher_id=actor.id)
        query=query.join(Class,Class.id==User.class_id).filter(Class.teacher_id==actor.id)
    class_id=request.args.get('class_id',type=int)
    student_id=request.args.get('student_id',type=int)
    if class_id: query=query.filter(User.class_id==class_id)
    if student_id: query=query.filter(User.id==student_id)
    since=request.args.get('since')
    if since:
        try: start=datetime.combine(date.fromisoformat(since),time.min)
        except ValueError: return error_response('日期无效')
        query=query.filter(BookEvent.created_at>=start)
    chapters=set()
    students={}
    difficult=Counter()
    timeline=[]
    started=set()
    completed=set()
    reads=set()
    for event,user in query.order_by(BookEvent.created_at.desc(),BookEvent.id.desc()).yield_per(300):
        chapter=event.section.split('/')[0]
        chapters.add(chapter)
        if request.args.get('chapter') and chapter!=request.args['chapter']: continue
        key=(user.id,event.section,event.target)
        entry=students.setdefault(user.id,{'id':user.id,'name':user.real_name or user.username,'sections':0,'completed':0,'last':event.created_at.isoformat(timespec='minutes')})
        if event.kind=='read' and key not in reads:
            entry['sections']+=1
            reads.add(key)
        if event.kind in ('start','complete'): started.add(key)
        if event.kind=='complete' and key not in completed:
            completed.add(key)
            entry['completed']+=1
        if event.kind=='incorrect': difficult[event.target]+=1
        if student_id and len(timeline)<100:
            timeline.append({'id':event.id,'time':event.created_at.isoformat(timespec='minutes'),'label':LABELS[event.kind],'section':event.section})
    return success_response({'classes':[{'id':c.id,'name':c.name} for c in classes.order_by(Class.name)],
        'chapters':sorted(chapters),'active':len(students),'sections':len(reads),'started':len(started),'completed':len(completed),
        'students':list(students.values()),'difficult':[{'target':k,'count':n} for k,n in difficult.most_common(8)],'timeline':timeline})
