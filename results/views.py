"""
Results Views for KORLANCE Online Examination Platform
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from students.models import Student
from results.models import ExaminationResult
from results.pdf_generator import generate_result_pdf

@never_cache
def result_dashboard_view(request):
    """
    Renders the official Results Dashboard with scorecard and Category popups.
    Uses select_related for instant single-query rendering.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)
    result = ExaminationResult.objects.select_related('domain', 'student').filter(student=student).first()

    if not result:
        return redirect('examinations:instructions')

    category_name, category_code, category_message = ExaminationResult.evaluate(result.total_marks_obtained)

    context = {
        'student': student,
        'domain': result.domain,
        'result': result,
        'category_message': category_message,
        'category_code': result.category_code,
    }

    return render(request, 'student/result.html', context)

def download_result_pdf_view(request):
    """
    Generates and downloads the official corporate ReportLab PDF scorecard.
    """
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('home')

    student = get_object_or_404(Student, id=student_id)
    result = get_object_or_404(ExaminationResult, student=student)

    pdf_buffer = generate_result_pdf(result)

    filename = f"KORLANCE_Result_{student.full_name.replace(' ', '_')}_{result.domain.slug}.pdf"
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
