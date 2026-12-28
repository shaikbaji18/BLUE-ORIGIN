"""
Proctoring Views for KORLANCE Online Assessment
"""

import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from examinations.models import ExaminationAttempt
from proctoring.models import ProctoringLog

ALLOWED_SEVERITIES = {'low', 'medium', 'high', 'critical'}


@require_POST
def log_incident_api(request):
    """
    AJAX API endpoint for recording real-time browser proctoring incidents.
    Enforces session ownership of the active examination attempt.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return JsonResponse({'status': 'error', 'message': 'Authentication required.'}, status=401)

    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON payload.'}, status=400)
        attempt_uuid = data.get('attempt_uuid')
        incident_type = str(data.get('incident_type') or 'proctor_event').strip()[:100]
        severity = str(data.get('severity') or 'medium').strip().lower()
        if severity not in ALLOWED_SEVERITIES:
            severity = 'medium'
        details = str(data.get('details') or '')[:500]

        attempt = ExaminationAttempt.objects.select_related('student').get(
            attempt_uuid=attempt_uuid, status='in_progress'
        )
        if attempt.student_id != student_id:
            return JsonResponse({'status': 'error', 'message': 'Forbidden.'}, status=403)
        if attempt.student.passkey_required:
            expected_key = f"{attempt.student_id}:{attempt.student.exam_passkey}"
            if request.session.get('passkey_verified_key') != expected_key:
                return JsonResponse({'status': 'error', 'message': 'Forbidden.'}, status=403)

        log = ProctoringLog.objects.create(
            attempt=attempt,
            student=attempt.student,
            incident_type=incident_type,
            severity=severity,
            details=details
        )

        return JsonResponse({
            'status': 'success',
            'log_id': log.id,
            'timestamp': log.timestamp.isoformat()
        })
    except ExaminationAttempt.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Attempt not found or inactive'}, status=404)
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Unable to record proctoring event.'}, status=400)
