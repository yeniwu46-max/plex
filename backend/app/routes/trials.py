"""试炼路由"""
from app.services.execution_errors import ExecutionUnavailable
from app.services.tutor_context import TutorContextError

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.models import User, db
from app.services.ai_question_generator import AiQuestionGenerator
from app.services.assignment import AssignmentService
from app.services.trial import TrialService
from app.utils.decorators import role_required
from app.utils.response import error_response, success_response

trials_bp = Blueprint('trials', __name__, url_prefix='/api/v1')


def _role_name(user_id):
    user = db.session.get(User, int(user_id))
    return user.role.name if user and user.role else None


@trials_bp.route('/teacher/trials', methods=['GET'])
@jwt_required()
@role_required('teacher', 'admin')
def list_teacher_trials():
    try:
        current_user_id = int(get_jwt_identity())
        class_id = request.args.get('class_id', type=int)
        if not class_id:
            return error_response('class_id 不能为空', 40001, None, 400)
        return success_response(
            TrialService.list_teacher_trials(current_user_id, class_id, _role_name(current_user_id))
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40401, None, 404)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/trials', methods=['POST'])
@jwt_required()
@role_required('teacher', 'admin')
def create_teacher_trial():
    try:
        current_user_id = int(get_jwt_identity())
        payload = request.get_json() or {}
        return success_response(
            TrialService.create_trial(current_user_id, _role_name(current_user_id), payload),
            '试炼已创建',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.post('/teacher/trials/question-jobs')
@jwt_required()
@role_required('teacher','admin')
def submit_trial_draft():
    from app.services.trial_question_jobs import submit
    return success_response(submit(int(get_jwt_identity()),request.get_json(silent=True)),status_code=202)


@trials_bp.get('/teacher/trials/question-jobs/<uuid:key>')
@jwt_required()
@role_required('teacher','admin')
def trial_draft_status(key):
    from app.models.ebook import TrialDraftJob
    from app.services.trial_question_jobs import view
    row=db.session.get(TrialDraftJob,(int(get_jwt_identity()),str(key)))
    if not row:return error_response('未找到这次出题任务',40401,None,404)
    return success_response(view(row))


@trials_bp.route('/teacher/trials/ai-generate-questions', methods=['POST'])
@jwt_required()
@role_required('teacher', 'admin')
def ai_generate_trial_questions():
    try:
        payload = request.get_json() or {}
        keys = payload.get('knowledge_keys') or []
        if payload.get('knowledge_key'):
            keys = [payload['knowledge_key'], *keys]
        count = int(payload.get('count') or 3)
        question_types = payload.get('question_types') or payload.get('question_type')
        if isinstance(question_types, str):
            question_types = [question_types]
        difficulty = int(payload.get('difficulty') or 60)
        questions = AiQuestionGenerator.generate(keys, count, question_types, difficulty)
        return success_response({'questions': questions})
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/trials/<int:trial_id>/publish', methods=['POST'])
@jwt_required()
@role_required('teacher', 'admin')
def publish_teacher_trial(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        payload = request.get_json() or {}
        notify = payload.get('notify_students', True)
        return success_response(
            TrialService.publish_trial(
                current_user_id, trial_id, _role_name(current_user_id), notify_students=bool(notify)
            ),
            '试炼已发布',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/trials/<int:trial_id>', methods=['PATCH'])
@jwt_required()
@role_required('teacher', 'admin')
def update_teacher_trial(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        payload = request.get_json() or {}
        return success_response(
            TrialService.update_trial(current_user_id, trial_id, _role_name(current_user_id), payload),
            '试炼已更新',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        status = 404 if str(exc) == '试炼不存在' else 400
        return error_response(str(exc), status * 100 + 1, None, status)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/trials/<int:trial_id>', methods=['DELETE'])
@jwt_required()
@role_required('teacher', 'admin')
def delete_teacher_trial(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(
            TrialService.delete_trial(current_user_id, trial_id, _role_name(current_user_id)),
            '试炼已删除',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/coding-question-bank', methods=['GET'])
@jwt_required()
@role_required('teacher', 'admin')
def list_coding_question_bank():
    try:
        from app.data.coding_question_bank import CODING_QUESTION_BANK

        return success_response({'items': CODING_QUESTION_BANK})
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/trials/<int:trial_id>', methods=['GET'])
@jwt_required()
@role_required('teacher', 'admin')
def get_teacher_trial_detail(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(
            AssignmentService.get_trial_detail_for_teacher(
                current_user_id, trial_id, _role_name(current_user_id)
            )
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40401, None, 404)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/trials/<int:trial_id>/ai-analyze', methods=['POST'])
@jwt_required()
@role_required('teacher', 'admin')
def analyze_teacher_trial(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(
            AssignmentService.analyze_trial_with_spark(
                current_user_id, trial_id, _role_name(current_user_id)
            )
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40401, None, 404)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/admin/trials', methods=['GET'])
@jwt_required()
@role_required('admin')
def list_admin_trials():
    try:
        class_id = request.args.get('class_id', type=int)
        return success_response(AssignmentService.list_admin_trials(class_id))
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/trials/<int:trial_id>/questions', methods=['GET'])
@jwt_required()
@role_required('student')
def list_student_trial_questions(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(AssignmentService.list_for_trial(current_user_id, trial_id))
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/trials/arena', methods=['GET'])
@jwt_required()
@role_required('student')
def list_student_arena_trials():
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(TrialService.list_student_arena_trials(current_user_id))
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/practice-questions', methods=['GET'])
@jwt_required()
@role_required('student', 'teacher', 'admin')
def list_student_practice_questions():
    try:
        from app.services.practice_question import PracticeQuestionService

        from app.services.student_practice import StudentPractice
        uid = int(get_jwt_identity())
        if _role_name(uid) != 'student':
            items = PracticeQuestionService.list_for_student(
                knowledge_key=request.args.get('knowledge_key') or None,
                limit=min(500, max(1, request.args.get('limit', 500, type=int))), user_id=uid)
            return success_response({'items': items, 'total': len(items)})
        return success_response(StudentPractice.catalog(uid, request.args))
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/practice-questions/<path:question_ref>', methods=['GET'])
@jwt_required()
@role_required('student', 'teacher', 'admin')
def get_student_practice_question(question_ref):
    try:
        pack_code = (request.args.get('pack_code') or '').strip()
        if pack_code:
            from app.services.student_store import StudentStoreService

            item = StudentStoreService.challenge_question(int(get_jwt_identity()), pack_code, question_ref)
            return success_response(item)

        from app.services.practice_question import PracticeQuestionService

        from app.services.student_practice import StudentPractice
        from app.models import User
        viewer = db.session.get(User, int(get_jwt_identity()))
        if viewer and viewer.role.name == 'student':
            _, item = StudentPractice.question(viewer.id, question_ref)
        else:
            item = PracticeQuestionService.get_by_ref(question_ref)
        if not item:
            return error_response('题目不存在', 40401, None, 404)
        return success_response(item)
    except TutorContextError as exc:
        return error_response(str(exc), exc.status * 100 + 1, None, exc.status)
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/trials', methods=['GET'])
@jwt_required()
@role_required('student')
def list_student_trials():
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(TrialService.list_student_trials(current_user_id))
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/trials/<int:trial_id>/join', methods=['POST'])
@jwt_required()
@role_required('student')
def join_student_trial(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(TrialService.join_trial(current_user_id, trial_id), '已参与试炼')
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/teacher/students/<int:student_id>/trials', methods=['GET'])
@jwt_required()
@role_required('teacher', 'admin')
def list_student_trials_for_teacher(student_id):
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(
            TrialService.list_student_trials_for_teacher(
                current_user_id, student_id, _role_name(current_user_id)
            )
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40401, None, 404)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/assignments', methods=['GET'])
@jwt_required()
@role_required('student')
def list_student_assignments():
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(AssignmentService.list_for_student(current_user_id))
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/assignments/<int:question_id>/answer', methods=['POST'])
@jwt_required()
@role_required('student')
def submit_student_assignment(question_id):
    try:
        current_user_id = int(get_jwt_identity())
        payload = request.get_json() or {}
        if payload.get('selected_index') is None:
            return error_response('selected_index 不能为空', 40001, None, 400)
        return success_response(
            AssignmentService.submit_answer(
                current_user_id,
                question_id,
                payload['selected_index'],
                payload.get('time_spent_sec'),
            ),
            '已提交作答',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/assignments/<int:question_id>/code-submit', methods=['POST'])
@jwt_required()
@role_required('student')
def submit_student_code_assignment(question_id):
    try:
        current_user_id = int(get_jwt_identity())
        payload = request.get_json() or {}
        code = payload.get('code', '')
        if not str(code).strip():
            return error_response('code 不能为空', 40001, None, 400)
        return success_response(
            AssignmentService.submit_code_answer(
                current_user_id,
                question_id,
                code,
                payload.get('time_spent_sec'),
            ),
            '代码已提交',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except ExecutionUnavailable:
        raise
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/trial-stats', methods=['GET'])
@jwt_required()
@role_required('student')
def get_student_trial_stats():
    try:
        current_user_id = int(get_jwt_identity())
        return success_response(TrialService.get_student_trial_stats(current_user_id))
    except ValueError as exc:
        return error_response(str(exc), 40401, None, 404)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)


@trials_bp.route('/student/trial-stats/records', methods=['GET'])
@jwt_required()
@role_required('student')
def get_student_trial_records():
    try:
        return success_response(TrialService.get_student_trial_records(
            int(get_jwt_identity()), request.args.get('status', 'all'),
            request.args.get('page', '1'), request.args.get('page_size', '10'),
        ))
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)


@trials_bp.route('/student/trials/<int:trial_id>/complete', methods=['POST'])
@jwt_required()
@role_required('student')
def complete_student_trial(trial_id):
    try:
        current_user_id = int(get_jwt_identity())
        payload = request.get_json() or {}
        score = payload.get('score')
        return success_response(
            TrialService.complete_trial(current_user_id, trial_id, score),
            '试炼已完成',
        )
    except PermissionError as exc:
        return error_response(str(exc), 40301, None, 403)
    except ValueError as exc:
        return error_response(str(exc), 40001, None, 400)
    except Exception as exc:
        return error_response(str(exc), 50001, None, 500)
