import secrets
from decimal import Decimal
from django.db import models
from django.utils.text import slugify
from domains.models import Domain


class Course(models.Model):
    """
    Configurable Internship / Training Program card displayed on the 3D Homepage
    and available for Razorpay Checkout enrollment.
    Pricing, syllabus highlights, and durations can be adjusted in Admin anytime.
    """

    title = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    domain = models.ForeignKey(Domain, on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    tagline = models.CharField(max_length=280, blank=True, default='')
    duration_label = models.CharField(max_length=80, default='1 / 2 / 3 / 6 Months')
    enrolled_count = models.PositiveIntegerField(default=1020)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('4999.00'))
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, default=Decimal('7999.00'))
    badge_text = models.CharField(max_length=80, blank=True, default='Industry Track')
    accent_color = models.CharField(max_length=24, default='#18B0F8')
    payment_link_url = models.URLField(max_length=500, blank=True, default='')
    icon_class = models.CharField(max_length=80, default='fa-cube')
    theme_3d = models.CharField(max_length=40, default='icosahedron')
    highlights = models.TextField(blank=True, default='Live Mentor Sessions|Hands-on Capstone Project|Offer, Joining & Credit Certificates')
    syllabus_json = models.JSONField(default=list, blank=True)
    usp_json = models.JSONField(default=list, blank=True)
    deliverables_json = models.JSONField(default=list, blank=True)
    reviews_json = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', 'title']

    def __str__(self):
        return f"{self.title} (₹{self.price})"

    @property
    def highlights_list(self):
        return [item.strip() for item in (self.highlights or '').split('|') if item.strip()]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class InternshipLead(models.Model):
    """
    Captures Student Internship / Domain Applications submitted on the Homepage,
    synced to Google Sheets and manageable from Admin Dashboard.
    """

    LEAD_STATUS_CHOICES = (
        ('new', 'New Lead'),
        ('contacted', 'Contacted'),
        ('qualified', 'Qualified'),
        ('enrolled', 'Enrolled'),
        ('archived', 'Archived'),
    )

    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    college = models.CharField(max_length=255)
    branch = models.CharField(max_length=150)
    year = models.CharField(max_length=50)
    usn = models.CharField(max_length=80)
    preferred_domain = models.CharField(max_length=200)
    duration = models.CharField(max_length=80)
    message = models.TextField(blank=True, default='')
    lead_status = models.CharField(max_length=20, choices=LEAD_STATUS_CHOICES, default='new')
    sheet_synced = models.BooleanField(default=False)
    sheet_sync_note = models.CharField(max_length=300, blank=True, default='')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['lead_status']),
            models.Index(fields=['preferred_domain']),
        ]

    def __str__(self):
        return f"{self.name} ({self.preferred_domain}) [{self.lead_status}]"


class CourseEnrollment(models.Model):
    """
    Stores Course Enrollments & Razorpay server-verified transactions.
    Never stores raw card/bank numbers or CVV data.
    """

    STATUS_CHOICES = (
        ('pending', 'Pending Payment'),
        ('paid', 'Paid (Verified)'),
        ('failed', 'Failed'),
    )

    enrollment_token = models.CharField(max_length=48, unique=True, editable=False, blank=True)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name='enrollments')
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    college = models.CharField(max_length=255, blank=True, default='')
    branch = models.CharField(max_length=150, blank=True, default='')
    year = models.CharField(max_length=50, blank=True, default='')
    usn = models.CharField(max_length=80, blank=True, default='')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    razorpay_order_id = models.CharField(max_length=100, blank=True, default='')
    razorpay_payment_id = models.CharField(max_length=100, blank=True, default='')
    razorpay_signature = models.CharField(max_length=255, blank=True, default='')
    upi_screenshot = models.FileField(upload_to='payment_screenshots/enrollments/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    razorpay_raw_payload = models.JSONField(default=dict, blank=True)
    confirmation_sent = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['razorpay_order_id']),
            models.Index(fields=['razorpay_payment_id']),
            models.Index(fields=['status']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return f"{self.name} -> {self.course.title} (₹{self.amount}) [{self.status}]"

    def save(self, *args, **kwargs):
        if not self.enrollment_token:
            self.enrollment_token = secrets.token_urlsafe(24)
        super().save(*args, **kwargs)

    def mark_paid(self, payment_id='', signature='', payload=None):
        from django.utils import timezone
        self.status = 'paid'
        if payment_id:
            self.razorpay_payment_id = payment_id
        if signature:
            self.razorpay_signature = signature
        if payload is not None:
            self.razorpay_raw_payload = payload
        if not self.paid_at:
            self.paid_at = timezone.now()
        self.save()

        from payments.models import sync_payment_record_for_enrollment
        sync_payment_record_for_enrollment(self)


class PaymentLinkHealthLog(models.Model):
    """
    Stores daily & on-demand verification status for configured Razorpay payment links.
    """

    source = models.CharField(max_length=50)
    label = models.CharField(max_length=200)
    url = models.URLField(max_length=500, blank=True, default='')
    is_healthy = models.BooleanField(default=True)
    http_status = models.IntegerField(null=True, blank=True)
    error_detail = models.CharField(max_length=500, blank=True, default='')
    alert_sent = models.BooleanField(default=False)
    alert_recipients = models.TextField(blank=True, default='')
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-checked_at']

    def __str__(self):
        state = 'OK' if self.is_healthy else 'ISSUE'
        return f"[{state}] {self.label}: {self.url}"


class StudentReview(models.Model):
    """
    Public student review entries moderated automatically on submission.
    Never exposes submitter IP addresses or internal flags in public APIs.
    """

    name = models.CharField(max_length=120)
    role = models.CharField(max_length=160, blank=True, default='Student Learner')
    domain_name = models.CharField(max_length=200, blank=True, default='')
    rating = models.PositiveSmallIntegerField(default=5)
    quote = models.TextField(max_length=1200)
    is_approved = models.BooleanField(default=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_approved', '-created_at']),
            models.Index(fields=['domain_name']),
        ]

    def __str__(self):
        state = 'APPROVED' if self.is_approved else 'HIDDEN'
        return f"[{state}] {self.name} ({self.rating}/5) - {self.domain_name}"


class ReviewModerationLog(models.Model):
    """
    Admin-only audit log recording automatically rejected/removed reviews.
    """

    author_name = models.CharField(max_length=120, blank=True, default='Anonymous')
    severity = models.CharField(max_length=40, default='spam')
    reason = models.CharField(max_length=300)
    flagged_terms = models.CharField(max_length=300, blank=True, default='')
    excerpt = models.CharField(max_length=240, blank=True, default='')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.severity}] {self.author_name}: {self.reason}"
