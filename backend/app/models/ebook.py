from .base import db
from app.utils.time import utc_now


class BookEvent(db.Model):
    __tablename__ = 'ebook_events'
    __table_args__ = (db.UniqueConstraint('user_id', 'event_key', name='uq_ebook_user_event'),)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    event_key = db.Column(db.String(160), nullable=False)
    kind = db.Column(db.String(24), nullable=False)
    section = db.Column(db.String(140), nullable=False)
    target = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)


class TrialDraftJob(db.Model):
    __tablename__ = 'trial_draft_jobs'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    request_id = db.Column(db.String(36), primary_key=True)
    options = db.Column(db.JSON, nullable=False)
    questions = db.Column(db.JSON)
    status = db.Column(db.String(16), nullable=False)
    attempt = db.Column(db.Integer, nullable=False)
    started_at = db.Column(db.DateTime, nullable=False)


class BookPlan(db.Model):
    __tablename__ = 'ebook_plans'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    content = db.Column(db.JSON, nullable=False)
