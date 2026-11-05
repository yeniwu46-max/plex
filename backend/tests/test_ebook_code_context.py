import pytest
from app.services.code_context import validate_code_context, code_material
from app.services.ebook_code_chat import MessengerChatService as Chat
import app.services.ebook_code_chat as module


def context():
    return {'code': '# line\n' * 160 + 'print("TAIL_SENTINEL")', 'version': 'v-test', 'language': 'python', 'file': 'test.py'}


def test_full_tail_and_limits():
    value = validate_code_context(context())
    assert 'TAIL_SENTINEL' in code_material(value)
    assert validate_code_context(None) is None
    for invalid in [[], {}, {'code': 'x' * 20001, 'version': 'v'}, {'code': 'x', 'version': ''}]:
        with pytest.raises(ValueError):
            validate_code_context(invalid)


def test_merged_entry_keeps_reviewed_chat_and_explicit_code_context_separate(monkeypatch):
    from app.services.messenger_chat import MessengerChatService as Entry
    from app.services.messenger_tutoring import MessengerTutoring
    monkeypatch.setattr(MessengerTutoring, 'prepare', lambda user, body: body)
    monkeypatch.setattr(MessengerTutoring, 'answer', lambda *args, **kwargs: {'reply': 'reviewed'})
    received = []
    monkeypatch.setattr(Chat, 'chat', lambda *args, **kwargs: received.append(kwargs) or {'reply': 'code'})
    assert Entry.chat(1, 'explain loops')['reply'] == 'reviewed'
    assert Entry.chat(1, 'explain code', code_context=context())['reply'] == 'code'
    assert received[0]['code_context']['code'].endswith('print("TAIL_SENTINEL")')


@pytest.mark.parametrize('provider', ['_deepseek_reply', '_spark_reply', '_xfyun_agent_reply'])
def test_provider_receives_full_material(monkeypatch, provider):
    received = []
    reply = '这段 Python 代码末尾使用 print 输出结果，逐行检查列表索引和循环终止条件可以定位问题。'
    monkeypatch.setattr(Chat, '_student_context_light', lambda *a: ({}, 'system', False))
    monkeypatch.setattr(Chat, '_student_context', lambda *a: ({}, 'system', False))
    monkeypatch.setattr(Chat, '_is_low_quality_reply', lambda *a: False)
    monkeypatch.setattr(module, 'messenger_provider', lambda: ('fake', 'http://test', 'test'))
    class Response:
        def raise_for_status(self): pass
        def json(self): return {'choices': [{'message': {'content': reply}}]}
    def post(*args, **kwargs):
        received.append(kwargs['json']['messages'])
        return Response()
    monkeypatch.setattr(module, 'direct_post', post)
    monkeypatch.setattr(Chat, '_spark_messenger_enabled', lambda: True)
    monkeypatch.setattr(Chat, '_xfyun_recently_failed', lambda: False)
    monkeypatch.setattr(module.XfyunAgentService, 'configured', lambda: True)
    def spark(system, user, **kwargs):
        received.append(user)
        return reply
    def agent(**kwargs):
        received.append(kwargs['message'])
        return reply
    monkeypatch.setattr(module.IflytekSparkService, 'chat_text', spark)
    monkeypatch.setattr(module.XfyunAgentService, 'chat_text', agent)
    result = getattr(Chat, provider)(1, '解释 Python 代码', [], validate_code_context(context()))
    assert result and 'TAIL_SENTINEL' in str(received)
    assert '# line' in str(received)


def test_acknowledgement_and_ordinary_chat_compatibility(monkeypatch):
    monkeypatch.setattr(module.CourseSafetyService, 'ensure_safe', lambda *a, **kw: None)
    monkeypatch.setattr(Chat, '_is_low_quality_reply', lambda *a: False)
    received = []
    def model(*args, **kwargs):
        received.append(kwargs)
        return {'reply': '分析', 'source': 'llm'}
    monkeypatch.setattr(Chat, '_deepseek_reply', model)
    assert 'code_context_used' not in Chat.chat(1, '解释循环')
    result = Chat.chat(1, '解释代码', code_context=context())
    assert result['code_context_used'] and result['code_context_version'] == 'v-test'
    assert received[0] == {}
    for provider in ['_deepseek_reply', '_spark_reply', '_xfyun_agent_reply']:
        monkeypatch.setattr(Chat, provider, lambda *a, **kw: None)
    monkeypatch.setattr(Chat, '_rag_rule_reply', lambda *a: {'reply': '教学提示', 'source': 'rules'})
    assert Chat.chat(1, '解释代码', code_context=context())['code_context_used'] is False
