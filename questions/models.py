from django.db import models
from domains.models import Domain

class Question(models.Model):
    DIFFICULTY_CHOICES = (
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard'),
    )
    OPTION_CHOICES = (
        ('A', 'Option A'),
        ('B', 'Option B'),
        ('C', 'Option C'),
        ('D', 'Option D'),
    )
    QUESTION_TYPE_CHOICES = (
        ('domain', 'Domain Specific'),
        ('analytical', 'Analytical Reasoning'),
        ('english', 'English Grammar'),
    )

    domain = models.ForeignKey(Domain, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES, default='domain')
    question_text = models.TextField()
    option_a = models.CharField(max_length=600)
    option_b = models.CharField(max_length=600)
    option_c = models.CharField(max_length=600)
    option_d = models.CharField(max_length=600)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='Medium')
    marks = models.PositiveIntegerField(default=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['domain', 'id']
        indexes = [
            models.Index(fields=['domain', 'difficulty']),
        ]

    def __str__(self):
        return f"[{self.domain.name}][{self.difficulty}] {self.question_text[:50]}..."
