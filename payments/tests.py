import hashlib
import hmac
import json
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import SystemSetting
from domains.models import Domain
from payments.models import PaymentOffer
from payments.upi_service import parse_bank_credit_alert
from payments.views import _upsert_offer_for_student
from students.models import Student


@override_settings(SECURE_SSL_REDIRECT=False)
class AutoUpiFallbackTests(TestCase):
    def setUp(self):
        self.domain = Domain.objects.create(name='AI & ML', slug='ai-ml')
        self.student1 = Student.objects.create(
            full_name='Candidate One',
            email='c1@example.com',
            mobile_number='9876543210',
            domain=self.domain,
        )
        self.student2 = Student.objects.create(
            full_name='Candidate Two',
            email='c2@example.com',
            mobile_number='9876543211',
            domain=self.domain,
        )

    def test_blank_razorpay_link_creates_auto_upi_offer_with_unique_amount(self):
        offer1, err1 = _upsert_offer_for_student(self.student1, '', '7999', '4999')
        self.assertEqual(err1, '')
        self.assertEqual(offer1.payment_method, 'upi_auto')
        self.assertEqual(offer1.razorpay_link, '')
        self.assertEqual(offer1.upi_id, 'heisenberg00@pytes')
        self.assertEqual(offer1.upi_amount, Decimal('4999.00'))

        # Second concurrent unpaid offer with same price gets +0.01 collision-free amount
        offer2, err2 = _upsert_offer_for_student(self.student2, '', '7999', '4999')
        self.assertEqual(err2, '')
        self.assertEqual(offer2.payment_method, 'upi_auto')
        self.assertEqual(offer2.upi_amount, Decimal('4999.01'))

    def test_proceed_without_razorpay_redirects_to_upi_qr_checkout(self):
        offer, err = _upsert_offer_for_student(self.student1, '', '7999', '2999')
        self.assertEqual(err, '')

        proceed_url = reverse('payments:candidate_offer_proceed', kwargs={'token': offer.offer_token})
        resp = self.client.post(proceed_url, {'accept_terms': 'on'})
        upi_url = reverse('payments:candidate_upi_checkout', kwargs={'token': offer.offer_token})
        self.assertRedirects(resp, upi_url, fetch_redirect_response=True)

        qr_resp = self.client.get(upi_url)
        self.assertEqual(qr_resp.status_code, 200)
        self.assertContains(qr_resp, 'heisenberg00@pytes')
        self.assertContains(qr_resp, 'data:image/png;base64,')

    def test_parse_bank_credit_alert_extracts_amount_and_utr(self):
        is_credit, amounts, utr = parse_bank_credit_alert(
            'Rs. 2999.00 credited to your A/c XX1234',
            'Dear Customer, INR 2,999.00 has been credited to your account via UPI Ref 412345678901.',
        )
        self.assertTrue(is_credit)
        self.assertIn(Decimal('2999.00'), amounts)
        self.assertEqual(utr, '412345678901')

        is_debit, _, _ = parse_bank_credit_alert(
            'Rs. 500.00 debited from your account',
            'OTP is 123456 for debit transaction.',
        )
        self.assertFalse(is_debit)

    def test_youpi_webhook_marks_matching_offer_paid(self):
        SystemSetting.objects.create(key='YOUPI_WEBHOOK_SECRET', value='test-secret-123')
        offer, _ = _upsert_offer_for_student(self.student1, '', '7999', '1999')
        body = json.dumps({
            'status': 'paid',
            'order_id': offer.offer_token,
            'amount': '1999.00',
            'utr': '512345678909',
        }).encode('utf-8')
        sig = hmac.new(b'test-secret-123', body, hashlib.sha256).hexdigest()

        with patch('payments.views.send_admin_upi_verified_alert') as mock_alert:
            resp = self.client.post(
                reverse('payments:youpi_webhook'),
                data=body,
                content_type='application/json',
                HTTP_X_GATEWAY_SIGNATURE=sig,
            )
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp.json().get('verified'))
            mock_alert.assert_called_once()

        offer.refresh_from_db()
        self.student1.refresh_from_db()
        self.assertEqual(offer.status, 'paid')
        self.assertEqual(offer.upi_utr, '512345678909')
        self.assertTrue(self.student1.is_paid)

    def test_offer_letter_always_blocked_on_user_portal_admin_only(self):
        from django.contrib.auth.models import User

        offer, _ = _upsert_offer_for_student(self.student1, '', '7999', '1999')
        offer.mark_paid_from_upi(utr='612345678901', source='gmail_imap')

        # Paid but not released -> Offer Letter must be blocked (403)
        letter_url = reverse('payments:candidate_offer_letter', kwargs={'token': offer.offer_token})
        self.assertEqual(self.client.get(letter_url).status_code, 403)
        self.assertEqual(self.client.get(f"{letter_url}?format=pdf").status_code, 403)

        # Dedicated Welcome page renders 3D onboarding message without download buttons
        welcome_url = reverse('payments:candidate_welcome', kwargs={'token': offer.offer_token})
        welcome_resp = self.client.get(welcome_url)
        self.assertEqual(welcome_resp.status_code, 200)
        self.assertContains(welcome_resp, 'Welcome to the Blue Origin Family')
        self.assertNotContains(welcome_resp, 'Download Offer Letter PDF')
        self.assertNotContains(welcome_resp, 'View Offer Letter')

        # Even AFTER Admin marks released & emails PDF -> candidate web portal NEVER allows viewing/downloading Offer Letter
        offer.offer_letter_released = True
        offer.save(update_fields=['offer_letter_released'])
        self.assertEqual(self.client.get(letter_url).status_code, 403)
        self.assertEqual(self.client.get(f"{letter_url}?format=pdf").status_code, 403)
        welcome_after = self.client.get(welcome_url)
        self.assertNotContains(welcome_after, 'View Offer Letter')
        self.assertNotContains(welcome_after, 'Download Offer Letter PDF')
        offer_page = self.client.get(reverse('payments:candidate_offer', kwargs={'token': offer.offer_token}))
        self.assertNotContains(offer_page, 'View 6-Month Internship Offer Letter')
        self.assertNotContains(offer_page, 'Download Offer Letter PDF')

        # Release email template must not expose web view/download portal link
        import re
        from payments.offer_letter_pdf import generate_offer_letter_pdf_bytes
        from payments.services import send_offer_letter_release_email
        from payments.views import _build_letter_ctx
        letter_ctx = _build_letter_ctx(offer)
        pdf_bytes = generate_offer_letter_pdf_bytes(letter_ctx)
        self.assertEqual(pdf_bytes[:4], b'%PDF')
        self.assertEqual(len(re.findall(rb'/Type\s*/Page\b(?!s)', pdf_bytes)), 3)
        with patch('payments.services.dispatch_email_message', return_value=(True, 'Sent')) as mock_send:
            ok_rel, _ = send_offer_letter_release_email(offer, letter_ctx, pdf_bytes, base_url='https://example.com')
            self.assertTrue(ok_rel)
            sent_html = mock_send.call_args.kwargs['html_content']
            self.assertNotIn('/letter/', sent_html)
            self.assertNotIn('View &amp; Download Offer Letter', sent_html)

        # Admin Portal (/thuu/) still previews, downloads 3-page PDF, and releases Offer Letters cleanly
        admin_user = User.objects.create_superuser('ol_admin_test', 'ol@example.com', 'Str0ngAdminPass!9')
        self.client.force_login(admin_user)
        adm_console = self.client.get(reverse('admin_dashboard:offer_letter_detail', kwargs={'offer_id': offer.id}))
        self.assertEqual(adm_console.status_code, 200)
        self.assertContains(adm_console, offer.student.full_name)
        adm_pdf = self.client.get(reverse('admin_dashboard:offer_letter_pdf', kwargs={'offer_id': offer.id}))
        self.assertEqual(adm_pdf.status_code, 200)
        self.assertEqual(adm_pdf['Content-Type'], 'application/pdf')
        self.assertEqual(adm_pdf.content[:4], b'%PDF')
        self.assertEqual(len(re.findall(rb'/Type\s*/Page\b(?!s)', adm_pdf.content)), 3)

    def test_admin_primary_email_sync_and_aligned_dispatch(self):
        from django.contrib.auth.models import User
        from django.core import mail as django_mail
        from django.core.mail.backends.locmem import EmailBackend as LocMemBackend
        from email_service.mailer import dispatch_email_message, _get_primary_from_email

        admin_user = User.objects.create_superuser('sync_mail_admin', 'sync@example.com', 'Str0ngAdminPass!9')
        self.client.force_login(admin_user)
        # Unlock PIN session directly
        SystemSetting.set_value('DB_MANAGER_PIN_HASH', 'dummy_hash')
        sess = self.client.session
        sess['db_pin_unlocked_at'] = 9999999999.0
        sess.save()

        resp = self.client.post(reverse('admin_dashboard:settings'), {
            'action': 'save',
            'smtp_host': 'smtp.gmail.com',
            'smtp_port': '587',
            'smtp_user': 'newrecruit@gmail.com',
            'smtp_password': 'abcd efgh ijkl mnop',
            'smtp_use_tls': 'on',
            'sync_primary_email': 'on',
            'default_from_email': 'BLUE ORIGIN Recruitment <old@gmail.com>',
            'admin_notification_email': 'old@gmail.com',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(SystemSetting.get_value('SMTP_USER'), 'newrecruit@gmail.com')
        self.assertEqual(SystemSetting.get_value('DEFAULT_FROM_EMAIL'), 'BLUE ORIGIN Recruitment <newrecruit@gmail.com>')
        self.assertEqual(SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL'), 'newrecruit@gmail.com')
        self.assertEqual(SystemSetting.get_value('TEAM_EMAIL'), 'newrecruit@gmail.com')
        self.assertEqual(SystemSetting.get_value('PAYMENT_SUPPORT_EMAIL'), 'newrecruit@gmail.com')
        self.assertEqual(SystemSetting.get_value('UPI_GMAIL_USER'), 'newrecruit@gmail.com')
        self.assertEqual(_get_primary_from_email(), 'BLUE ORIGIN Recruitment <newrecruit@gmail.com>')

        django_mail.outbox.clear()
        ok, msg = dispatch_email_message(
            subject='Test Recruitment Email',
            html_content='<p>Hello Candidate</p>',
            text_content='Hello Candidate',
            recipient_email='candidate@example.com',
            inline_logo=False,
            smtp_connection=LocMemBackend(),
        )
        self.assertTrue(ok, msg)
        self.assertEqual(len(django_mail.outbox), 1)
        sent = django_mail.outbox[0]
        self.assertEqual(sent.from_email, 'BLUE ORIGIN Recruitment <newrecruit@gmail.com>')
        self.assertEqual(sent.reply_to, ['BLUE ORIGIN Recruitment <newrecruit@gmail.com>'])
        self.assertTrue(sent.extra_headers.get('Message-ID', '').endswith('@gmail.com>'))

    def test_signed_1tap_admin_approve_and_reject_flow(self):
        from payments.upi_service import sign_upi_admin_action

        offer, _ = _upsert_offer_for_student(self.student1, '', '7999', '3')
        approve_tok = sign_upi_admin_action(offer.id, '777788889999', 'approve')
        reject_tok = sign_upi_admin_action(offer.id, '777788889999', 'reject')
        for bad_ch in ('{', '}', '"', ',', ' '):
            self.assertNotIn(bad_ch, approve_tok)
            self.assertNotIn(bad_ch, reject_tok)

        # Invalid tampered token -> 400
        bad_url = reverse('payments:upi_admin_quick_action', kwargs={'signed_token': 'bad-token'})
        self.assertEqual(self.client.get(bad_url).status_code, 400)

        # Reject GET renders confirm page, POST sets rejected status for polling
        reject_url = reverse('payments:upi_admin_quick_action', kwargs={'signed_token': reject_tok})
        self.assertEqual(self.client.get(reject_url).status_code, 200)
        self.assertEqual(self.client.post(reject_url).status_code, 200)
        offer.refresh_from_db()
        self.assertNotEqual(offer.status, 'paid')

        # Approve POST marks offer Paid
        approve_url = reverse('payments:upi_admin_quick_action', kwargs={'signed_token': approve_tok})
        with patch('payments.views.send_admin_upi_verified_alert') as mock_alert:
            self.assertEqual(self.client.post(approve_url).status_code, 200)
            mock_alert.assert_called_once()
        offer.refresh_from_db()
        self.assertEqual(offer.status, 'paid')
        self.assertEqual(offer.upi_utr, '777788889999')

    def test_partial_payment_combines_into_single_ledger_entry(self):
        from payments.models import PaymentTransactionRecord

        offer, _ = _upsert_offer_for_student(self.student1, '', '5000', '2000')
        req_url = reverse('payments:candidate_request_partial', kwargs={'token': offer.offer_token})
        with patch('payments.views.send_admin_partial_request_alert'):
            resp = self.client.post(req_url, {'amount': '500'})
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp.json().get('ok'))

        offer.refresh_from_db()
        self.assertEqual(offer.partial_status, 'requested')
        self.assertEqual(offer.partial_requested_amount, Decimal('500.00'))

        # Admin approves partial
        offer.partial_status = 'approved'
        offer.upi_amount = Decimal('500.00')
        offer.save(update_fields=['partial_status', 'upi_amount'])

        # Candidate pays ₹500 partial -> Done Partial, remaining ₹1500
        offer.mark_paid_from_upi(utr='111122223333', source='iphone_admin_approve')
        offer.refresh_from_db()
        self.assertNotEqual(offer.status, 'paid')
        self.assertEqual(offer.partial_status, 'partial_paid')
        self.assertEqual(offer.amount_paid_so_far, Decimal('500.00'))
        self.assertEqual(offer.remaining_amount, Decimal('1500.00'))
        self.assertEqual(PaymentTransactionRecord.objects.filter(payment_offer=offer).count(), 1)
        tx = PaymentTransactionRecord.objects.get(payment_offer=offer)
        self.assertEqual(tx.payment_status, 'partial_paid')
        self.assertEqual(tx.paid_amount, Decimal('500.00'))

        # Candidate pays remaining ₹1500 -> Full Paid, combined ONE entry of ₹2000
        offer.mark_paid_from_upi(utr='444455556666', source='iphone_admin_approve')
        offer.refresh_from_db()
        self.student1.refresh_from_db()
        self.assertEqual(offer.status, 'paid')
        self.assertEqual(offer.amount_paid_so_far, Decimal('2000.00'))
        self.assertEqual(offer.remaining_amount, Decimal('0.00'))
        self.assertTrue(self.student1.is_paid)
        self.assertEqual(self.student1.paid_amount, Decimal('2000.00'))
        self.assertEqual(PaymentTransactionRecord.objects.filter(payment_offer=offer).count(), 1)
        tx.refresh_from_db()
        self.assertEqual(tx.payment_status, 'paid')
        self.assertEqual(tx.paid_amount, Decimal('2000.00'))
        self.assertIn('111122223333', tx.razorpay_payment_id)
        self.assertIn('444455556666', tx.razorpay_payment_id)

    def test_fake_and_duplicate_utr_blocked(self):
        from payments.upi_service import validate_upi_utr

        offer1, _ = _upsert_offer_for_student(self.student1, '', '5000', '1000')
        offer2, _ = _upsert_offer_for_student(self.student2, '', '5000', '1000')

        for fake in ('111111111111', '000000000000', '123456789012', '987654321098', '12345'):
            ok, _, _ = validate_upi_utr(fake, offer=offer1)
            self.assertFalse(ok, f"Expected fake UTR {fake} to be rejected")

        # Mark offer1 paid with a real-looking UTR
        offer1.mark_paid_from_upi(utr='635686244567', source='iphone_admin_approve')

        # Reusing that same UTR on offer2 must be blocked
        ok_dup, _, err_dup = validate_upi_utr('635686244567', offer=offer2)
        self.assertFalse(ok_dup)
        self.assertIn('already been used', err_dup)

    def test_self_emails_and_promos_never_trigger_false_positive_paid(self):
        # BLUE ORIGIN's own alert emails must ALWAYS be rejected
        for subj, body, sender in [
            (
                '[ACTION NEEDED] Verify ₹5.00 from Candidate (UTR: 635686244567)',
                'Did you receive ₹5.00 in Paytm? Payment received check.',
                'blueoriginhr@gmail.com',
            ),
            (
                '[BLUE ORIGIN] UPI Payment Verified: ₹5.00 from Candidate',
                'INR 5.00 credited to your account via UPI.',
                'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>',
            ),
            (
                'Cashback offer: Win up to Rs. 500 on UPI',
                'You have received a cashback offer up to Rs. 500 on your account.',
                'offers@someapp.com',
            ),
            (
                'Rs. 500.00 debited from your A/c XX1234',
                'Rs. 500.00 debited via UPI. Not credited.',
                'alerts@hdfcbank.net',
            ),
        ]:
            is_credit, _, _ = parse_bank_credit_alert(subj, body, sender=sender)
            self.assertFalse(is_credit, f"False positive on email: {subj}")

    def test_upi_app_deep_links_render_on_checkout(self):
        offer, _ = _upsert_offer_for_student(self.student1, '', '7999', '2999')
        proceed_url = reverse('payments:candidate_offer_proceed', kwargs={'token': offer.offer_token})
        self.client.post(proceed_url, {'accept_terms': 'on'})
        upi_url = reverse('payments:candidate_upi_checkout', kwargs={'token': offer.offer_token})
        resp = self.client.get(upi_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, f"BLUE_ORIGIN_UPI_QR_{resp.context['qr_tr_code']}.png")
        self.assertContains(resp, 'Rotates in')
        self.assertContains(resp, 'Save QR to Gallery')
        self.assertContains(resp, '₹500')
        self.assertContains(resp, '₹1,000')
        self.assertContains(resp, 'Request Admin Approval')

    def test_public_enroll_saves_request_without_payment_gateway(self):
        from portal.models import Course, CourseEnrollment

        course = Course.objects.create(
            title='AI & ML Industrial Internship',
            slug='ai-ml-test-future',
            domain=self.domain,
            price=Decimal('4999.00'),
            original_price=Decimal('7999.00'),
            is_active=True,
        )

        # /enroll/ page must show future-payment notice with zero Razorpay/UPI payment gateway launch
        enroll_page = self.client.get(reverse('portal:enroll_course', kwargs={'course_slug': course.slug}))
        self.assertEqual(enroll_page.status_code, 200)
        self.assertContains(enroll_page, 'We will accept direct payments on this enrollment page in the future')
        self.assertNotContains(enroll_page, 'checkout.razorpay.com')

        order_resp = self.client.post(
            reverse('portal:create_enrollment_order'),
            data=json.dumps({
                'course_id': course.id,
                'full_name': 'Baji Student',
                'email': 'baji.enroll@example.com',
                'phone': '9494422654',
                'college_name': 'LPU',
                'branch': 'CSE',
                'year_of_study': '4th Year / Final',
            }),
            content_type='application/json',
        )
        self.assertEqual(order_resp.status_code, 200)
        o_data = order_resp.json()
        self.assertTrue(o_data['ok'])
        self.assertEqual(o_data['mode'], 'future_payment')
        self.assertIn('future', o_data['message'].lower())

        enrollment = CourseEnrollment.objects.get(enrollment_token=o_data['enrollment_token'])
        self.assertEqual(enrollment.status, 'pending')

        # Direct /enroll/upi/<token>/ redirects cleanly back to /enroll/
        upi_redirect = self.client.get(reverse('portal:course_upi_checkout', kwargs={'enrollment_token': enrollment.enrollment_token}))
        self.assertRedirects(upi_redirect, reverse('portal:enroll'))

        # Admin Send Payment Link -> Auto-UPI QR checkout remains active & unaffected
        offer, err = _upsert_offer_for_student(self.student1, '', '7999', '2999')
        self.assertEqual(err, '')
        self.client.post(reverse('payments:candidate_offer_proceed', kwargs={'token': offer.offer_token}), {'accept_terms': 'on'})
        offer_upi_resp = self.client.get(reverse('payments:candidate_upi_checkout', kwargs={'token': offer.offer_token}))
        self.assertEqual(offer_upi_resp.status_code, 200)
        self.assertContains(offer_upi_resp, 'heisenberg00@pytes')
        self.assertContains(offer_upi_resp, 'data:image/png;base64,')

    def test_upi_screenshot_upload_optimization_and_admin_approval(self):
        from io import BytesIO
        from PIL import Image
        from django.contrib.auth.models import User
        from django.core.files.uploadedfile import SimpleUploadedFile
        from payments.upi_service import sign_upi_admin_action

        offer, _ = _upsert_offer_for_student(self.student1, '', '7999', '1999')
        self.client.post(reverse('payments:candidate_offer_proceed', kwargs={'token': offer.offer_token}), {'accept_terms': 'on'})
        checkout_resp = self.client.get(reverse('payments:candidate_upi_checkout', kwargs={'token': offer.offer_token}))
        qr_token = checkout_resp.context['qr_token']
        qr_img_1 = checkout_resp.context['qr_data_uri']
        upi_uri_1 = checkout_resp.context['upi_uri']
        status_url = reverse('payments:candidate_upi_status', kwargs={'token': offer.offer_token})
        refresh_url = reverse('payments:candidate_upi_refresh', kwargs={'token': offer.offer_token})

        # Tampered QR token must be blocked (403) and return a fresh rotated QR
        tamper_resp = self.client.post(status_url, {'upi_utr': '728194650123', 'qr_token': 'tampered.bad.sig'})
        self.assertEqual(tamper_resp.status_code, 403)
        self.assertTrue(tamper_resp.json().get('qr_tampered'))
        fresh_qr = tamper_resp.json().get('fresh_qr') or {}
        self.assertTrue(fresh_qr.get('qr_token'))
        self.assertNotEqual(fresh_qr.get('qr_data_uri'), qr_img_1)
        self.assertNotEqual(fresh_qr.get('upi_uri'), upi_uri_1)
        qr_token = fresh_qr['qr_token']

        # Manual/5-min dynamic QR rotation generates another brand-new QR & invalidates old token
        rot_resp = self.client.post(refresh_url, {'force': '1'})
        self.assertEqual(rot_resp.status_code, 200)
        rot_data = rot_resp.json()
        self.assertTrue(rot_data.get('ok'))
        self.assertNotEqual(rot_data.get('qr_token'), qr_token)
        self.assertNotEqual(rot_data.get('qr_data_uri'), fresh_qr.get('qr_data_uri'))

        # Old superseded qr_token must be rejected (409)
        old_resp = self.client.post(status_url, {'upi_utr': '728194650123', 'qr_token': qr_token})
        self.assertEqual(old_resp.status_code, 409)
        active_qr_token = old_resp.json()['fresh_qr']['qr_token']

        # Malicious SVG pretending to be screenshot must be blocked (400)
        evil_svg = SimpleUploadedFile('shot.svg', b'<svg onload=alert(1)></svg>', content_type='image/svg+xml')
        bad_resp = self.client.post(status_url, {'upi_utr': '728194650123', 'qr_token': active_qr_token, 'upi_screenshot': evil_svg})
        self.assertEqual(bad_resp.status_code, 400)

        # Valid PNG screenshot uploaded alongside 12-digit UTR & active qr_token -> optimized JPEG stored cleanly
        buf = BytesIO()
        Image.new('RGB', (400, 700), color=(37, 99, 235)).save(buf, format='PNG')
        good_png = SimpleUploadedFile('gpay_receipt.png', buf.getvalue(), content_type='image/png')

        with patch('payments.views.verify_upi_payments_via_gmail', return_value=(True, 0, 'Checked')), \
                patch('payments.views.send_admin_utr_submitted_alert') as mock_alert:
            ok_resp = self.client.post(status_url, {'upi_utr': '728194650123', 'qr_token': active_qr_token, 'upi_screenshot': good_png})
        self.assertEqual(ok_resp.status_code, 200)
        payload = ok_resp.json()
        self.assertTrue(payload.get('screenshot_url'))
        self.assertIn('https://wa.me/919494422654?text=', payload.get('whatsapp_share_url', ''))
        self.assertEqual(payload.get('whatsapp_display'), '+91 9494422654')
        mock_alert.assert_called_once()

        offer.refresh_from_db()
        try:
            self.assertTrue(bool(offer.upi_screenshot))
            self.assertTrue(offer.upi_screenshot.name.endswith('.jpg'))

            # 1-tap quick action screen displays the uploaded screenshot preview
            tok = sign_upi_admin_action(offer.id, '728194650123', 'approve')
            qa_resp = self.client.get(reverse('payments:upi_admin_quick_action', kwargs={'signed_token': tok}))
            self.assertEqual(qa_resp.status_code, 200)
            self.assertContains(qa_resp, offer.upi_screenshot.url)

            # Admin Approve UPI endpoint marks offer paid cleanly (without auto-sending Offer Letter)
            # and standalone #hiddenUpiActionForm is outside batchSendOfferForm (zero nested <form>s)
            admin_user = User.objects.create_superuser('upi_admin_test', 'admin@example.com', 'Str0ngAdminPass!9')
            self.client.force_login(admin_user)

            # Database Management -> Payment Screenshots & Offers tab renders uploaded screenshot preview
            SystemSetting.set_value('DB_MANAGER_PIN_HASH', 'dummy_hash')
            sess = self.client.session
            sess['db_pin_unlocked_at'] = 9999999999.0
            sess.save()
            db_offers_resp = self.client.get(reverse('admin_dashboard:database_model', kwargs={'model_name': 'payment_offers'}))
            self.assertEqual(db_offers_resp.status_code, 200)
            self.assertContains(db_offers_resp, offer.upi_screenshot.url)
            self.assertContains(db_offers_resp, 'View Screenshot')

            spl_html = self.client.get(reverse('admin_dashboard:send_payment_link')).content.decode('utf-8')
            self.assertIn('id="hiddenUpiActionForm"', spl_html)
            self.assertIn('upi-action-btn', spl_html)
            self.assertNotIn('action="/thuu/send-payment-link/upi-action/" class="d-inline"', spl_html)

            with patch('payments.views.send_admin_upi_verified_alert'):
                adm_resp = self.client.post(
                    reverse('admin_dashboard:admin_offer_upi_action'),
                    {'offer_id': offer.id, 'decision': 'approve'},
                )
            self.assertEqual(adm_resp.status_code, 302)
            offer.refresh_from_db()
            self.assertEqual(offer.status, 'paid')
            self.assertFalse(offer.offer_letter_released)

            # Later, Admin clicks Release Offer Letter -> sends official 3-page PDF
            with patch('payments.services.dispatch_email_message', return_value=(True, 'Sent')) as mock_ol:
                rel_resp = self.client.post(
                    reverse('admin_dashboard:release_offer_letter'),
                    {'single_student_id': self.student1.id},
                    HTTP_X_REQUESTED_WITH='XMLHttpRequest',
                )
            self.assertEqual(rel_resp.status_code, 200)
            self.assertTrue(rel_resp.json().get('ok'))
            offer.refresh_from_db()
            self.assertTrue(offer.offer_letter_released)
            mock_ol.assert_called_once()

            # Even a brand-new student with NO prior offer/UTR can be Approved individually via student_id
            with patch('payments.views.send_admin_upi_verified_alert'):
                stu2_resp = self.client.post(
                    reverse('admin_dashboard:admin_offer_upi_action'),
                    {'student_id': self.student2.id, 'decision': 'approve'},
                )
            self.assertEqual(stu2_resp.status_code, 302)
            self.student2.refresh_from_db()
            self.assertTrue(self.student2.is_paid)
            self.assertEqual(self.student2.payment_offers.first().status, 'paid')
        finally:
            if offer.upi_screenshot:
                offer.upi_screenshot.delete(save=False)

    def test_auto_whatsapp_media_push_and_sms_otp(self):
        from core.sms_service import send_sms_otp
        from payments.whatsapp_service import send_whatsapp_auto_notification

        class _OkResp:
            status_code = 200
            text = '{"sid":"SM123"}'
            def json(self):
                return {'id': 'media_123', 'sid': 'SM123'}

        # 1. Twilio WhatsApp Sandbox media push to +919494422654
        SystemSetting.set_value('ADMIN_WHATSAPP_NUMBER', '919494422654')
        SystemSetting.set_value('TWILIO_ACCOUNT_SID', 'AC_TEST_SID')
        SystemSetting.set_value('TWILIO_AUTH_TOKEN', 'test_auth_tok')
        SystemSetting.set_value('TWILIO_FROM_NUMBER', '+15005550006')
        SystemSetting.set_value('TWILIO_WHATSAPP_FROM', 'whatsapp:+14155238886')
        with patch('payments.whatsapp_service.requests.post', return_value=_OkResp()) as mock_wa:
            ok_wa, msg_wa = send_whatsapp_auto_notification(
                'UTR: 728194650123',
                image_url='https://blueorigin.pythonanywhere.com/media/shot.jpg',
            )
            self.assertTrue(ok_wa)
            self.assertIn('+919494422654', msg_wa)
            sent_data = mock_wa.call_args.kwargs['data']
            self.assertEqual(sent_data['To'], 'whatsapp:+919494422654')
            self.assertEqual(sent_data['MediaUrl'], 'https://blueorigin.pythonanywhere.com/media/shot.jpg')

        # 2. Twilio SMS OTP delivery to +919494422654
        with patch('core.sms_service.requests.post', return_value=_OkResp()) as mock_sms:
            ok_sms, msg_sms = send_sms_otp('9494422654', '654321')
            self.assertTrue(ok_sms)
            self.assertIn('+919494422654', msg_sms)
            sms_data = mock_sms.call_args.kwargs['data']
            self.assertEqual(sms_data['To'], '+919494422654')
            self.assertIn('654321', sms_data['Body'])

    def test_live_admin_pending_approvals_and_partial_auto_qr_update(self):
        from django.contrib.auth.models import User

        offer, _ = _upsert_offer_for_student(self.student1, '', '7999', '4999')
        self.client.post(reverse('payments:candidate_offer_proceed', kwargs={'token': offer.offer_token}), {'accept_terms': 'on'})
        checkout_before = self.client.get(reverse('payments:candidate_upi_checkout', kwargs={'token': offer.offer_token}))
        self.assertContains(checkout_before, '₹4999.00')

        # 1. Candidate requests ₹500 partial approval
        with patch('payments.views.send_admin_partial_request_alert'):
            req_resp = self.client.post(
                reverse('payments:candidate_request_partial', kwargs={'token': offer.offer_token}),
                data=json.dumps({'amount': 500}),
                content_type='application/json',
            )
        self.assertEqual(req_resp.status_code, 200)
        self.assertEqual(req_resp.json().get('partial_status'), 'requested')

        # 2. Admin live pending-approvals API surfaces the partial request across every Admin page
        admin_user = User.objects.create_superuser('partial_popup_admin', 'ppa@example.com', 'Str0ngAdminPass!9')
        adm_client = self.client_class()
        adm_client.force_login(admin_user)
        api_url = reverse('admin_dashboard:api_pending_approvals')
        pending_resp = adm_client.get(api_url)
        self.assertEqual(pending_resp.status_code, 200)
        pdata = pending_resp.json()
        self.assertEqual(len(pdata['pending_partials']), 1)
        self.assertEqual(pdata['pending_partials'][0]['offer_id'], offer.id)
        self.assertEqual(pdata['pending_partials'][0]['requested_amount'], '500.00')

        # 3. Admin approves ₹500 partial via AJAX popup -> returns message, updates QR amount, rotates old QR
        app_resp = adm_client.post(
            pdata['partial_action_url'],
            {'offer_id': offer.id, 'decision': 'approve'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(app_resp.status_code, 200)
        app_json = app_resp.json()
        self.assertTrue(app_json.get('ok'))
        self.assertIn('Approved partial payment of ₹500.00', app_json.get('message', ''))

        # 4. Pending approvals API clears cleanly
        self.assertEqual(adm_client.get(api_url).json()['total_count'], 0)

        # 5. Candidate polling sees approved status + ₹500 payable + qr_expired so UI rotates QR & switches to QR tab
        status_json = self.client.get(reverse('payments:candidate_upi_status', kwargs={'token': offer.offer_token})).json()
        self.assertEqual(status_json['partial_status'], 'approved')
        self.assertEqual(status_json['current_payable'], '500.00')
        self.assertTrue(status_json['qr_expired'])

        # Refreshing QR generates a valid ₹500 UPI QR URI
        rot_json = self.client.post(reverse('payments:candidate_upi_refresh', kwargs={'token': offer.offer_token})).json()
        self.assertTrue(rot_json['ok'])
        self.assertIn('am=500.00', rot_json['upi_uri'])
