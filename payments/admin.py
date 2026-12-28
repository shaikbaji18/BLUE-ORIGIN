from django.contrib import admin
from payments.models import OfferLetterRecord, PartnerLogo, PaymentOffer, PaymentTransactionRecord


@admin.register(PaymentOffer)
class PaymentOfferAdmin(admin.ModelAdmin):
    list_display = ('student', 'actual_price', 'discounted_price', 'status', 'sent_at', 'opened_at', 'paid_at')
    list_filter = ('status', 'terms_accepted')
    search_fields = ('student__full_name', 'student__email', 'razorpay_payment_id', 'razorpay_payment_link_id')
    readonly_fields = ('offer_token', 'status', 'razorpay_payment_id', 'razorpay_verified_at', 'paid_at')


@admin.register(PaymentTransactionRecord)
class PaymentTransactionRecordAdmin(admin.ModelAdmin):
    list_display = ('candidate_name', 'candidate_email', 'program_title', 'paid_amount', 'payment_status', 'transaction_source', 'razorpay_payment_id', 'paid_at')
    list_filter = ('transaction_source', 'payment_status', 'currency')
    search_fields = ('candidate_name', 'candidate_email', 'razorpay_payment_id', 'razorpay_order_id')


@admin.register(OfferLetterRecord)
class OfferLetterRecordAdmin(admin.ModelAdmin):
    list_display = ('offer_code', 'candidate_name', 'position', 'internship_start_date', 'internship_end_date', 'stipend_monthly', 'pdf_download_count', 'updated_at')
    list_filter = ('seal_and_sign_applied', 'stipend_monthly')
    search_fields = ('offer_code', 'candidate_name', 'candidate_email', 'position')


@admin.register(PartnerLogo)
class PartnerLogoAdmin(admin.ModelAdmin):
    list_display = ('name', 'domain', 'domain_label', 'is_active', 'display_order')
    list_filter = ('is_active', 'domain')
    ordering = ('display_order', 'name')
