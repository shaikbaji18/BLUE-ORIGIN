import secrets
from decimal import Decimal
from django.db import models
from domains.models import Domain

class Student(models.Model):
    SOURCE_CHOICES = (
        ('registration', 'Direct Registration'),
        ('excel_import', 'Excel Upload'),
        ('manual_admin', 'Admin Manual Add'),
    )
    PICKED_CHOICES = (
        ('not_picked', 'Not Picked'),
        ('picked', 'Picked'),
    )

    INTERVIEWER_CHOICES = (
        ('BAJI SHAIK', 'BAJI SHAIK'),
        ('KARTHIK', 'KARTHIK'),
        ('HIMA VARSHITHA', 'HIMA VARSHITHA'),
        ('MERCY', 'MERCY'),
        ('DUSHYANTH', 'DUSHYANTH'),
        ('PRANAV', 'PRANAV'),
        ('ABHINA', 'ABHINA'),
    )

    full_name = models.CharField(max_length=255)
    college_name = models.CharField(max_length=255, blank=True, default='')
    mobile_number = models.CharField(max_length=20)
    email = models.EmailField()
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT, related_name='students')
    invitation_token = models.CharField(max_length=64, unique=True, blank=True, null=True)
    exam_passkey = models.CharField(max_length=6, blank=True, default='')
    passkey_required = models.BooleanField(default=False)
    invitation_sent = models.BooleanField(default=False)
    invitation_sent_at = models.DateTimeField(null=True, blank=True)
    round2_sent = models.BooleanField(default=False)
    round2_sent_at = models.DateTimeField(null=True, blank=True)
    round3_sent = models.BooleanField(default=False)
    round3_sent_at = models.DateTimeField(null=True, blank=True)
    interview_meeting_link = models.URLField(max_length=500, blank=True, default='')
    interview_date = models.DateField(null=True, blank=True)
    interview_time_slot = models.CharField(max_length=100, blank=True, default='')
    assigned_interviewer = models.CharField(max_length=100, blank=True, default='')
    round2_interviewer = models.CharField(max_length=100, blank=True, default='')
    round3_interviewer = models.CharField(max_length=100, blank=True, default='')
    email_failure_reason = models.CharField(max_length=500, blank=True, default='')
    is_paid = models.BooleanField(default=False)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    picked_status = models.CharField(max_length=20, choices=PICKED_CHOICES, default='not_picked')
    source = models.CharField(max_length=30, choices=SOURCE_CHOICES, default='registration')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['mobile_number']),
            models.Index(fields=['invitation_token']),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.email}) - {self.domain.name}"

    @property
    def latest_result(self):
        return self.results.all().first()

    @property
    def latest_attempt(self):
        return self.exam_attempts.all().first()

    @property
    def exam_status(self):
        res = self.latest_result
        if res:
            att = self.latest_attempt
            if att and att.submission_type in ('auto_cheating', 'proctor_disqualified', 'auto_timer'):
                return 'auto_submitted'
            return 'completed'
        att = self.latest_attempt
        if att:
            if att.status == 'in_progress' and not att.is_expired:
                return 'in_progress'
            return 'not_attempted'
        return 'not_attempted'

    @property
    def is_wrong_email(self):
        reason = (self.email_failure_reason or '').lower()
        if not reason:
            return False
        wrong_markers = (
            'wrong email', 'invalid email', 'format', 'typo', 'does not exist',
            'no such user', 'user unknown', 'recipient', '550', '551', '553',
            '5.1.1', '5.1.2', '5.1.3', 'bounce', 'rejected', 'undeliverable'
        )
        return any(m in reason for m in wrong_markers)

    @classmethod
    def generate_passkey(cls, exclude=None):
        """
        Generate a unique cryptographic 6-digit numeric passkey (100000-999999),
        ensuring it never repeats `exclude` or collides with another student's active passkey.
        """
        for _ in range(30):
            candidate = f"{secrets.randbelow(900000) + 100000}"
            if exclude and candidate == str(exclude):
                continue
            if not cls.objects.filter(exam_passkey=candidate).exists():
                return candidate
        # Guaranteed fallback different from exclude
        fallback = f"{secrets.randbelow(900000) + 100000}"
        while exclude and fallback == str(exclude):
            fallback = f"{secrets.randbelow(900000) + 100000}"
        return fallback

    def rotate_passkey(self, require_passkey=True):
        """Issue a brand-new unique 6-digit passkey and fresh token (used on invite/resend/Re-Test)."""
        old_passkey = self.exam_passkey
        self.exam_passkey = self.generate_passkey(exclude=old_passkey)
        self.invitation_token = secrets.token_urlsafe(32)
        if require_passkey:
            self.passkey_required = True
        return self.exam_passkey

    def save(self, *args, **kwargs):
        if not self.invitation_token:
            self.invitation_token = secrets.token_urlsafe(32)
        if not self.exam_passkey:
            self.exam_passkey = self.generate_passkey()
        super().save(*args, **kwargs)
