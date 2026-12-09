import uuid
from unittest.mock import patch
from app.models import User, db
from test_counterexample_gates import auth
from test_learner_state import app


def test_ebook_scope_idempotency_and_plan(app):
    client=app.test_client()
    student=auth(app,'student')
    teacher=auth(app)
    admin=auth(app,'admin')
    event={'key':'read:binary:1','kind':'read','section':'chapter_searching/binary_search','target':''}
    for _ in range(2):assert client.post('/api/v1/ebook/events',json=event,headers=student).status_code==200
    assert client.post('/api/v1/ebook/events',json={**event,'target':'other'},headers=student).status_code==409
    url='/api/v1/ebook/overview'
    assert client.get(url,headers=student).status_code==403
    assert client.get(url,headers=teacher).json['data']['sections']==1
    with app.app_context():
        db.session.get(User,app.config['TEST_STUDENT']).class_id=None
        db.session.commit()
    assert client.get(url,headers=teacher).json['data']['active']==0
    assert client.get(url,headers=admin).json['data']['active']==1
    plan={'goal':'二分查找','minutes':20,'steps':[{'title':'观察区间','section':event['section'],'done':False}]}
    for _ in range(2):assert client.put('/api/v1/ebook/plan',json=plan,headers=student).status_code==200
    assert client.get('/api/v1/ebook/plan',headers=student).json['data']['plan']==plan


def test_draft_job_resume_ownership_and_conflict(app):
    client=app.test_client()
    ep='/api/v1/teacher/trials/question-jobs'
    entry={'request_id':str(uuid.uuid4()),'knowledge_keys':['loop-for'],'count':1}
    with patch('app.services.trial_question_jobs.workers.submit') as submit:
        for _ in range(2):
            assert client.post(ep,json=entry,headers=auth(app)).status_code==202
        assert submit.call_count==1
        assert client.post(ep,json={**entry,'count':2},headers=auth(app)).status_code==409
        assert client.get(ep+'/'+entry['request_id'],headers=auth(app,'admin')).status_code==404
        assert client.get(ep+'/'+entry['request_id'],headers=auth(app,'student')).status_code==403
