from django.db import models
from students.models import Student
from examinations.models import ExaminationAttempt

class ProctoringLog(models.Model):
    INCIDENT_TYPES = (
        ('tab_switch', 'Tab Switch / Browser Change'),
        ('window_blur', 'Window Focus Lost / Minimized'),
        ('face_not_detected', 'Candidate Face Not Visible'),
        ('multiple_faces', 'Multiple Faces Detected'),
        ('noise_detected', 'Suspicious Audio Detected'),
        ('fullscreen_exit', 'Exited Fullscreen Mode'),
        ('dev_tools', 'Developer Tools Opened'),
        ('copy_paste', 'Prohibited Copy/Paste Action'),
    )
    SEVERITY_LEVELS = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    )

    attempt = models.ForeignKey(ExaminationAttempt, on_delete=models.CASCADE, related_name='proctoring_logs')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='proctoring_logs')
    incident_type = models.CharField(max_length=40, choices=INCIDENT_TYPES)
    severity = models.CharField(max_length=10, choices=SEVERITY_LEVELS, default='medium')
    details = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    reviewed = models.BooleanField(default=False)
    admin_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.incident_type}] {self.student.full_name} at {self.timestamp}"
