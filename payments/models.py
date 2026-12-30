import secrets
from datetime import timedelta
from decimal import Decimal
from django.db import models
from django.utils import timezone
from domains.models import Domain
from students.models import Student


def default_offer_expiry():
    """Return default 7-day expiry timestamp for newly issued candidate offers."""
    return timezone.now() + timedelta(days=7)


class PaymentOffer(models.Model):
    """
    Stores per-candidate Razorpay payment links, performance-based pricing,
    unguessable expiring offer URL token, and verified payment state.
    """

    STATUS_CHOICES = (
        ('not_sent', 'Not sent'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('opened', 'Opened'),
        ('paid', 'Paid'),
    )

    PAYMENT_METHOD_CHOICES = (
        ('razorpay', 'Razorpay Link'),
        ('upi_auto', 'Auto UPI QR'),
    )

    PARTIAL_STATUS_CHOICES = (
        ('none', 'No Partial Request'),
        ('requested', 'Partial Requested'),
        ('approved', 'Partial Approved'),
        ('partial_paid', 'Done Partial'),
        ('rejected', 'Partial Rejected'),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payment_offers')
    offer_token = models.CharField(max_length=64, unique=True, editable=False, blank=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='razorpay')
    razorpay_link = models.URLField(max_length=500, blank=True, default='')
    razorpay_payment_link_id = models.CharField(max_length=100, blank=True, default='')
    razorpay_payment_id = models.CharField(max_length=100, blank=True, default='')
    upi_id = models.CharField(max_length=120, blank=True, default='')
    upi_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    upi_utr = models.CharField(max_length=64, blank=True, default='')
    upi_screenshot = models.FileField(upload_to='payment_screenshots/offers/', null=True, blank=True)
    partial_status = models.CharField(max_length=20, choices=PARTIAL_STATUS_CHOICES, default='none')
    partial_requested_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amount_paid_so_far = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    partial_paid_at = models.DateTimeField(null=True, blank=True)
    partial_payment_ref = models.CharField(max_length=100, blank=True, default='')
    actual_price = models.DecimalField(max_digits=10, decimal_places=2)
    discounted_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_sent')
    expires_at = models.DateTimeField(default=default_offer_expiry)
    sent_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    terms_accepted = models.BooleanField(default=False)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=500, blank=True, default='')
    send_count = models.PositiveIntegerField(default=0)
    razorpay_verified_at = models.DateTimeField(null=True, blank=True)
    razorpay_raw_payload = models.JSONField(default=dict, blank=True)
    offer_code = models.CharField(max_length=40, blank=True, default='')
    offer_position = models.CharField(max_length=150, blank=True, default='')
    internship_start_date = models.DateField(null=True, blank=True)
    internship_end_date = models.DateField(null=True, blank=True)
    offer_issue_date = models.DateField(null=True, blank=True)
    stipend_monthly = models.PositiveIntegerField(default=15000)
    offer_letter_released = models.BooleanField(default=False)
    offer_letter_released_at = models.DateTimeField(null=True, blank=True)
    offer_letter_release_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-created_at']
        indexes = [
            models.Index(fields=['offer_token']),
            models.Index(fields=['status']),
            models.Index(fields=['razorpay_payment_link_id']),
        ]

    def __str__(self):
        return f"Offer({self.student.email}) - ₹{self.discounted_price} [{self.status}]"

    @property
    def savings_amount(self):
        diff = (self.actual_price or Decimal('0.00')) - (self.discounted_price or Decimal('0.00'))
        return max(Decimal('0.00'), diff.quantize(Decimal('0.01')))

    @property
    def savings_percent(self):
        if not self.actual_price or self.actual_price <= 0:
            return 0
        pct = (self.savings_amount / self.actual_price) * Decimal('100')
        return int(round(pct))

    @property
    def is_expired(self):
        return self.status != 'paid' and bool(self.expires_at and timezone.now() >= self.expires_at)

    @property
    def remaining_amount(self):
        total = self.discounted_price or Decimal('0.00')
        paid = self.amount_paid_so_far or Decimal('0.00')
        return max(Decimal('0.00'), (total - paid).quantize(Decimal('0.01')))

    @property
    def current_payable_amount(self):
        rem = self.remaining_amount
        if self.partial_status == 'approved' and self.partial_requested_amount:
            return min(self.partial_requested_amount, rem).quantize(Decimal('0.01'))
        return rem

    def mark_opened(self):
        """Record candidate opening the unique offer page (never overrides Paid)."""
        if self.status in ('not_sent', 'sent', 'failed') and not self.is_expired:
            self.status = 'opened'
            if not self.opened_at:
                self.opened_at = timezone.now()
            self.save(update_fields=['status', 'opened_at', 'updated_at'])

    def mark_paid_from_razorpay(self, payment_id='', payment_link_id='', payload=None):
        """
        Mark offer as Paid strictly from verified Razorpay webhook or server-side API response.
        Also synchronizes the candidate's Student.is_paid status.
        """
        now = timezone.now()
        self.status = 'paid'
        if payment_id:
            self.razorpay_payment_id = payment_id[:100]
        if payment_link_id and not self.razorpay_payment_link_id:
            self.razorpay_payment_link_id = payment_link_id[:100]
        if not self.paid_at:
            self.paid_at = now
        self.razorpay_verified_at = now
        if payload is not None:
            self.razorpay_raw_payload = payload
        self.last_error = ''
        self.save()

        student = self.student
        student.is_paid = True
        student.paid_amount = self.discounted_price
        if not student.paid_at:
            student.paid_at = now
        student.save(update_fields=['is_paid', 'paid_amount', 'paid_at'])

        sync_payment_record_for_offer(self)
        sync_offer_letter_record_from_offer(self)

    def mark_paid_from_upi(self, utr='', source='gmail_imap', payload=None):
        """
        Mark offer as Partial Paid (if an approved partial installment is active and leaves a balance)
        or Full Paid (combining any earlier partial payment into ONE single entry).
        """
        now = timezone.now()
        try:
            from django.core.cache import cache as _dj_cache
            _dj_cache.delete(f"korlance_dyn_qr:{self.id}")
        except Exception:
            pass
        self.payment_method = 'upi_auto'
        clean_utr = (utr or '').strip()[:64]
        ref_label = f"UPI:{clean_utr}"[:100] if clean_utr else f"UPI:{source}:{int(now.timestamp())}"[:100]
        if clean_utr:
            self.upi_utr = clean_utr

        # Check if this payment is an approved partial installment leaving a remaining balance
        if (
            self.partial_status == 'approved'
            and self.partial_requested_amount
            and self.partial_requested_amount < self.remaining_amount
        ):
            installment = self.partial_requested_amount.quantize(Decimal('0.01'))
            self.amount_paid_so_far = ((self.amount_paid_so_far or Decimal('0.00')) + installment).quantize(Decimal('0.01'))
            self.partial_status = 'partial_paid'
            self.partial_paid_at = now
            self.partial_payment_ref = ref_label
            self.upi_amount = self.remaining_amount
            self.upi_utr = ''
            self.razorpay_payment_id = ref_label
            self.razorpay_verified_at = now
            if payload is not None:
                self.razorpay_raw_payload = {'partial_payment': payload, 'paid_so_far': str(self.amount_paid_so_far)}
            self.last_error = ''
            self.save()

            student = self.student
            student.paid_amount = self.amount_paid_so_far
            student.save(update_fields=['paid_amount'])

            sync_payment_record_for_offer(self)
            return

        # Full payment (or final remaining balance combined with earlier partial payment)
        self.status = 'paid'
        self.amount_paid_so_far = self.discounted_price or self.upi_amount or Decimal('0.00')
        if self.partial_payment_ref and self.partial_payment_ref not in ref_label:
            self.razorpay_payment_id = f"{self.partial_payment_ref}+{ref_label}"[:100]
        else:
            self.razorpay_payment_id = ref_label
        if self.partial_status in ('partial_paid', 'approved', 'requested'):
            self.partial_status = 'none'
        if not self.paid_at:
            self.paid_at = now
        self.razorpay_verified_at = now
        if payload is not None:
            combined_payload = dict(self.razorpay_raw_payload or {})
            combined_payload['final_payment'] = payload
            combined_payload['total_combined_paid'] = str(self.amount_paid_so_far)
            self.razorpay_raw_payload = combined_payload
        self.last_error = ''
        self.save()

        student = self.student
        student.is_paid = True
        student.paid_amount = self.amount_paid_so_far
        if not student.paid_at:
            student.paid_at = now
        student.save(update_fields=['is_paid', 'paid_amount', 'paid_at'])

        sync_payment_record_for_offer(self)
        sync_offer_letter_record_from_offer(self)

    def save(self, *args, **kwargs):
        if not self.offer_token:
            self.offer_token = secrets.token_urlsafe(32)
        if not self.expires_at:
            self.expires_at = default_offer_expiry()
        super().save(*args, **kwargs)


class PaymentTransactionRecord(models.Model):
    """
    Unified durable ledger storing EVERY payment transaction (from Send Payment Link / Offer
    and public Course Enrollment checkout) with candidate, domain, Razorpay, and amount details.
    """

    SOURCE_CHOICES = (
        ('offer_link', 'Payment Offer Link'),
        ('course_enrollment', 'Course Enrollment Checkout'),
    )

    transaction_source = models.CharField(max_length=30, choices=SOURCE_CHOICES)
    payment_offer = models.ForeignKey(PaymentOffer, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_records')
    course_enrollment = models.ForeignKey('portal.CourseEnrollment', on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_records')
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_records')
    domain = models.ForeignKey(Domain, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_records')
    candidate_name = models.CharField(max_length=255)
    candidate_email = models.EmailField()
    candidate_phone = models.CharField(max_length=30, blank=True, default='')
    program_title = models.CharField(max_length=200, blank=True, default='')
    actual_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('7999.00'))
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    currency = models.CharField(max_length=10, default='INR')
    payment_status = models.CharField(max_length=30, default='paid')
    razorpay_order_id = models.CharField(max_length=120, blank=True, default='')
    razorpay_payment_id = models.CharField(max_length=120, blank=True, default='')
    razorpay_link = models.URLField(max_length=500, blank=True, default='')
    razorpay_payload = models.JSONField(default=dict, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-paid_at', '-created_at']
        indexes = [
            models.Index(fields=['candidate_email']),
            models.Index(fields=['razorpay_payment_id']),
            models.Index(fields=['transaction_source']),
        ]

    def __str__(self):
        return f"TX({self.transaction_source}: {self.candidate_email} - ₹{self.paid_amount} [{self.payment_status}])"


class OfferLetterRecord(models.Model):
    """
    Durable audit archive storing EVERY Offer Letter generated, saved, or downloaded
    with candidate metadata, editable schedule dates, stipend, PPO clause, and 5-tool snapshot.
    """

    payment_offer = models.ForeignKey(PaymentOffer, on_delete=models.SET_NULL, null=True, blank=True, related_name='offer_letter_records')
    course_enrollment = models.ForeignKey('portal.CourseEnrollment', on_delete=models.SET_NULL, null=True, blank=True, related_name='offer_letter_records')
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name='offer_letter_records')
    domain = models.ForeignKey(Domain, on_delete=models.SET_NULL, null=True, blank=True, related_name='offer_letter_records')
    offer_code = models.CharField(max_length=40, db_index=True)
    candidate_name = models.CharField(max_length=255)
    candidate_email = models.EmailField()
    candidate_phone = models.CharField(max_length=30, blank=True, default='')
    position = models.CharField(max_length=150)
    domain_short = models.CharField(max_length=120, blank=True, default='')
    duration_text = models.CharField(max_length=100, default='6 Months (45 Days Training Included)')
    stipend_monthly = models.PositiveIntegerField(default=15000)
    internship_start_date = models.DateField()
    internship_end_date = models.DateField()
    issue_date = models.DateField()
    ppo_summary = models.CharField(
        max_length=255,
        default='Eligible for PPO Offer & Direct Referrals across 32+ Collaborated Companies',
    )
    tools_5_snapshot = models.JSONField(default=list, blank=True)
    all_10_tools_snapshot = models.JSONField(default=list, blank=True)
    seal_and_sign_applied = models.BooleanField(default=True)
    is_released = models.BooleanField(default=False)
    released_at = models.DateTimeField(null=True, blank=True)
    release_email_count = models.PositiveIntegerField(default=0)
    pdf_download_count = models.PositiveIntegerField(default=0)
    last_generated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-created_at']
        indexes = [
            models.Index(fields=['offer_code']),
            models.Index(fields=['candidate_email']),
        ]

    def __str__(self):
        return f"OfferLetter({self.offer_code} - {self.candidate_name} [{self.position}])"


def sync_payment_record_for_offer(offer):
    """Persist or update ONE single combined PaymentTransactionRecord for a PaymentOffer."""
    tx_status = offer.status
    paid_amt = offer.amount_paid_so_far if (offer.amount_paid_so_far and offer.amount_paid_so_far > 0) else (
        offer.discounted_price if offer.status == 'paid' else Decimal('0.00')
    )
    if offer.status != 'paid' and offer.partial_status == 'partial_paid':
        tx_status = 'partial_paid'
    defaults = {
        'student': offer.student,
        'domain': getattr(offer.student, 'domain', None),
        'candidate_name': offer.student.full_name,
        'candidate_email': offer.student.email,
        'candidate_phone': offer.student.mobile_number or '',
        'program_title': offer.offer_position or (offer.student.domain.name if offer.student.domain else 'Internship'),
        'actual_amount': offer.actual_price or Decimal('7999.00'),
        'paid_amount': paid_amt,
        'currency': 'INR',
        'payment_status': tx_status,
        'razorpay_order_id': offer.razorpay_payment_link_id or '',
        'razorpay_payment_id': offer.razorpay_payment_id or '',
        'razorpay_link': offer.razorpay_link or '',
        'razorpay_payload': offer.razorpay_raw_payload or {},
        'paid_at': offer.paid_at or offer.partial_paid_at,
    }
    PaymentTransactionRecord.objects.update_or_create(
        transaction_source='offer_link',
        payment_offer=offer,
        defaults=defaults,
    )


def sync_payment_record_for_enrollment(enrollment):
    """Persist or update PaymentTransactionRecord and OfferLetterRecord for a CourseEnrollment."""
    course = enrollment.course
    domain = getattr(course, 'domain', None)
    matched_student = Student.objects.filter(email=enrollment.email).first()
    defaults = {
        'student': matched_student,
        'domain': domain,
        'candidate_name': enrollment.name,
        'candidate_email': enrollment.email,
        'candidate_phone': enrollment.phone or '',
        'program_title': course.title,
        'actual_amount': course.original_price or Decimal('7999.00'),
        'paid_amount': enrollment.amount or Decimal('0.00'),
        'currency': enrollment.currency or 'INR',
        'payment_status': enrollment.status,
        'razorpay_order_id': enrollment.razorpay_order_id or '',
        'razorpay_payment_id': enrollment.razorpay_payment_id or '',
        'razorpay_link': getattr(course, 'razorpay_payment_link', '') or '',
        'razorpay_payload': enrollment.razorpay_raw_payload or {},
        'paid_at': enrollment.paid_at,
    }
    PaymentTransactionRecord.objects.update_or_create(
        transaction_source='course_enrollment',
        course_enrollment=enrollment,
        defaults=defaults,
    )
    if enrollment.status == 'paid':
        from payments.domain_tools import build_offer_letter_defaults, get_domain_tools_bundle
        dl = build_offer_letter_defaults(None)
        tools_bundle = get_domain_tools_bundle(domain if domain else course.slug)
        OfferLetterRecord.objects.update_or_create(
            course_enrollment=enrollment,
            defaults={
                'student': matched_student,
                'domain': domain,
                'offer_code': f"KL-CE-{dl['issue_date'].year}-{enrollment.id:04d}",
                'candidate_name': enrollment.name,
                'candidate_email': enrollment.email,
                'candidate_phone': enrollment.phone or '',
                'position': tools_bundle['position'],
                'domain_short': tools_bundle['domain_short'],
                'stipend_monthly': 15000,
                'internship_start_date': dl['start_date'],
                'internship_end_date': dl['end_date'],
                'issue_date': dl['issue_date'],
                'tools_5_snapshot': tools_bundle['tools_featured_5'],
                'all_10_tools_snapshot': tools_bundle['tools_all_10'],
                'seal_and_sign_applied': True,
                'last_generated_at': timezone.now(),
            },
        )


def sync_offer_letter_record_from_offer(offer, ctx=None, increment_pdf=False):
    """Persist or update full OfferLetterRecord in DB whenever an offer is paid, saved, or PDF-generated."""
    from payments.domain_tools import build_offer_letter_defaults
    defaults_dl = build_offer_letter_defaults(offer)
    c = ctx or defaults_dl
    bundle = c.get('tools_bundle') or defaults_dl['tools_bundle']
    rec, _ = OfferLetterRecord.objects.update_or_create(
        payment_offer=offer,
        defaults={
            'student': offer.student,
            'domain': getattr(offer.student, 'domain', None),
            'offer_code': c.get('offer_code') or defaults_dl['offer_code'],
            'candidate_name': c.get('candidate_name') or offer.student.full_name,
            'candidate_email': offer.student.email,
            'candidate_phone': offer.student.mobile_number or '',
            'position': c.get('position') or defaults_dl['position'],
            'domain_short': c.get('domain_short') or bundle['domain_short'],
            'stipend_monthly': int(c.get('stipend_monthly') or 15000),
            'internship_start_date': c.get('start_date') or defaults_dl['start_date'],
            'internship_end_date': c.get('end_date') or defaults_dl['end_date'],
            'issue_date': c.get('issue_date') or defaults_dl['issue_date'],
            'tools_5_snapshot': c.get('tools_featured_5') or bundle['tools_featured_5'],
            'all_10_tools_snapshot': c.get('tools_all_10') or bundle['tools_all_10'],
            'seal_and_sign_applied': True,
            'is_released': bool(offer.offer_letter_released),
            'released_at': offer.offer_letter_released_at,
            'release_email_count': int(offer.offer_letter_release_count or 0),
            'last_generated_at': timezone.now(),
        },
    )
    if increment_pdf:
        rec.pdf_download_count = (rec.pdf_download_count or 0) + 1
        rec.last_generated_at = timezone.now()
        rec.save(update_fields=['pdf_download_count', 'last_generated_at', 'updated_at'])
    return rec


class PartnerLogo(models.Model):
    """
    Partner logos shown in the candidate offer page marquee grouped/labelled by domain.
    Only explicitly configured or user-uploaded partners are rendered.
    """

    name = models.CharField(max_length=150, unique=True)
    domain = models.ForeignKey(Domain, on_delete=models.SET_NULL, null=True, blank=True, related_name='partner_logos')
    domain_label = models.CharField(max_length=120, blank=True, default='')
    logo_image = models.FileField(upload_to='partner_logos/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', 'name']

    def __str__(self):
        label = self.resolved_domain_label
        return f"{self.name} ({label})" if label else self.name

    @property
    def resolved_domain_label(self):
        if self.domain_label:
            return self.domain_label
        if self.domain:
            return self.domain.name
        return 'Cross-Domain Startup Partner'
