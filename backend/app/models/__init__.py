"""数据库模型"""
from .learner_state import LearningEvent, LearnerState, LearnerConceptState, LearnerStateChange, TutorDisplayReceipt
from .learner_misconception import LearnerMisconception, LearnerMisconceptionEvidence
from .base import BaseModel, db
from .tutor_guidance import TutorGuidanceTurn

from .ebook import BookEvent, BookPlan
from .user import User
from .role import Role
from .permission import Permission
from .role_permission import role_permissions
from .class_model import Class
from .achievement import Achievement
from .user_achievement import UserAchievement
from .points_log import PointsLog
from .ranking_cache import RankingCache
from .daily_quest import DailyQuest, UserDailyQuest
from .trial import Trial, TrialParticipation
from .trial_question import TrialQuestion, TrialQuestionProgress
from .emergency_mission import EmergencyMissionSession, EmergencyMissionQuestion
from .system_setting import SystemSetting
from .teacher_trial_template import TeacherTrialTemplate
from .system_announcement import SystemAnnouncement
from .student_notification import StudentNotification
from .class_change_request import ClassChangeRequest
from .class_enrollment_request import ClassEnrollmentRequest
from .student_mistake import StudentMistake
from .learning_resource import LearningResource
from .student_profile import (
    StudentProfile, StudentProfileHistory, StudentProfileSuggestion,
    StudentProfileDiagnostic, LearningAdaptation,
)
from .personalized_resource import PersonalizedLearningResource, ResourceGenerationTask
from .trial_comment import TrialComment, TrialCommentLike
from .problem_bank import (
    KnowledgeNode,
    Problem,
    ProblemLegacyQuestMap,
    ProblemSubmission,
    ProblemTag,
    ProblemTagMap,
)
from .knowledge_graph import KnowledgeConcept, KnowledgeRelation
from .knowledge_document import KnowledgeDocument, KnowledgeChunk, KnowledgeIndexJob
from .rag_query_log import RagQueryLog
from .store import StoreProduct, StoreProductProblem, UserEntitlement, UserChallengeProgress, StoreOrder

from .auth_security import AuthSessionState, AuthToken, AuthRateLimit, OAuthIdentity
from .onboarding import StudentOnboarding, AdventurerCounter, UserAppearance
from .tutor_context import TutorCodeRun
from .tutor_session import TutorSession, TutorTurn
from .counterexample import (CounterexampleSpec, CounterexampleChallenge, CounterexampleVersion,
    CounterexampleValidation, CounterexampleAttempt, CounterexampleExplanationReview, CounterexampleGenerationTask,
    CounterexampleGenerationCall)

from .ai_runtime import AiRuntimeLock, TutorRequestAttempt, TutorRequestCancellation, AiModelCall
from .rag_runtime import RagRequest, RagRequestAttempt

__all__ = [
    'CounterexampleSpec', 'CounterexampleChallenge', 'CounterexampleVersion', 'CounterexampleValidation',
    'CounterexampleAttempt', 'CounterexampleExplanationReview', 'CounterexampleGenerationTask', 'CounterexampleGenerationCall',
    'LearnerMisconception', 'LearnerMisconceptionEvidence',
    'LearningEvent', 'LearnerState', 'LearnerConceptState', 'LearnerStateChange', 'TutorDisplayReceipt',
    'StudentOnboarding', 'AdventurerCounter', 'UserAppearance',
    'AuthSessionState', 'AuthToken', 'AuthRateLimit', 'OAuthIdentity',
    'db',
    'BaseModel',
    'User',
    'Role',
    'Permission',
    'role_permissions',
    'Class',
    'Achievement',
    'UserAchievement',
    'PointsLog',
    'RankingCache',
    'DailyQuest',
    'UserDailyQuest',
    'Trial',
    'TrialParticipation',
    'TrialQuestion',
    'TrialQuestionProgress',
    'EmergencyMissionSession',
    'EmergencyMissionQuestion',
    'SystemSetting',
    'TeacherTrialTemplate',
    'SystemAnnouncement',
    'StudentNotification',
    'ClassChangeRequest',
    'ClassEnrollmentRequest',
    'StudentMistake',
    'LearningResource',
    'StudentProfile',
    'StudentProfileHistory',
    'StudentProfileSuggestion',
    'StudentProfileDiagnostic',
    'LearningAdaptation',
    'PersonalizedLearningResource',
    'ResourceGenerationTask',
    'TrialComment',
    'TrialCommentLike',
    'KnowledgeNode',
    'Problem',
    'ProblemLegacyQuestMap',
    'ProblemSubmission',
    'ProblemTag',
    'ProblemTagMap',
    'KnowledgeConcept',
    'KnowledgeRelation',
    'KnowledgeDocument',
    'KnowledgeChunk',
    'KnowledgeIndexJob',
    'RagQueryLog',
    'StoreProduct',
    'StoreProductProblem',
    'UserEntitlement',
    'UserChallengeProgress',
    'StoreOrder',
]

from .student_practice import PracticeAttempt, QuestionFavorite, MockExam
