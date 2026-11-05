"""Native index failures and slow model providers must leave usable responses."""
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import requests

from app import create_app  # Initialize application imports before agents.
from app.services.ai_question_generator import AiQuestionGenerator
from app.services.knowledge.providers.vector_store import build_vector_store
from app.services.knowledge.retrieval_service import RetrievalService
from app.services.knowledge.schemas import GraphContext, GraphNode, LearnerContext
from test_learner_state import app
from test_knowledge_access import materials
from test_tutor_context import headers
from test_chat_stream import parse_sse


PanicException = type('PanicException', (BaseException,), {'__module__': 'pyo3_runtime'})


@pytest.mark.parametrize('failure', [PanicException('broken index'), RuntimeError('unavailable')])
def test_auto_vector_backend_recovers_without_deleting_index(tmp_path, monkeypatch, failure):
    monkeypatch.setenv('VECTOR_BACKEND', '')
    monkeypatch.setenv('VECTOR_STORE_PATH', str(tmp_path))
    old = tmp_path / 'chroma' / 'index.bin'
    old.parent.mkdir(); old.write_bytes(b'preserve existing data')
    monkeypatch.setitem(sys.modules, 'chromadb', SimpleNamespace(PersistentClient=Mock(side_effect=failure)))
    store = build_vector_store()
    assert store.backend == 'local'
    assert old.read_bytes() == b'preserve existing data'


def test_explicit_chroma_failure_is_an_ordinary_error(tmp_path, monkeypatch):
    monkeypatch.setenv('VECTOR_BACKEND', 'chroma')
    monkeypatch.setenv('VECTOR_STORE_PATH', str(tmp_path))
    monkeypatch.setitem(sys.modules, 'chromadb', SimpleNamespace(PersistentClient=Mock(side_effect=PanicException())))
    with pytest.raises(RuntimeError, match='Chroma persistent index'):
        build_vector_store()


@pytest.mark.parametrize('failure', [KeyboardInterrupt(), SystemExit()])
def test_vector_recovery_does_not_swallow_process_signals(tmp_path, monkeypatch, failure):
    monkeypatch.setenv('VECTOR_BACKEND', '')
    monkeypatch.setenv('VECTOR_STORE_PATH', str(tmp_path))
    monkeypatch.setitem(sys.modules, 'chromadb', SimpleNamespace(PersistentClient=Mock(side_effect=failure)))
    with pytest.raises(type(failure)):
        build_vector_store()


@pytest.mark.parametrize('failure_stage', ['init', 'embedding', 'search', 'evidence'])
def test_vector_outage_keeps_authorized_lexical_and_graph_evidence(app, failure_stage):
    with app.app_context():
        materials(app)
        vector = Mock()
        vector.embedding.embed_query.return_value = [1., 0.]
        vector.search_vector.return_value = []
        vector.store.get.return_value = {}
        if failure_stage == 'embedding':
            vector.embedding.embed_query.side_effect = requests.ReadTimeout()
        elif failure_stage == 'search':
            vector.search_vector.side_effect = RuntimeError('store unavailable')
        elif failure_stage == 'evidence':
            vector.store.get.side_effect = RuntimeError('store unavailable')
        graph = GraphContext(focus_ids=['loop-for'], nodes=[GraphNode('loop-for', '循环', 'concept', 'focus', 0, 1.)])
        factory = Mock(side_effect=RuntimeError('init failed')) if failure_stage == 'init' else Mock(return_value=vector)
        with patch('app.services.knowledge.retrieval_service.VectorService', factory), \
             patch('app.services.knowledge.graph_service.GraphService.expand', return_value=graph):
            result = RetrievalService().retrieve('循环 边界', LearnerContext(app.config['TEST_STUDENT']))
        assert {c.chunk_id for c in result.candidates} == {'public', 'own'}
        assert result.channel_stats['lexical'] > 0
        assert result.channel_stats['graph'] > 0
        assert all('vector_abs' not in c.score_breakdown for c in result.candidates)


def test_trial_fallback_uses_remaining_budget_and_shared_transport(monkeypatch):
    monkeypatch.setenv('DEEPSEEK_TRIAL_GEN_API_KEY', 'test-key')
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key-2')
    response = Mock()
    response.json.return_value = {'choices': [{'message': {'content': '[{"stem":"Python?","options":["A","B"],"correct_index":0}]'}}]}
    with patch('app.services.ai_question_generator.time.monotonic', side_effect=[0, 0, 30]), \
         patch('app.services.ai_question_generator.direct_post', side_effect=[requests.ReadTimeout(), response]) as post:
        items = AiQuestionGenerator.generate(['intro'], 1)
    assert len(items) == 1
    assert post.call_count == 2
    assert post.call_args_list[0].kwargs['timeout'] == (3, 30)
    assert post.call_args_list[1].kwargs['timeout'] == (3, 5)


def test_trial_skips_provider_when_budget_exhausted(monkeypatch):
    monkeypatch.setenv('DEEPSEEK_TRIAL_GEN_API_KEY', 'test-key')
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key-2')
    with patch('app.services.ai_question_generator.time.monotonic', side_effect=[0, 0, 39]), \
         patch('app.services.ai_question_generator.direct_post', side_effect=requests.ReadTimeout()) as post:
        assert AiQuestionGenerator._llm_generate(['intro'], 2, ['mcq'], 60) is None
    assert post.call_count == 1


def test_profile_enrichment_keeps_flask_context(app):
    from flask import current_app
    calls = []

    def chat(*args, **kwargs):
        assert current_app._get_current_object() is app
        calls.append(kwargs)
        return {'profile': {}, 'assistant_reply': '已理解', 'backend': 'llm' if len(calls) == 2 else 'local_rules'}

    with patch('app.routes.student_profile.StudentProfileService.chat', side_effect=chat), \
         patch('app.routes.student_profile._profile_reply_stream', return_value=iter([])):
        response = app.test_client().post('/api/v1/student/profile/chat/stream',
            headers=headers(app), json={'message': '我想学习 Python 列表', 'confirm_changes': False})
        events = parse_sse(response.data)
    assert len(calls) == 2
    assert calls[-1]['llm_timeout'] == 4.0
    done = next(e for e in events if e['type'] == 'done')
    assert done['result']['backend'] == 'llm'
    assert not any(e.get('stage') == 'fallback' for e in events)


def test_smart_review_returns_partial_results_without_publishing_deferred_items(app):
    from app.models import db
    from app.models.personalized_resource import ResourceGenerationTask, PersonalizedLearningResource
    from app.services.personalized_resource import PersonalizedResourceService
    clock = [0.0]
    with app.app_context():
        for i in range(2):
            task_id = f'review-budget-{i}'
            db.session.add(ResourceGenerationTask(task_id=task_id, user_id=app.config['TEST_STUDENT'], knowledge_key='loop'))
            db.session.flush()
            db.session.add(PersonalizedLearningResource(user_id=app.config['TEST_STUDENT'],
                generation_task_id=task_id, knowledge_key='loop', knowledge_label='循环',
                resource_type='lesson_document', title='讲义', content={},
                recommendation_reason='练习', review_status='pending_review'))
        db.session.commit()

        def review(**kwargs):
            assert 0 < kwargs['timeout_seconds'] <= 12
            clock[0] = 36
            return {'decision': 'auto_approve', 'is_anomaly': False}

        with patch('app.services.personalized_resource.time.monotonic', side_effect=lambda: clock[0]), \
             patch('app.services.personalized_resource.ResourceCourseEvidence.resource_current', return_value=True), \
             patch.object(PersonalizedResourceService, '_resolve_bundle_for_resource', return_value={}), \
             patch('agents.resource_review_agent.review_generated_resource', side_effect=review) as remote:
            result = PersonalizedResourceService.smart_review(app.config['TEST_TEACHER'])
        assert remote.call_count == 1
        assert result['approved_count'] == result['remaining_count'] == 1
        assert PersonalizedLearningResource.query.filter_by(review_status='pending_review').count() == 1
