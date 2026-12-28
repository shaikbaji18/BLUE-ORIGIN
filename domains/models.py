from django.db import models
from django.utils.text import slugify

class Domain(models.Model):
    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def total_questions(self):
        return self.questions.filter(is_active=True).count()

    @property
    def is_exam_ready(self):
        return self.total_questions >= 50

    @property
    def is_technical(self):
        non_tech_slugs = {
            'digital-marketing',
            'human-resources',
            'business-management',
            'project-management',
            'finance-fintech',
            'ui-ux-design',
        }
        return self.slug not in non_tech_slugs

    @property
    def interview_type(self):
        return "Technical Interview" if self.is_technical else "Personal Interview (PI)"

