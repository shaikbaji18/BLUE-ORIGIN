from django.db import models
from students.models import Student

class EmailDeliveryLog(models.Model):
    EMAIL_TYPES = (
        ('invitation', 'Examination Invitation'),
        ('completion', 'Examination Completion Confirmation'),
        ('admin_report', 'Consolidated Admin Report'),
        ('password_reset', 'Admin Password Reset'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('sent', 'Sent Successfully'),
        ('failed', 'Failed'),
    )

    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name='email_logs')
    recipient_email = models.EmailField()
    recipient_name = models.CharField(max_length=255, blank=True)
    email_type = models.CharField(max_length=30, choices=EMAIL_TYPES)
    subject = models.CharField(max_length=300)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']

    def __str__(self):
        return f"[{self.email_type}][{self.status}] {self.recipient_email}"
