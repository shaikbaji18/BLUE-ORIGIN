from decimal import Decimal
from django.db import models
from students.models import Student
from domains.models import Domain
from examinations.models import ExaminationAttempt

class ExaminationResult(models.Model):
    CATEGORY_CHOICES = (
        ('Category 1 - Excellent', 'Category 1 - Excellent (86-100)'),
        ('Category 2 - Good', 'Category 2 - Good (71-84)'),
        ('Category 3 - Needs Improvement', 'Category 3 - Needs Improvement (0-70)'),
    )

    attempt = models.OneToOneField(ExaminationAttempt, on_delete=models.CASCADE, related_name='result')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='results')
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT)
    total_questions = models.PositiveIntegerField(default=30)
    correct_answers = models.PositiveIntegerField(default=0)
    incorrect_answers = models.PositiveIntegerField(default=0)
    unanswered_questions = models.PositiveIntegerField(default=0)
    total_marks_obtained = models.PositiveIntegerField(default=0) # out of 60
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    performance_category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    category_code = models.PositiveIntegerField(default=3) # 1, 2, or 3
    pdf_report = models.FileField(upload_to='reports/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @classmethod
    def evaluate(cls, marks):
        # 86-100%: Category 1 - Excellent
        # 71-85%: Category 2 - Good
        # 0-70%: Category 3 - Needs Improvement
        pct = (marks / 60 * 100) if marks <= 60 else marks
        if pct >= 86:
            return 'Category 1 - Excellent', 1, "Demonstrated excellent knowledge and understanding of selected domain."
        elif pct >= 71:
            return 'Category 2 - Good', 2, "Demonstrated good understanding of domain."
        else:
            return 'Category 3 - Needs Improvement', 3, "Needs improvement and continued practice in domain fundamentals."
