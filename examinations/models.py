import uuid
from datetime import timedelta
from django.db import models
from django.utils import timezone
from domains.models import Domain
from students.models import Student
from questions.models import Question

class CandidateDeclaration(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='declarations')
    agreed = models.BooleanField(default=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    declared_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Declaration: {self.student.full_name} at {self.declared_at}"

class ExaminationAttempt(models.Model):
    STATUS_CHOICES = (
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('expired', 'Time Expired'),
        ('disqualified', 'Disqualified'),
    )
    SUBMISSION_TYPE_CHOICES = (
        ('manual', 'Manual Submission'),
        ('auto_timer', 'Auto Timer Expiration'),
        ('proctor_disqualified', 'Disqualified by Proctor'),
        ('auto_cheating', 'Auto Submitted (Malpractice Strikes)'),
    )

    attempt_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='exam_attempts')
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT)
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='in_progress')
    submission_type = models.CharField(max_length=25, choices=SUBMISSION_TYPE_CHOICES, blank=True)
    total_questions = models.PositiveIntegerField(default=30)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    browser_fingerprint = models.TextField(blank=True)

    class Meta:
        ordering = ['-started_at']

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=30)
        super().save(*args, **kwargs)

    @property
    def time_remaining_seconds(self):
        if self.status != 'in_progress':
            return 0
        now = timezone.now()
        if now >= self.expires_at:
            return 0
        return max(0, int((self.expires_at - now).total_seconds()))

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

class StudentAnswer(models.Model):
    attempt = models.ForeignKey(ExaminationAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    order_index = models.PositiveIntegerField() # 1 to 30
    option_a = models.CharField(max_length=600, blank=True)
    option_b = models.CharField(max_length=600, blank=True)
    option_c = models.CharField(max_length=600, blank=True)
    option_d = models.CharField(max_length=600, blank=True)
    correct_option = models.CharField(max_length=1, blank=True)
    selected_option = models.CharField(max_length=1, blank=True) # '', 'A', 'B', 'C', 'D'
    is_marked_for_review = models.BooleanField(default=False)
    is_visited = models.BooleanField(default=False)
    is_correct = models.BooleanField(null=True, blank=True)
    marks_awarded = models.PositiveIntegerField(default=0)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['attempt', 'order_index']
        unique_together = ('attempt', 'question')

    @property
    def status_color(self):
        # Green: Answered
        # Red: Not Answered (visited, no selection)
        # Purple: Marked for Review (not answered)
        # Purple-green: Answered and Marked for Review
        # Grey: Not Visited
        if not self.is_visited:
            return 'grey'
        if self.selected_option and self.is_marked_for_review:
            return 'purple-green'
        if self.is_marked_for_review:
            return 'purple'
        if self.selected_option:
            return 'green'
        return 'red'
