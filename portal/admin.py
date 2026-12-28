from django.contrib import admin
from portal.models import Course, CourseEnrollment, InternshipLead, PaymentLinkHealthLog


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'price', 'payment_link_url', 'is_active', 'display_order')
    list_filter = ('is_active',)
    search_fields = ('title', 'slug')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(InternshipLead)
class InternshipLeadAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'usn', 'preferred_domain', 'duration', 'lead_status', 'sheet_synced', 'created_at')
    list_filter = ('lead_status', 'sheet_synced', 'preferred_domain')
    search_fields = ('name', 'email', 'phone', 'college', 'usn')


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'course', 'amount', 'status', 'razorpay_order_id', 'razorpay_payment_id', 'paid_at')
    list_filter = ('status', 'course')
    search_fields = ('name', 'email', 'razorpay_order_id', 'razorpay_payment_id', 'usn')


@admin.register(PaymentLinkHealthLog)
class PaymentLinkHealthLogAdmin(admin.ModelAdmin):
    list_display = ('label', 'is_healthy', 'http_status', 'alert_sent', 'checked_at')
    list_filter = ('is_healthy', 'source', 'alert_sent')
    search_fields = ('label', 'url', 'error_detail')
