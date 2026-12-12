from datetime import date, time
from decimal import Decimal
import hashlib
import hmac
from unittest.mock import patch
import uuid

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    Astrologer,
    Booking,
    ConsultationTopic,
    CustomUser,
    Language,
    TimeSlot,
)


TEST_NOTIFICATION_API_KEY = 'test-booking-notification-secret-key-12345'


@override_settings(BOOKING_NOTIFICATION_API_KEY=TEST_NOTIFICATION_API_KEY)
class BookingNotificationSupportTests(APITestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            email='customer@example.com',
            first_name='Customer',
            last_name='Name',
            phone='+911111111111',
            password='StrongPassword123!',
        )
        self.language = Language.objects.create(name='Malayalam', code='ml')
        self.topic = ConsultationTopic.objects.create(
            name='Career',
            description='Career consultation',
        )
        self.astrologer = Astrologer.objects.create(
            name='Astrologer Name',
            bio='Experienced Vedic astrologer',
            experience_years=10,
            consultation_types='book_call',
            price_per_minute=Decimal('50.00'),
        )
        self.astrologer.languages.add(self.language)
        self.time_slot = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 4),
            time=time(10, 0, 0),
            period='morning',
            is_booked=False,
        )

    def _auth_headers(self, token=TEST_NOTIFICATION_API_KEY):
        return {'HTTP_AUTHORIZATION': f'Bearer {token}'}

    def _notification_url(self, booking_id):
        return f'/api/internal/bookings/{booking_id}/notification-data/'

    def _create_booking_payload(self, time_slot=None, **overrides):
        payload = {
            'user': self.user.id,
            'astrologer': self.astrologer.id,
            'language': self.language.id,
            'topic': self.topic.id,
            'time_slot': (time_slot or self.time_slot).id,
            'consultation_type': 'book_call',
            'duration_minutes': 30,
            'amount': '500.00',
            'notes': 'Career guidance',
        }
        payload.update(overrides)
        return payload

    # ------------------------------------------------------------------
    # Booking contact_phone persistence tests
    # ------------------------------------------------------------------

    def test_booking_create_saves_customer_whatsapp_number_in_contact_phone(self):
        whatsapp_number = '+919876543210'
        response = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(contact_phone=whatsapp_number),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get()
        self.assertEqual(str(response.data['id']), str(booking.id))
        self.assertEqual(response.data['booking_reference'], booking.booking_reference)
        self.assertEqual(response.data['status'], 'pending')
        self.assertEqual(booking.contact_phone, whatsapp_number)
        self.assertNotEqual(booking.contact_phone, self.user.phone)
        self.assertEqual(response.data['contact_phone'], whatsapp_number)

    def test_booking_create_read_only_fields_cannot_be_overridden(self):
        response = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(
                status='confirmed',
                booking_reference='BKFORGED1234',
            ),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get()
        self.assertEqual(booking.status, 'pending')
        self.assertEqual(response.data['status'], 'pending')
        self.assertNotEqual(booking.booking_reference, 'BKFORGED1234')
        self.assertEqual(str(response.data['id']), str(booking.id))

    def test_booking_create_without_contact_phone_preserves_backward_compatibility(self):
        response = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get()
        self.assertIsNone(booking.contact_phone)
        self.assertNotEqual(booking.contact_phone, self.user.phone)

    def test_booking_create_blank_contact_phone_stored_as_none_without_user_phone_fallback(self):
        response = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(contact_phone='   '),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get()
        self.assertIsNone(booking.contact_phone)
        self.assertNotEqual(booking.contact_phone, self.user.phone)

    def test_separate_bookings_for_same_user_keep_their_own_whatsapp_numbers(self):
        slot_two = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 5),
            time=time(11, 0, 0),
            period='morning',
            is_booked=False,
        )

        res1 = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(
                time_slot=self.time_slot,
                contact_phone='+919876543210',
            ),
            format='json',
        )
        res2 = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(
                time_slot=slot_two,
                contact_phone='+919123456789',
            ),
            format='json',
        )

        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)

        booking1 = Booking.objects.get(time_slot=self.time_slot)
        booking2 = Booking.objects.get(time_slot=slot_two)
        self.assertEqual(booking1.contact_phone, '+919876543210')
        self.assertEqual(booking2.contact_phone, '+919123456789')

    # ------------------------------------------------------------------
    # Internal notification-data API payload tests
    # ------------------------------------------------------------------

    def test_notification_api_returns_exact_confirmed_booking_details(self):
        booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.time_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            payment_id='pay_TestRazorpay123',
            contact_phone='+919876543210',
        )

        response = self.client.get(
            self._notification_url(booking.id),
            **self._auth_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                'booking_id': str(booking.id),
                'booking_reference': booking.booking_reference,
                'status': 'confirmed',
                'customer_name': 'Customer Name',
                'customer_email': 'customer@example.com',
                'whatsapp_number': '+919876543210',
                'astrologer_name': 'Astrologer Name',
                'consultation_date': '2026-12-04',
                'consultation_time': '10:00:00',
                'duration_minutes': 30,
                'language': 'Malayalam',
                'topic': 'Career',
                'amount': '500.00',
                'payment_id': 'pay_TestRazorpay123',
            },
        )
        # Ensure consultation_date comes from TimeSlot.date, not Booking.created_at
        self.assertEqual(response.json()['consultation_date'], self.time_slot.date.isoformat())
        self.assertNotEqual(response.json()['whatsapp_number'], self.user.phone)

    def test_notification_api_handles_missing_contact_phone_without_substituting_user_phone(self):
        for contact_value in (None, '', '   '):
            slot = TimeSlot.objects.create(
                astrologer=self.astrologer,
                date=date(2026, 12, 6),
                time=time(10 + (0 if contact_value is None else (1 if contact_value == '' else 2)), 0, 0),
                period='morning',
            )
            booking = Booking.objects.create(
                user=self.user,
                astrologer=self.astrologer,
                language=self.language,
                topic=self.topic,
                time_slot=slot,
                consultation_type='book_call',
                duration_minutes=30,
                amount=Decimal('500.00'),
                status='confirmed',
                payment_id='pay_NoWhatsapp',
                contact_phone=contact_value,
            )

            response = self.client.get(
                self._notification_url(booking.id),
                **self._auth_headers(),
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            data = response.json()
            self.assertIsNone(data['whatsapp_number'])
            self.assertNotEqual(data['whatsapp_number'], self.user.phone)
            self.assertEqual(data['customer_email'], 'customer@example.com')

    def test_notification_api_returns_actual_status_for_cancelled_booking(self):
        booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.time_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='cancelled',
            payment_id='pay_Cancelled123',
            contact_phone='+919876543210',
        )

        response = self.client.get(
            self._notification_url(booking.id),
            **self._auth_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['status'], 'cancelled')
        self.assertNotEqual(data['status'], 'confirmed')

    def test_notification_api_returns_pending_and_payment_failed_as_non_confirmed(self):
        pending_booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.time_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='pending',
            contact_phone='+919876543210',
        )
        failed_slot = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 5),
            time=time(14, 0, 0),
            period='afternoon',
        )
        failed_booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=failed_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='payment_failed',
            contact_phone='+919876543210',
        )

        pending_res = self.client.get(
            self._notification_url(pending_booking.id),
            **self._auth_headers(),
        )
        failed_res = self.client.get(
            self._notification_url(failed_booking.id),
            **self._auth_headers(),
        )

        self.assertEqual(pending_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pending_res.json()['status'], 'pending')
        self.assertIsNone(pending_res.json()['payment_id'])
        self.assertNotEqual(pending_res.json()['status'], 'confirmed')

        self.assertEqual(failed_res.status_code, status.HTTP_200_OK)
        self.assertEqual(failed_res.json()['status'], 'payment_failed')
        self.assertNotEqual(failed_res.json()['status'], 'confirmed')

    def test_notification_api_handles_missing_time_slot_without_using_created_at(self):
        booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=None,
            consultation_type='speak_now',
            duration_minutes=15,
            amount=Decimal('250.00'),
            status='confirmed',
            payment_id='pay_SpeakNow',
            contact_phone='+919876543210',
        )

        response = self.client.get(
            self._notification_url(booking.id),
            **self._auth_headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertIsNone(data['consultation_date'])
        self.assertIsNone(data['consultation_time'])

    def test_notification_api_returns_404_for_unknown_booking_when_authorized(self):
        response = self.client.get(
            self._notification_url(uuid.uuid4()),
            **self._auth_headers(),
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # ------------------------------------------------------------------
    # Internal API security & read-only enforcement tests
    # ------------------------------------------------------------------

    def test_notification_api_rejects_missing_or_invalid_credentials_with_401(self):
        booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.time_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919876543210',
        )
        url = self._notification_url(booking.id)

        # Missing Authorization header
        self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

        # Wrong secret
        self.assertEqual(
            self.client.get(url, HTTP_AUTHORIZATION='Bearer wrong-secret').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Wrong auth scheme
        self.assertEqual(
            self.client.get(url, HTTP_AUTHORIZATION=f'Token {TEST_NOTIFICATION_API_KEY}').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Raw secret without Bearer prefix
        self.assertEqual(
            self.client.get(url, HTTP_AUTHORIZATION=TEST_NOTIFICATION_API_KEY).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Empty Bearer token
        self.assertEqual(
            self.client.get(url, HTTP_AUTHORIZATION='Bearer ').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Extra token parts
        self.assertEqual(
            self.client.get(
                url,
                HTTP_AUTHORIZATION=f'Bearer {TEST_NOTIFICATION_API_KEY} extra',
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Unauthorized request to nonexistent booking returns 401 (does not leak 404)
        self.assertEqual(
            self.client.get(self._notification_url(uuid.uuid4())).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Session authentication alone must NOT grant access
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.logout()

    @override_settings(BOOKING_NOTIFICATION_API_KEY='')
    def test_notification_api_fails_securely_when_server_secret_is_missing(self):
        booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.time_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919876543210',
        )
        url = self._notification_url(booking.id)

        self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.get(url, HTTP_AUTHORIZATION='Bearer ').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(url, HTTP_AUTHORIZATION='Bearer anything').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_notification_api_is_read_only(self):
        booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.time_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919876543210',
        )
        url = self._notification_url(booking.id)

        self.assertEqual(
            self.client.post(url, {}, format='json', **self._auth_headers()).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.put(url, {}, format='json', **self._auth_headers()).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.patch(url, {}, format='json', **self._auth_headers()).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.delete(url, **self._auth_headers()).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # ------------------------------------------------------------------
    # Regression tests for existing auth, booking, payment & cancel APIs
    # ------------------------------------------------------------------

    def test_existing_register_and_login_apis_continue_working(self):
        register_res = self.client.post(
            '/api/auth/register/',
            {
                'first_name': 'New',
                'last_name': 'User',
                'phone': '+919000000001',
                'email': 'newuser@example.com',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
            },
            format='json',
        )
        self.assertEqual(register_res.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', register_res.data)
        self.assertIn('refresh', register_res.data)
        self.assertEqual(register_res.data['user']['email'], 'newuser@example.com')

        login_res = self.client.post(
            '/api/auth/login/',
            {
                'email': 'newuser@example.com',
                'password': 'StrongPassword123!',
            },
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', login_res.data)
        self.assertIn('refresh', login_res.data)
        self.assertEqual(login_res.data['user']['email'], 'newuser@example.com')

    def test_existing_verify_payment_and_cancel_flow_with_notification_api(self):
        # 1. Create booking with customer-entered WhatsApp number
        create_res = self.client.post(
            '/api/bookings/',
            self._create_booking_payload(contact_phone='+919876543210'),
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get()
        self.assertEqual(booking.status, 'pending')

        # 2. Before payment verification, notification API reports pending (not eligible)
        pre_pay_res = self.client.get(
            self._notification_url(booking.id),
            **self._auth_headers(),
        )
        self.assertEqual(pre_pay_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pre_pay_res.json()['status'], 'pending')

        # 3. Verify Razorpay payment via existing VerifyPaymentView
        razorpay_secret = 'test_razorpay_secret'
        order_id = 'order_TestOrder123'
        payment_id = 'pay_TestPayment456'
        signature = hmac.new(
            razorpay_secret.encode('utf-8'),
            f'{order_id}|{payment_id}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

        self.client.force_authenticate(user=self.user)
        with patch('api.views.config', return_value=razorpay_secret), \
             patch('api.whatsapp_service._post_json', return_value=(200, '{"messages": [{"id": "wamid.verifyflow"}]}')):
            verify_res = self.client.post(
                f'/api/bookings/{booking.id}/verify-payment/',
                {
                    'razorpay_order_id': order_id,
                    'razorpay_payment_id': payment_id,
                    'razorpay_signature': signature,
                },
                format='json',
            )
        self.client.force_authenticate(user=None)

        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)
        self.assertEqual(verify_res.data['status'], 'confirmed')
        self.assertEqual(verify_res.data['payment_id'], payment_id)

        # 4. After verification, notification API returns confirmed + payment_id + contact_phone
        confirmed_res = self.client.get(
            self._notification_url(booking.id),
            **self._auth_headers(),
        )
        self.assertEqual(confirmed_res.status_code, status.HTTP_200_OK)
        confirmed_data = confirmed_res.json()
        self.assertEqual(confirmed_data['status'], 'confirmed')
        self.assertEqual(confirmed_data['payment_id'], payment_id)
        self.assertEqual(confirmed_data['whatsapp_number'], '+919876543210')
        self.assertEqual(confirmed_data['customer_email'], 'customer@example.com')

        # 5. Cancel booking via existing cancel action
        cancel_res = self.client.post(f'/api/bookings/{booking.id}/cancel/')
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_res.data['status'], 'cancelled')

        # 6. Notification API immediately reflects cancelled status for reminder skip check
        cancelled_res = self.client.get(
            self._notification_url(booking.id),
            **self._auth_headers(),
        )
        self.assertEqual(cancelled_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cancelled_res.json()['status'], 'cancelled')


TEST_WHATSAPP_TOKEN = 'fake-whatsapp-access-token-never-expose'
TEST_WHATSAPP_PHONE_ID = '1434518103084418'
TEST_WHATSAPP_WABA_ID = '5810035882554913'
TEST_WHATSAPP_API_VERSION = 'v25.0'


@override_settings(
    WHATSAPP_ACCESS_TOKEN=TEST_WHATSAPP_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID=TEST_WHATSAPP_PHONE_ID,
    WHATSAPP_BUSINESS_ACCOUNT_ID=TEST_WHATSAPP_WABA_ID,
    WHATSAPP_API_VERSION=TEST_WHATSAPP_API_VERSION,
)
class WhatsAppServiceTests(APITestCase):
    def test_phone_normalization_preserves_country_code(self):
        from .whatsapp_service import normalize_whatsapp_phone

        self.assertEqual(normalize_whatsapp_phone('+91 98765-43210'), '919876543210')
        self.assertEqual(normalize_whatsapp_phone('919876543210'), '919876543210')
        self.assertEqual(normalize_whatsapp_phone('+1 (415) 555-2671'), '14155552671')
        self.assertEqual(normalize_whatsapp_phone('+44 7911 123456'), '447911123456')
        self.assertEqual(normalize_whatsapp_phone('+971-50-123-4567'), '971501234567')

    def test_phone_normalization_rejects_invalid_or_local_leading_zero_numbers(self):
        from .whatsapp_service import normalize_whatsapp_phone

        for bad_phone in (None, '', '   ', '09876543210', '12345', '1234567890123456', '+91abc12345', '+91+9876543210'):
            with self.assertRaises(ValueError):
                normalize_whatsapp_phone(bad_phone)

    @patch('api.whatsapp_service._post_json')
    def test_send_whatsapp_message_success(self, mock_post):
        import json
        from .whatsapp_service import send_whatsapp_message

        mock_post.return_value = (
            200,
            json.dumps({
                'messaging_product': 'whatsapp',
                'contacts': [{'input': '919876543210', 'wa_id': '919876543210'}],
                'messages': [{'id': 'wamid.HBgMOTE5ODc2NTQzMjEwVAg='}],
            }),
        )

        result = send_whatsapp_message('+91 98765-43210', 'Hello World!')

        self.assertEqual(
            result,
            {
                'success': True,
                'message_id': 'wamid.HBgMOTE5ODc2NTQzMjEwVAg=',
                'recipient': '919876543210',
                'status_code': 200,
                'error': None,
            },
        )
        mock_post.assert_called_once()
        call_args, call_kwargs = mock_post.call_args
        url, headers, payload = call_args
        self.assertEqual(
            url,
            f'https://graph.facebook.com/{TEST_WHATSAPP_API_VERSION}/{TEST_WHATSAPP_PHONE_ID}/messages',
        )
        self.assertEqual(headers['Authorization'], f'Bearer {TEST_WHATSAPP_TOKEN}')
        self.assertEqual(headers['Content-Type'], 'application/json')
        self.assertEqual(payload['messaging_product'], 'whatsapp')
        self.assertEqual(payload['to'], '919876543210')
        self.assertEqual(payload['type'], 'text')
        self.assertEqual(payload['text']['body'], 'Hello World!')
        self.assertEqual(call_kwargs['timeout'], 15)
        self.assertNotIn(TEST_WHATSAPP_TOKEN, str(result))

    @patch('api.whatsapp_service._post_json')
    def test_send_whatsapp_message_validation_errors_do_not_call_api(self, mock_post):
        from .whatsapp_service import send_whatsapp_message

        bad_phone_res = send_whatsapp_message('09876543210', 'Test')
        self.assertFalse(bad_phone_res['success'])
        self.assertEqual(bad_phone_res['error_code'], 'validation_error')

        empty_msg_res = send_whatsapp_message('+919876543210', '   ')
        self.assertFalse(empty_msg_res['success'])
        self.assertEqual(empty_msg_res['error_code'], 'validation_error')

        long_msg_res = send_whatsapp_message('+919876543210', 'x' * 4097)
        self.assertFalse(long_msg_res['success'])
        self.assertEqual(long_msg_res['error_code'], 'validation_error')

        mock_post.assert_not_called()

    @override_settings(WHATSAPP_ACCESS_TOKEN='', WHATSAPP_PHONE_NUMBER_ID='')
    @patch('api.whatsapp_service._post_json')
    def test_send_whatsapp_message_missing_credentials_fails_safely(self, mock_post):
        from .whatsapp_service import send_whatsapp_message

        result = send_whatsapp_message('+919876543210', 'Hello')

        self.assertFalse(result['success'])
        self.assertEqual(result['error_code'], 'not_configured')
        self.assertIsNone(result['message_id'])
        mock_post.assert_not_called()

    @patch('api.whatsapp_service._post_json')
    def test_send_whatsapp_message_handles_meta_api_error_without_exposing_token(self, mock_post):
        import json
        from .whatsapp_service import send_whatsapp_message

        mock_post.return_value = (
            400,
            json.dumps({
                'error': {
                    'message': f'Recipient not allowed (leaked {TEST_WHATSAPP_TOKEN})',
                    'type': 'OAuthException',
                    'code': 131030,
                }
            }),
        )

        with self.assertLogs('api.whatsapp_service', level='ERROR') as cm:
            result = send_whatsapp_message('+919876543210', 'Hello')

        self.assertFalse(result['success'])
        self.assertEqual(result['status_code'], 400)
        self.assertEqual(result['error_code'], 131030)
        self.assertNotIn(TEST_WHATSAPP_TOKEN, str(result))
        self.assertNotIn(TEST_WHATSAPP_TOKEN, '\n'.join(cm.output))

    @patch('api.whatsapp_service._post_json')
    def test_send_whatsapp_message_handles_timeout_and_network_errors(self, mock_post):
        from .whatsapp_service import send_whatsapp_message

        mock_post.side_effect = TimeoutError('timed out')
        with self.assertLogs('api.whatsapp_service', level='ERROR') as cm_timeout:
            timeout_res = send_whatsapp_message('+919876543210', 'Hello')
        self.assertFalse(timeout_res['success'])
        self.assertEqual(timeout_res['error_code'], 'timeout')
        self.assertNotIn(TEST_WHATSAPP_TOKEN, str(timeout_res))
        self.assertNotIn(TEST_WHATSAPP_TOKEN, '\n'.join(cm_timeout.output))

        mock_post.side_effect = ConnectionError(f'connection refused {TEST_WHATSAPP_TOKEN}')
        with self.assertLogs('api.whatsapp_service', level='ERROR') as cm_net:
            net_res = send_whatsapp_message('+919876543210', 'Hello')
        self.assertFalse(net_res['success'])
        self.assertEqual(net_res['error_code'], 'network_error')
        self.assertNotIn(TEST_WHATSAPP_TOKEN, str(net_res))
        self.assertNotIn(TEST_WHATSAPP_TOKEN, '\n'.join(cm_net.output))


@override_settings(
    WHATSAPP_ACCESS_TOKEN=TEST_WHATSAPP_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID=TEST_WHATSAPP_PHONE_ID,
    WHATSAPP_BUSINESS_ACCOUNT_ID=TEST_WHATSAPP_WABA_ID,
    WHATSAPP_API_VERSION=TEST_WHATSAPP_API_VERSION,
)
class WhatsAppTestMessageViewTests(APITestCase):
    def setUp(self):
        self.url = '/api/internal/whatsapp/test-send/'
        self.admin_user = CustomUser.objects.create_superuser(
            email='admin@example.com',
            first_name='Admin',
            last_name='User',
            phone='+919000000099',
            password='AdminStrongPassword123!',
        )
        self.regular_user = CustomUser.objects.create_user(
            email='regular@example.com',
            first_name='Regular',
            last_name='User',
            phone='+919000000088',
            password='UserStrongPassword123!',
        )

    @patch('api.whatsapp_service._post_json')
    def test_unauthenticated_and_non_admin_users_are_rejected(self, mock_post):
        # Anonymous
        anon_res = self.client.post(self.url, {'to': '+919876543210'}, format='json')
        self.assertIn(anon_res.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

        # Authenticated regular (non-staff) user
        self.client.force_authenticate(user=self.regular_user)
        user_res = self.client.post(self.url, {'to': '+919876543210'}, format='json')
        self.assertEqual(user_res.status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(user=None)

        mock_post.assert_not_called()

    @patch('api.whatsapp_service._post_json')
    def test_admin_can_send_default_and_custom_test_message(self, mock_post):
        import json
        from .views import DEFAULT_WHATSAPP_TEST_MESSAGE

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.test12345'}]}),
        )

        # Authenticate using Basic Auth (matching Postman / existing DRF BasicAuthentication)
        import base64
        basic_creds = base64.b64encode(
            b'admin@example.com:AdminStrongPassword123!'
        ).decode('ascii')

        res = self.client.post(
            self.url,
            {'to': '+91 98765 43210'},
            format='json',
            HTTP_AUTHORIZATION=f'Basic {basic_creds}',
        )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()['success'], True)
        self.assertEqual(res.json()['message_id'], 'wamid.test12345')
        self.assertEqual(res.json()['recipient'], '919876543210')
        self.assertNotIn(TEST_WHATSAPP_TOKEN, res.content.decode('utf-8'))

        # Verify default Hello World message was sent
        sent_payload = mock_post.call_args[0][2]
        self.assertEqual(sent_payload['text']['body'], DEFAULT_WHATSAPP_TEST_MESSAGE)

        # Custom message
        custom_res = self.client.post(
            self.url,
            {'to': '+1 415 555 2671', 'message': 'Custom test from Punyam'},
            format='json',
            HTTP_AUTHORIZATION=f'Basic {basic_creds}',
        )
        self.assertEqual(custom_res.status_code, status.HTTP_200_OK)
        self.assertEqual(custom_res.json()['recipient'], '14155552671')
        self.assertEqual(mock_post.call_args[0][2]['text']['body'], 'Custom test from Punyam')

    @patch('api.whatsapp_service._post_json')
    def test_admin_validation_upstream_and_method_errors(self, mock_post):
        import json

        self.client.force_authenticate(user=self.admin_user)

        # Missing recipient -> 400
        bad_res = self.client.post(self.url, {}, format='json')
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(bad_res.json()['success'])

        # GET not allowed -> 405
        get_res = self.client.get(self.url)
        self.assertEqual(get_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        # Upstream Meta error -> 502 without leaking token
        mock_post.return_value = (
            401,
            json.dumps({'error': {'message': 'Invalid OAuth access token.', 'code': 190}}),
        )
        with self.assertLogs('api.whatsapp_service', level='ERROR'):
            err_res = self.client.post(self.url, {'to': '+919876543210'}, format='json')
        self.assertEqual(err_res.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertFalse(err_res.json()['success'])
        self.assertEqual(err_res.json()['error_code'], 190)
        self.assertNotIn(TEST_WHATSAPP_TOKEN, err_res.content.decode('utf-8'))

        # Missing credentials -> 503
        with override_settings(WHATSAPP_ACCESS_TOKEN='', WHATSAPP_PHONE_NUMBER_ID=''):
            unconf_res = self.client.post(self.url, {'to': '+919876543210'}, format='json')
        self.assertEqual(unconf_res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(unconf_res.json()['error_code'], 'not_configured')


@override_settings(
    WHATSAPP_ACCESS_TOKEN=TEST_WHATSAPP_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID=TEST_WHATSAPP_PHONE_ID,
    WHATSAPP_BUSINESS_ACCOUNT_ID=TEST_WHATSAPP_WABA_ID,
    WHATSAPP_API_VERSION=TEST_WHATSAPP_API_VERSION,
    WHATSAPP_CONFIRMATION_TEMPLATE='',
    WHATSAPP_REMINDER_TEMPLATE='',
    WHATSAPP_TEMPLATE_LANG='en',
)
class WhatsAppBookingConfirmationAndReminderTests(APITestCase):
    def setUp(self):
        self.admin_user = CustomUser.objects.create_superuser(
            email='wa-admin@example.com',
            first_name='Admin',
            last_name='User',
            phone='+919000000101',
            password='AdminStrongPassword123!',
        )
        self.customer = CustomUser.objects.create_user(
            email='wa-customer@example.com',
            first_name='Asha',
            last_name='Menon',
            phone='+911111111222',
            password='StrongPassword123!',
        )
        self.language = Language.objects.create(name='Malayalam', code='ml')
        self.topic = ConsultationTopic.objects.create(name='Career', description='Career advice')
        self.astrologer = Astrologer.objects.create(
            name='Pandit Ravi',
            bio='Vedic astrologer',
            experience_years=12,
            consultation_types='book_call',
            price_per_minute=Decimal('50.00'),
        )
        self.astrologer.languages.add(self.language)
        self.slot_dec4 = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 4),
            time=time(10, 0, 0),
            period='morning',
            is_booked=True,
        )
        self.slot_dec5 = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 5),
            time=time(14, 30, 0),
            period='afternoon',
            is_booked=True,
        )

    @patch('api.whatsapp_service._post_json')
    def test_booking_confirmation_text_fallback_and_duplicate_prevention(self, mock_post):
        import json
        from .models import BookingHistory
        from .whatsapp_service import send_booking_confirmation_whatsapp

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.confirm001'}]}),
        )

        booking = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec4,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            payment_id='pay_Confirm001',
            contact_phone='+91 94958-18427',
        )

        first = send_booking_confirmation_whatsapp(booking)
        self.assertTrue(first['success'])
        self.assertEqual(first['mode'], 'text')
        self.assertEqual(first['message_id'], 'wamid.confirm001')
        self.assertEqual(first['recipient'], '919495818427')
        self.assertNotEqual(first['recipient'], '911111111222')

        sent_payload = mock_post.call_args[0][2]
        self.assertEqual(sent_payload['type'], 'text')
        self.assertIn('Asha Menon', sent_payload['text']['body'])
        self.assertIn('Pandit Ravi', sent_payload['text']['body'])
        self.assertIn('04 Dec 2026', sent_payload['text']['body'])
        self.assertIn('10:00 AM', sent_payload['text']['body'])
        self.assertIn(booking.booking_reference, sent_payload['text']['body'])
        self.assertTrue(
            BookingHistory.objects.filter(booking=booking, status='wa_confirmed').exists()
        )

        # Second call must not duplicate
        second = send_booking_confirmation_whatsapp(booking)
        self.assertFalse(second['success'])
        self.assertTrue(second['skipped'])
        self.assertEqual(second['reason'], 'already_sent')
        self.assertEqual(mock_post.call_count, 1)

    @override_settings(
        WHATSAPP_CONFIRMATION_TEMPLATE='booking_confirmation',
        WHATSAPP_TEMPLATE_LANG='en',
    )
    @patch('api.whatsapp_service._post_json')
    def test_booking_confirmation_uses_meta_template_when_configured(self, mock_post):
        import json
        from .whatsapp_service import send_booking_confirmation_whatsapp

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.tplconfirm001'}]}),
        )

        booking = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec4,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            payment_id='pay_Tpl001',
            contact_phone='+919495818427',
        )

        res = send_booking_confirmation_whatsapp(booking)
        self.assertTrue(res['success'])
        self.assertEqual(res['mode'], 'template')
        self.assertEqual(res['template_name'], 'booking_confirmation')

        sent_payload = mock_post.call_args[0][2]
        self.assertEqual(sent_payload['type'], 'template')
        self.assertEqual(sent_payload['template']['name'], 'booking_confirmation')
        self.assertEqual(sent_payload['template']['language']['code'], 'en')
        params = [
            p['text'] for p in sent_payload['template']['components'][0]['parameters']
        ]
        self.assertEqual(
            params,
            ['Asha Menon', 'Pandit Ravi', '04 Dec 2026', '10:00 AM', booking.booking_reference],
        )

    @patch('api.whatsapp_service._post_json')
    def test_confirmation_skips_non_confirmed_and_missing_contact_phone(self, mock_post):
        from .whatsapp_service import send_booking_confirmation_whatsapp

        pending = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec4,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='pending',
            contact_phone='+919495818427',
        )
        no_phone = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec5,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone=None,
        )

        r1 = send_booking_confirmation_whatsapp(pending)
        r2 = send_booking_confirmation_whatsapp(no_phone)

        self.assertTrue(r1['skipped'])
        self.assertEqual(r1['reason'], 'not_confirmed')
        self.assertTrue(r2['skipped'])
        self.assertEqual(r2['reason'], 'missing_contact_phone')
        mock_post.assert_not_called()

    @patch('api.whatsapp_service._post_json')
    def test_verify_payment_triggers_whatsapp_and_stays_non_blocking_on_failure(self, mock_post):
        mock_post.side_effect = TimeoutError('Meta timeout')

        booking = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec4,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='pending',
            contact_phone='+919495818427',
        )

        razorpay_secret = 'test_rzp_secret'
        order_id = 'order_WaTest1'
        payment_id = 'pay_WaTest1'
        signature = hmac.new(
            razorpay_secret.encode('utf-8'),
            f'{order_id}|{payment_id}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

        self.client.force_authenticate(user=self.customer)
        with patch('api.views.config', return_value=razorpay_secret), \
             self.assertLogs('api.whatsapp_service', level='ERROR'):
            verify_res = self.client.post(
                f'/api/bookings/{booking.id}/verify-payment/',
                {
                    'razorpay_order_id': order_id,
                    'razorpay_payment_id': payment_id,
                    'razorpay_signature': signature,
                },
                format='json',
            )
        self.client.force_authenticate(user=None)

        # Payment verification must still succeed even if WhatsApp API times out
        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)
        self.assertEqual(verify_res.data['status'], 'confirmed')
        self.assertEqual(mock_post.call_count, 1)

    @override_settings(
        WHATSAPP_REMINDER_TEMPLATE='booking_reminder',
        WHATSAPP_TEMPLATE_LANG='en',
    )
    @patch('api.whatsapp_service._post_json')
    def test_day_before_reminders_filters_by_timeslot_date_and_status_and_avoids_duplicates(self, mock_post):
        import json
        from django.core.management import call_command
        from io import StringIO
        from .whatsapp_service import send_day_before_reminders

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.remind001'}]}),
        )

        # Eligible: confirmed booking on Dec 4 with contact_phone
        eligible = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec4,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919495818427',
        )

        # Ineligible: cancelled, pending, payment_failed on Dec 4
        for idx, st in enumerate(('cancelled', 'pending', 'payment_failed')):
            slot = TimeSlot.objects.create(
                astrologer=self.astrologer,
                date=date(2026, 12, 4),
                time=time(11 + idx, 0, 0),
                period='morning' if idx == 0 else 'afternoon',
            )
            Booking.objects.create(
                user=self.customer,
                astrologer=self.astrologer,
                language=self.language,
                topic=self.topic,
                time_slot=slot,
                consultation_type='book_call',
                duration_minutes=30,
                amount=Decimal('500.00'),
                status=st,
                contact_phone='+919495818427',
            )

        # Ineligible: confirmed on Dec 4 but missing contact_phone (must NOT use user.phone)
        no_phone_slot = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 4),
            time=time(16, 0, 0),
            period='afternoon',
        )
        Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=no_phone_slot,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='',
        )

        # Ineligible: confirmed on a different consultation date (Dec 5)
        Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec5,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919495818427',
        )

        # Dry run must not send anything
        dry_summary = send_day_before_reminders(target_date=date(2026, 12, 4), dry_run=True)
        self.assertEqual(dry_summary['total_eligible'], 2)  # 2 confirmed on Dec 4 (1 with phone, 1 without)
        self.assertEqual(dry_summary['sent'], 0)
        self.assertEqual(dry_summary['skipped'], 1)
        mock_post.assert_not_called()

        # Real run via management command
        out = StringIO()
        call_command('send_booking_reminders', '--date', '2026-12-04', stdout=out)
        self.assertIn('sent=1', out.getvalue())
        self.assertIn('skipped=1', out.getvalue())
        self.assertEqual(mock_post.call_count, 1)

        sent_payload = mock_post.call_args[0][2]
        self.assertEqual(sent_payload['to'], '919495818427')
        self.assertEqual(sent_payload['type'], 'template')
        self.assertEqual(sent_payload['template']['name'], 'booking_reminder')
        params = [p['text'] for p in sent_payload['template']['components'][0]['parameters']]
        self.assertEqual(
            params,
            ['Asha Menon', 'Pandit Ravi', '04 Dec 2026', '10:00 AM', eligible.booking_reference],
        )

        # Second run for same date must skip already-sent reminder
        second_summary = send_day_before_reminders(target_date=date(2026, 12, 4))
        self.assertEqual(second_summary['sent'], 0)
        self.assertEqual(second_summary['skipped'], 2)
        self.assertEqual(mock_post.call_count, 1)

    @patch('api.whatsapp_service._post_json')
    def test_admin_confirmation_and_reminder_endpoints(self, mock_post):
        import json

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.adminapi001'}]}),
        )

        booking = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_dec4,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919495818427',
        )

        confirm_url = f'/api/internal/whatsapp/send-booking-confirmation/{booking.id}/'
        remind_url = '/api/internal/whatsapp/send-reminders/'

        # Non-admin rejected
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(self.client.post(confirm_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(remind_url).status_code, status.HTTP_403_FORBIDDEN)
        mock_post.assert_not_called()

        # Admin triggers booking confirmation
        self.client.force_authenticate(user=self.admin_user)
        c_res = self.client.post(confirm_url)
        self.assertEqual(c_res.status_code, status.HTTP_200_OK)
        self.assertTrue(c_res.json()['success'])
        self.assertEqual(c_res.json()['message_id'], 'wamid.adminapi001')

        # Admin triggers day-before reminders for Dec 4
        r_res = self.client.post(remind_url, {'date': '2026-12-04'}, format='json')
        self.assertEqual(r_res.status_code, status.HTTP_200_OK)
        self.assertEqual(r_res.json()['sent'], 1)
        self.assertEqual(r_res.json()['consultation_date'], '2026-12-04')

        # Invalid date -> 400
        bad_date_res = self.client.post(remind_url, {'date': '04-12-2026'}, format='json')
        self.assertEqual(bad_date_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Unknown booking UUID -> 404
        not_found_res = self.client.post(
            f'/api/internal/whatsapp/send-booking-confirmation/{uuid.uuid4()}/'
        )
        self.assertEqual(not_found_res.status_code, status.HTTP_404_NOT_FOUND)


@override_settings(
    WHATSAPP_ACCESS_TOKEN=TEST_WHATSAPP_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID=TEST_WHATSAPP_PHONE_ID,
    WHATSAPP_BUSINESS_ACCOUNT_ID=TEST_WHATSAPP_WABA_ID,
    WHATSAPP_API_VERSION=TEST_WHATSAPP_API_VERSION,
    WHATSAPP_CONFIRMATION_TEMPLATE='booking_confirmation',
    WHATSAPP_REMINDER_TEMPLATE='booking_reminder',
    WHATSAPP_TEMPLATE_LANG='en',
)
class BookingWithoutPaymentFlagTests(APITestCase):
    def setUp(self):
        self.customer = CustomUser.objects.create_user(
            email='nopay-customer@example.com',
            first_name='Meera',
            last_name='Nair',
            phone='+911111111333',
            password='StrongPassword123!',
        )
        self.language = Language.objects.create(name='English', code='en')
        self.topic = ConsultationTopic.objects.create(
            name='Marriage',
            description='Marriage guidance',
        )
        self.astrologer = Astrologer.objects.create(
            name='Acharya Dev',
            bio='Vedic astrologer',
            experience_years=15,
            consultation_types='book_call',
            price_per_minute=Decimal('30.00'),
        )
        self.astrologer.languages.add(self.language)
        self.slot_one = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 10),
            time=time(10, 30, 0),
            period='morning',
            is_booked=False,
        )
        self.slot_two = TimeSlot.objects.create(
            astrologer=self.astrologer,
            date=date(2026, 12, 11),
            time=time(11, 30, 0),
            period='morning',
            is_booked=False,
        )

    @override_settings(BOOKING_WITHOUT_PAYMENT=True)
    @patch('api.whatsapp_service._post_json')
    def test_booking_without_payment_creates_pending_booking_notifies_and_appears_in_admin_api(self, mock_post):
        import json
        from .models import BookingHistory

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.unpaid001'}]}),
        )

        # Existing paid booking must remain completely unchanged
        existing_paid = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=self.slot_two,
            consultation_type='book_call',
            duration_minutes=30,
            amount=Decimal('500.00'),
            status='confirmed',
            payment_id='pay_ExistingPaid123',
            contact_phone='+919495818427',
        )

        # Config endpoint exposes temporary flag safely (read-only)
        cfg_res = self.client.get('/api/booking-config/')
        self.assertEqual(cfg_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cfg_res.json(), {'booking_without_payment': True})
        self.assertEqual(
            self.client.post('/api/booking-config/', {}, format='json').status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        # Create booking without payment and without Razorpay credentials
        create_res = self.client.post(
            '/api/bookings/',
            {
                'user': self.customer.id,
                'astrologer': self.astrologer.id,
                'language': self.language.id,
                'topic': self.topic.id,
                'time_slot': self.slot_one.id,
                'consultation_type': 'book_call',
                'duration_minutes': 30,
                'amount': '300.00',
                'contact_phone': '+919495818427',
                'notes': 'Test without payment',
            },
            format='json',
        )

        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_id = create_res.data['id']
        created_ref = create_res.data['booking_reference']
        self.assertTrue(created_id)
        self.assertTrue(created_ref.startswith('BK'))
        self.assertEqual(create_res.data['status'], 'pending')

        booking = Booking.objects.get(id=created_id)
        # Never marked paid; no fake Razorpay payment ID or payment timestamp
        self.assertEqual(booking.status, 'pending')
        self.assertIsNone(booking.payment_id)
        self.assertIsNone(booking.payment_completed_at)
        self.assertEqual(booking.contact_phone, '+919495818427')

        # Unpaid plain-text WhatsApp notice sent (does NOT use paid confirmation template)
        self.assertEqual(mock_post.call_count, 1)
        sent_payload = mock_post.call_args[0][2]
        self.assertEqual(sent_payload['type'], 'text')
        self.assertEqual(sent_payload['to'], '919495818427')
        self.assertIn('Payment Pending', sent_payload['text']['body'])
        self.assertIn('No payment collected', sent_payload['text']['body'])
        self.assertIn(created_ref, sent_payload['text']['body'])
        self.assertTrue(
            BookingHistory.objects.filter(booking=booking, status='wa_created_unpaid').exists()
        )
        self.assertFalse(
            BookingHistory.objects.filter(booking=booking, status='wa_confirmed').exists()
        )

        # Admin panel booking list API immediately shows the new unpaid booking at top
        list_res = self.client.get('/api/bookings/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        returned_ids = [item['id'] for item in list_res.json()['results']]
        self.assertIn(str(booking.id), returned_ids)
        self.assertEqual(list_res.json()['results'][0]['id'], str(booking.id))
        self.assertEqual(list_res.json()['results'][0]['status'], 'pending')
        self.assertIsNone(list_res.json()['results'][0]['payment_id'])
        self.assertEqual(list_res.json()['results'][0]['contact_phone'], '+919495818427')

        # Existing paid booking remains completely untouched
        existing_paid.refresh_from_db()
        self.assertEqual(existing_paid.status, 'confirmed')
        self.assertEqual(existing_paid.payment_id, 'pay_ExistingPaid123')

    @override_settings(BOOKING_WITHOUT_PAYMENT=True)
    @patch('api.whatsapp_service._post_json')
    def test_booking_without_payment_missing_contact_phone_and_video_call_flow(self, mock_post):
        # Speak-now unpaid booking without contact_phone must still create & allow call init
        create_res = self.client.post(
            '/api/bookings/',
            {
                'user': self.customer.id,
                'astrologer': self.astrologer.id,
                'language': self.language.id,
                'topic': self.topic.id,
                'time_slot': None,
                'consultation_type': 'speak_now',
                'duration_minutes': 20,
                'amount': '200.00',
                'notes': 'Instant call test',
            },
            format='json',
        )

        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get(id=create_res.data['id'])
        self.assertEqual(booking.status, 'pending')
        self.assertIsNone(booking.payment_id)
        # Never substitutes CustomUser.phone when contact_phone is missing
        mock_post.assert_not_called()

        # Booking detail API returns pending unpaid status cleanly, and call time validation allows it
        from .views import validate_booking_time
        self.assertIsNone(validate_booking_time(booking))
        detail_res = self.client.get(f'/api/bookings/{booking.id}/')
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.json()['status'], 'pending')
        self.assertIsNone(detail_res.json()['payment_id'])
        self.assertIsNone(detail_res.json()['contact_phone'])

    @override_settings(BOOKING_WITHOUT_PAYMENT=False)
    @patch('api.whatsapp_service._post_json')
    def test_flag_disabled_restores_original_razorpay_flow_without_unpaid_notice(self, mock_post):
        import json
        from .models import BookingHistory

        mock_post.return_value = (
            200,
            json.dumps({'messages': [{'id': 'wamid.paidconfirm001'}]}),
        )

        cfg_res = self.client.get('/api/booking-config/')
        self.assertEqual(cfg_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cfg_res.json(), {'booking_without_payment': False})

        # Creating a pending booking when flag=False must NOT send unpaid WhatsApp notice
        create_res = self.client.post(
            '/api/bookings/',
            {
                'user': self.customer.id,
                'astrologer': self.astrologer.id,
                'language': self.language.id,
                'topic': self.topic.id,
                'time_slot': self.slot_one.id,
                'consultation_type': 'book_call',
                'duration_minutes': 30,
                'amount': '300.00',
                'contact_phone': '+919495818427',
                'notes': 'Normal paid booking',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        booking = Booking.objects.get(id=create_res.data['id'])
        self.assertEqual(booking.status, 'pending')
        mock_post.assert_not_called()
        self.assertFalse(
            BookingHistory.objects.filter(booking=booking, status='wa_created_unpaid').exists()
        )

        # Normal Razorpay verification confirms booking and sends approved confirmation template
        razorpay_secret = 'test_normal_rzp_secret'
        order_id = 'order_Normal123'
        payment_id = 'pay_Normal456'
        signature = hmac.new(
            razorpay_secret.encode('utf-8'),
            f'{order_id}|{payment_id}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

        self.client.force_authenticate(user=self.customer)
        with patch('api.views.config', return_value=razorpay_secret):
            verify_res = self.client.post(
                f'/api/bookings/{booking.id}/verify-payment/',
                {
                    'razorpay_order_id': order_id,
                    'razorpay_payment_id': payment_id,
                    'razorpay_signature': signature,
                },
                format='json',
            )
        self.client.force_authenticate(user=None)

        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)
        self.assertEqual(verify_res.data['status'], 'confirmed')
        self.assertEqual(verify_res.data['payment_id'], payment_id)
        self.assertEqual(mock_post.call_count, 1)
        self.assertEqual(mock_post.call_args[0][2]['type'], 'template')
        self.assertTrue(
            BookingHistory.objects.filter(booking=booking, status='wa_confirmed').exists()
        )


def _insert_test_video_call(
    booking,
    astrologer,
    user,
    channel_name,
    agora_token='',
    status_val='initiated',
    created_at_val=None,
):
    from django.db import connection
    from django.utils import timezone as dj_tz
    from .models import VideoCall

    call_id = uuid.uuid4()
    now_dt = created_at_val or dj_tz.now()
    with connection.cursor() as cursor:
        cols = [row[1] for row in cursor.execute('PRAGMA table_info(api_videocall)').fetchall()]
        fields = [
            'id', 'channel_name', 'agora_token', 'status', 'started_at',
            'ended_at', 'duration_seconds', 'created_at', 'astrologer_id',
            'booking_id', 'user_id',
        ]
        values = [
            call_id.hex,
            channel_name,
            agora_token,
            status_val,
            None,
            None,
            0,
            now_dt,
            astrologer.id,
            booking.id.hex if booking else None,
            user.id,
        ]
        if 'updated_at' in cols:
            fields.append('updated_at')
            values.append(now_dt)
        placeholders = ', '.join(['%s'] * len(fields))
        cursor.execute(
            f"INSERT INTO api_videocall ({', '.join(fields)}) VALUES ({placeholders})",
            values,
        )
    return VideoCall.objects.get(id=call_id)


def _make_synthetic_006_token(app_id, channel_name, expire_ts):
    import base64 as _b64
    import struct
    import zlib

    sig = b'x' * 32
    crc_ch = zlib.crc32(channel_name.encode('utf-8')) & 0xFFFFFFFF
    crc_uid = zlib.crc32(b'0') & 0xFFFFFFFF
    msg_buf = struct.pack('<IIHHI', 12345, int(expire_ts) - 86400, 1, 1, int(expire_ts))
    raw = (
        struct.pack('<H', len(sig))
        + sig
        + struct.pack('<II', crc_ch, crc_uid)
        + struct.pack('<H', len(msg_buf))
        + msg_buf
    )
    return f'006{app_id}' + _b64.b64encode(raw).decode('ascii')


class _ProductionMyConsultationsBookingViewSet:
    """Test helper replicating production BookingViewSet.my_consultations verbatim."""


class CallRoomMinimalFixesTests(APITestCase):
    def setUp(self):
        self.customer = CustomUser.objects.create_user(
            email='call-customer@example.com',
            first_name='Kiran',
            last_name='Kumar',
            phone='+919000001111',
            password='CustomerPassword123!',
        )
        self.astrologer_user = CustomUser.objects.create_user(
            email='call-astrologer@example.com',
            first_name='Swami',
            last_name='ji',
            phone='+919000002222',
            password='AstrologerPassword123!',
        )
        self.language = Language.objects.create(name='Hindi', code='hi')
        self.topic = ConsultationTopic.objects.create(name='General', description='General guidance')
        self.astrologer = Astrologer.objects.create(
            user=self.astrologer_user,
            name='Swami Ji',
            bio='Vedic astrologer',
            experience_years=20,
            consultation_types='speak_now',
            price_per_minute=Decimal('25.00'),
        )
        self.astrologer.languages.add(self.language)
        self.booking = Booking.objects.create(
            user=self.customer,
            astrologer=self.astrologer,
            language=self.language,
            topic=self.topic,
            time_slot=None,
            consultation_type='speak_now',
            duration_minutes=20,
            amount=Decimal('500.00'),
            status='confirmed',
            contact_phone='+919495818427',
        )

    # ------------------------------------------------------------------
    # 1. JWT Authentication & Existing SessionAuthentication
    # ------------------------------------------------------------------

    def test_jwt_bearer_and_session_auth_for_my_consultations_and_call_endpoints(self):
        from django.urls import include, path
        from rest_framework.decorators import action
        from rest_framework.response import Response
        from rest_framework.routers import DefaultRouter
        from rest_framework_simplejwt.tokens import RefreshToken
        from .views import BookingViewSet

        class ProdBookingViewSet(BookingViewSet):
            @action(detail=False, methods=['get'])
            def my_consultations(self, request):
                if not request.user or not request.user.is_authenticated:
                    return Response(
                        {'error': 'Authentication required.'},
                        status=status.HTTP_401_UNAUTHORIZED,
                    )
                user = request.user
                try:
                    astro = Astrologer.objects.get(user=user)
                    qs = self.queryset.filter(astrologer=astro)
                except Astrologer.DoesNotExist:
                    qs = self.queryset.filter(user=user)
                return Response(self.get_serializer(qs, many=True).data)

        test_router = DefaultRouter()
        test_router.register(r'bookings', ProdBookingViewSet, basename='prod-bookings')

        class _TestURLConf:
            urlpatterns = [
                path('api/', include(test_router.urls)),
                path('', include('punyam.urls')),
            ]

        customer_token = str(RefreshToken.for_user(self.customer).access_token)
        astro_token = str(RefreshToken.for_user(self.astrologer_user).access_token)

        with override_settings(ROOT_URLCONF=_TestURLConf):
            # Unauthenticated -> 401
            unauth_res = self.client.get('/api/bookings/my_consultations/')
            self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

            # Customer JWT Bearer -> 200 with customer's booking
            cust_res = self.client.get(
                '/api/bookings/my_consultations/',
                HTTP_AUTHORIZATION=f'Bearer {customer_token}',
            )
            self.assertEqual(cust_res.status_code, status.HTTP_200_OK)
            self.assertEqual([b['id'] for b in cust_res.json()], [str(self.booking.id)])

            # Astrologer JWT Bearer -> 200 with astrologer's assigned booking
            astro_res = self.client.get(
                '/api/bookings/my_consultations/',
                HTTP_AUTHORIZATION=f'Bearer {astro_token}',
            )
            self.assertEqual(astro_res.status_code, status.HTTP_200_OK)
            self.assertEqual([b['id'] for b in astro_res.json()], [str(self.booking.id)])

            # Existing SessionAuthentication continues working
            self.client.force_login(self.customer)
            sess_res = self.client.get('/api/bookings/my_consultations/')
            self.assertEqual(sess_res.status_code, status.HTTP_200_OK)
            self.assertEqual([b['id'] for b in sess_res.json()], [str(self.booking.id)])
            self.client.logout()

        # Real existing endpoints using request.user / IsAuthenticated also accept JWT & Session
        summary_jwt = self.client.get(
            f'/api/bookings/{self.booking.id}/summary/',
            HTTP_AUTHORIZATION=f'Bearer {customer_token}',
        )
        self.assertEqual(summary_jwt.status_code, status.HTTP_200_OK)
        self.assertEqual(summary_jwt.json()['booking_reference'], self.booking.booking_reference)

        vc = _insert_test_video_call(
            self.booking,
            self.astrologer,
            self.customer,
            f'call_{self.booking.id}',
            agora_token='valid_token_xyz',
        )
        upd_jwt = self.client.post(
            f'/api/video/update-status/{vc.id}/',
            {'status': 'connected'},
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {customer_token}',
        )
        self.assertEqual(upd_jwt.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_jwt.json()['status'], 'connected')

        self.client.force_login(self.customer)
        summary_sess = self.client.get(f'/api/bookings/{self.booking.id}/summary/')
        self.assertEqual(summary_sess.status_code, status.HTTP_200_OK)
        self.client.logout()

    # ------------------------------------------------------------------
    # 2. CORS Preflight Tests (punyam.store & www.punyam.store)
    # ------------------------------------------------------------------

    def test_cors_preflight_allows_punyam_store_domains_without_wildcard(self):
        for allowed_origin in ('https://punyam.store', 'https://www.punyam.store'):
            res = self.client.options(
                '/api/video/session/',
                HTTP_ORIGIN=allowed_origin,
                HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
                HTTP_ACCESS_CONTROL_REQUEST_HEADERS='authorization,content-type',
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertEqual(res.headers.get('Access-Control-Allow-Origin'), allowed_origin)
            self.assertNotEqual(res.headers.get('Access-Control-Allow-Origin'), '*')

        # Unauthorized origin must NOT be allowed
        blocked_res = self.client.options(
            '/api/video/session/',
            HTTP_ORIGIN='https://untrusted-domain.example',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )
        self.assertIsNone(blocked_res.headers.get('Access-Control-Allow-Origin'))

    # ------------------------------------------------------------------
    # 3. Agora Token Handling in Session & Join Endpoints
    # ------------------------------------------------------------------

    @patch('api.views._get_rtc_token_builder')
    def test_session_retrieval_with_valid_stored_agora_token_keeps_token(self, mock_get_builder):
        import time as _time
        from .views import _AGORA_APP_ID

        channel = f'call_{self.booking.id}'
        valid_token = _make_synthetic_006_token(
            _AGORA_APP_ID,
            channel,
            int(_time.time()) + 36000,
        )
        vc = _insert_test_video_call(
            self.booking,
            self.astrologer,
            self.customer,
            channel,
            agora_token=valid_token,
        )

        res = self.client.get(f'/api/video/session/?booking_id={self.booking.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()['id'], str(vc.id))
        self.assertEqual(res.json()['agora_token'], valid_token)
        self.assertEqual(res.json()['channel_name'], channel)
        mock_get_builder.assert_not_called()

    @patch('api.views._get_rtc_token_builder')
    def test_session_retrieval_with_empty_token_regenerates_and_saves(self, mock_get_builder):
        import time as _time
        from unittest.mock import MagicMock
        from .views import _AGORA_APP_ID

        channel = f'call_{self.booking.id}'
        regenerated_token = _make_synthetic_006_token(
            _AGORA_APP_ID,
            channel,
            int(_time.time()) + 86400,
        )
        builder_mock = MagicMock()
        builder_mock.buildTokenWithUid.return_value = regenerated_token
        mock_get_builder.return_value = builder_mock

        vc = _insert_test_video_call(
            self.booking,
            self.astrologer,
            self.customer,
            channel,
            agora_token='',
        )

        res = self.client.get(f'/api/video/session/?booking_id={self.booking.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()['agora_token'], regenerated_token)
        self.assertTrue(res.json()['agora_token'])

        # Verify builder was called with matching App ID and channel_name
        builder_mock.buildTokenWithUid.assert_called_once()
        args = builder_mock.buildTokenWithUid.call_args[0]
        self.assertEqual(args[0], _AGORA_APP_ID)
        self.assertEqual(args[2], channel)
        self.assertEqual(args[3], 0)
        self.assertEqual(args[4], 1)

        vc.refresh_from_db()
        self.assertEqual(vc.agora_token, regenerated_token)

    @patch('api.views._get_rtc_token_builder')
    def test_session_retrieval_with_expired_token_regenerates_and_saves(self, mock_get_builder):
        import time as _time
        from unittest.mock import MagicMock
        from .views import _AGORA_APP_ID

        channel = f'call_{self.booking.id}'
        expired_token = _make_synthetic_006_token(
            _AGORA_APP_ID,
            channel,
            int(_time.time()) - 600,  # Expired 10 minutes ago
        )
        fresh_token = _make_synthetic_006_token(
            _AGORA_APP_ID,
            channel,
            int(_time.time()) + 86400,
        )
        builder_mock = MagicMock()
        builder_mock.buildTokenWithUid.return_value = fresh_token
        mock_get_builder.return_value = builder_mock

        vc = _insert_test_video_call(
            self.booking,
            self.astrologer,
            self.customer,
            channel,
            agora_token=expired_token,
        )

        res = self.client.get(f'/api/video/session/?booking_id={self.booking.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()['agora_token'], fresh_token)
        vc.refresh_from_db()
        self.assertEqual(vc.agora_token, fresh_token)

    @patch('api.views._get_rtc_token_builder')
    def test_join_endpoint_regenerates_empty_token_and_transitions_to_ringing(self, mock_get_builder):
        import time as _time
        from unittest.mock import MagicMock
        from .views import _AGORA_APP_ID

        channel = f'call_{self.booking.id}'
        fresh_token = _make_synthetic_006_token(
            _AGORA_APP_ID,
            channel,
            int(_time.time()) + 86400,
        )
        builder_mock = MagicMock()
        builder_mock.buildTokenWithUid.return_value = fresh_token
        mock_get_builder.return_value = builder_mock

        vc = _insert_test_video_call(
            self.booking,
            self.astrologer,
            self.customer,
            channel,
            agora_token='',
            status_val='initiated',
        )

        res = self.client.get(f'/api/video/join/{vc.id}/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()['agora_token'], fresh_token)
        self.assertEqual(res.json()['status'], 'ringing')

        vc.refresh_from_db()
        self.assertEqual(vc.agora_token, fresh_token)
        self.assertEqual(vc.status, 'ringing')

    @patch('api.views._get_rtc_token_builder')
    def test_token_generation_failure_returns_500_without_saving_or_exposing_secrets(self, mock_get_builder):
        from .views import _AGORA_APP_CERTIFICATE, _AGORA_APP_ID

        mock_get_builder.side_effect = RuntimeError(
            f'Builder error {_AGORA_APP_CERTIFICATE} {_AGORA_APP_ID}'
        )

        channel = f'call_{self.booking.id}'
        vc = _insert_test_video_call(
            self.booking,
            self.astrologer,
            self.customer,
            channel,
            agora_token='',
            status_val='initiated',
        )

        with self.assertLogs('api.views', level='ERROR') as cm_sess:
            sess_res = self.client.get(f'/api/video/session/?booking_id={self.booking.id}')
        self.assertEqual(sess_res.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn('error', sess_res.json())
        self.assertNotIn(_AGORA_APP_CERTIFICATE, sess_res.content.decode('utf-8'))
        self.assertNotIn(_AGORA_APP_ID, sess_res.content.decode('utf-8'))
        self.assertNotIn(_AGORA_APP_CERTIFICATE, '\n'.join(cm_sess.output))
        self.assertNotIn(_AGORA_APP_ID, '\n'.join(cm_sess.output))

        with self.assertLogs('api.views', level='ERROR') as cm_join:
            join_res = self.client.get(f'/api/video/join/{vc.id}/')
        self.assertEqual(join_res.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn('error', join_res.json())
        self.assertNotIn(_AGORA_APP_CERTIFICATE, join_res.content.decode('utf-8'))
        self.assertNotIn(_AGORA_APP_CERTIFICATE, '\n'.join(cm_join.output))

        # Verify neither empty token overwrite nor premature ringing transition occurred
        vc.refresh_from_db()
        self.assertEqual(vc.agora_token, '')
        self.assertEqual(vc.status, 'initiated')


class AstrologerAdminCrudAndWebsiteTests(APITestCase):
    def setUp(self):
        self.lang_ml = Language.objects.create(name='Malayalam', code='ml')
        self.lang_en = Language.objects.create(name='English', code='en')

    def test_create_edit_toggle_and_filter_astrologer_with_both_and_languages(self):
        # 1. Admin creates astrologer with consultation_types='both', blank bio, spaced phone, and languages
        create_res = self.client.post(
            '/api/astrologers/',
            {
                'name': 'Pandit Madhavan Nair',
                'bio': '',
                'experience_years': 12,
                'price_per_minute': 25.0,
                'consultation_types': 'both',
                'email': 'madhavan@example.com',
                'phone': '+91 98765 43210',
                'language_ids': [self.lang_ml.id, self.lang_en.id],
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED, create_res.content)
        astro_id = create_res.json()['id']
        self.assertEqual(create_res.json()['consultation_types'], 'both')
        self.assertEqual(
            {l['id'] for l in create_res.json()['languages']},
            {self.lang_ml.id, self.lang_en.id},
        )
        self.assertEqual(create_res.json()['user_details']['email'], 'madhavan@example.com')
        self.assertEqual(create_res.json()['user_details']['phone'], '+919876543210')

        # 2. Appears in website list and matches both speak_now and book_call + language filters
        list_res = self.client.get('/api/astrologers/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertIn(astro_id, [a['id'] for a in list_res.json()['results']])

        for ctype in ('speak_now', 'book_call'):
            f_res = self.client.get(f'/api/astrologers/?consultation_type={ctype}&language=ml&is_available=true')
            self.assertEqual(f_res.status_code, status.HTTP_200_OK)
            self.assertIn(astro_id, [a['id'] for a in f_res.json()['results']])

        # 3. Adding another astrologer even with an already-used email or phone still saves cleanly (201)
        dup_email_res = self.client.post(
            '/api/astrologers/',
            {
                'name': 'Another Astro',
                'bio': 'Test',
                'experience_years': 5,
                'price_per_minute': 15.0,
                'consultation_types': 'speak_now',
                'email': 'madhavan@example.com',
                'phone': '+919876543210',
            },
            format='json',
        )
        self.assertEqual(dup_email_res.status_code, status.HTTP_201_CREATED)

        # 4. Edit astrologer via PUT (updating bio, languages, price, and keeping same email/phone)
        edit_res = self.client.put(
            f'/api/astrologers/{astro_id}/',
            {
                'name': 'Pandit Madhavan',
                'bio': 'Senior Vedic Astrologer',
                'experience_years': 15,
                'price_per_minute': 30.0,
                'consultation_types': 'book_call',
                'email': 'madhavan@example.com',
                'phone': '+919876543210',
                'language_ids': [self.lang_ml.id],
            },
            format='json',
        )
        self.assertEqual(edit_res.status_code, status.HTTP_200_OK, edit_res.content)
        self.assertEqual(edit_res.json()['bio'], 'Senior Vedic Astrologer')
        self.assertEqual([l['id'] for l in edit_res.json()['languages']], [self.lang_ml.id])

        # 5. Availability toggle via PATCH
        patch_res = self.client.patch(
            f'/api/astrologers/{astro_id}/',
            {'is_available': False},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertFalse(patch_res.json()['is_available'])

        # 6. Deleting astrologer leaves CustomUser; re-adding with same email reuses CustomUser cleanly
        del_res = self.client.delete(f'/api/astrologers/{astro_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

        readd_res = self.client.post(
            '/api/astrologers/',
            {
                'name': 'Pandit Madhavan Rejoined',
                'bio': 'Back online',
                'experience_years': 15,
                'price_per_minute': 30.0,
                'consultation_types': 'both',
                'email': 'madhavan@example.com',
                'phone': '+919876543210',
                'language_ids': [self.lang_ml.id],
            },
            format='json',
        )
        self.assertEqual(readd_res.status_code, status.HTTP_201_CREATED, readd_res.content)

    def test_language_create_auto_code_edit_and_protected_delete(self):
        # Create language without explicit code -> auto-generates unique code
        create_res = self.client.post(
            '/api/languages/',
            {'name': 'Kannada', 'code': ''},
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED, create_res.content)
        lang_id = create_res.json()['id']
        self.assertEqual(create_res.json()['name'], 'Kannada')
        self.assertTrue(create_res.json()['code'])

        # Case-insensitive re-add saves cleanly without duplicate row or error
        dup_res = self.client.post(
            '/api/languages/',
            {'name': 'kannada'},
            format='json',
        )
        self.assertEqual(dup_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(dup_res.json()['id'], lang_id)

        # Edit language name & code via PUT
        edit_res = self.client.put(
            f'/api/languages/{lang_id}/',
            {'name': 'Kannada (KN)', 'code': 'kn'},
            format='json',
        )
        self.assertEqual(edit_res.status_code, status.HTTP_200_OK, edit_res.content)
        self.assertEqual(edit_res.json()['name'], 'Kannada (KN)')
        self.assertEqual(edit_res.json()['code'], 'kn')

        # Delete unused language succeeds (204)
        del_res = self.client.delete(f'/api/languages/{lang_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_add_astrologer_and_language_succeed_even_with_expired_bearer_token_or_no_email(self):
        from django.test import Client as RawDjangoClient

        expired_headers = {'HTTP_AUTHORIZATION': 'Bearer expired.invalid.jwt'}

        # 1. Add language with expired Bearer token + CSRF-enforced client
        csrf_client = RawDjangoClient(enforce_csrf_checks=True)
        lang_res = csrf_client.post(
            '/api/languages/',
            data='{"name": "Tamil", "code": ""}',
            content_type='application/json',
            **expired_headers,
        )
        self.assertEqual(lang_res.status_code, status.HTTP_201_CREATED, lang_res.content)
        tamil_id = lang_res.json()['id']

        # 2. Add astrologer without email/phone AND with expired Bearer token + CSRF-enforced client
        astro_no_user_res = csrf_client.post(
            '/api/astrologers/',
            data=f'{{"name": "Swami Krishnan", "bio": "", "experience_years": 8, "price_per_minute": 20, "consultation_types": "both", "email": "", "phone": "", "language_ids": [{tamil_id}]}}',
            content_type='application/json',
            **expired_headers,
        )
        self.assertEqual(astro_no_user_res.status_code, status.HTTP_201_CREATED, astro_no_user_res.content)
        self.assertEqual(astro_no_user_res.json()['languages'][0]['name'], 'Tamil')

    def test_admin_added_time_slots_appear_on_website_endpoints(self):
        from datetime import timedelta
        from django.utils import timezone

        astro = Astrologer.objects.create(
            name='Acharya Test',
            bio='Vedic Astrologer',
            experience_years=10,
            consultation_types='both',
            price_per_minute=Decimal('25.00'),
        )
        astro.languages.add(self.lang_ml)

        # Create 25 historical slots (older than global PAGE_SIZE=10)
        for idx in range(25):
            TimeSlot.objects.create(
                astrologer=astro,
                date=date(2025, 9, 1) + timedelta(days=idx // 5),
                time=time(9 + (idx % 5), 0, 0),
                period='morning',
                is_booked=False,
            )

        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)

        # Admin adds multiple slots on today & tomorrow (including auto-period)
        s1 = self.client.post(
            '/api/time-slots/',
            {'astrologer': astro.id, 'date': str(today), 'time': '10:30'},
            format='json',
        )
        s2 = self.client.post(
            '/api/time-slots/',
            {'astrologer': astro.id, 'date': str(today), 'time': '15:00'},
            format='json',
        )
        s3 = self.client.post(
            '/api/time-slots/',
            {'astrologer': astro.id, 'date': str(tomorrow), 'time': '18:30'},
            format='json',
        )
        self.assertEqual(s1.status_code, status.HTTP_201_CREATED, s1.content)
        self.assertEqual(s2.status_code, status.HTTP_201_CREATED, s2.content)
        self.assertEqual(s3.status_code, status.HTTP_201_CREATED, s3.content)
        self.assertEqual(s1.json()['period'], 'morning')
        self.assertEqual(s2.json()['period'], 'afternoon')
        self.assertEqual(s3.json()['period'], 'evening')

        # 1. GET /api/time-slots/?astrologer=<id>&is_booked=false returns upcoming slots FIRST on page 1
        list_res = self.client.get(f'/api/time-slots/?astrologer={astro.id}&is_booked=false')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        results = list_res.json()['results']
        self.assertGreaterEqual(len(results), 28)
        self.assertEqual(
            [r['id'] for r in results[:3]],
            [s1.json()['id'], s2.json()['id'], s3.json()['id']],
        )

        # 2. GET /api/time-slots/available_dates/ deduplicates dates properly (no duplicate Today)
        dates_res = self.client.get(f'/api/time-slots/available_dates/?astrologer={astro.id}')
        self.assertEqual(dates_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            dates_res.json(),
            [
                {'value': str(today), 'label': 'Today'},
                {'value': str(tomorrow), 'label': 'Tomorrow'},
            ],
        )

        # 3. GET /api/time-slots/available_slots/ returns unbooked slots for date
        slots_res = self.client.get(
            f'/api/time-slots/available_slots/?astrologer={astro.id}&date={today}'
        )
        self.assertEqual(slots_res.status_code, status.HTTP_200_OK)
        self.assertEqual([x['id'] for x in slots_res.json()], [s1.json()['id'], s2.json()['id']])


class RazorpayIntegrationTests(APITestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            email='rzpcustomer@example.com',
            first_name='Rzp',
            last_name='Customer',
            phone='+919888877777',
            password='StrongPassword123!',
        )
        self.lang = Language.objects.create(name='Malayalam', code='ml')
        self.topic = ConsultationTopic.objects.create(name='Career', description='Career')
        self.astro = Astrologer.objects.create(
            name='Pandit Razorpay',
            bio='Vedic',
            experience_years=10,
            consultation_types='both',
            price_per_minute=Decimal('25.00'),
        )
        self.slot = TimeSlot.objects.create(
            astrologer=self.astro,
            date=date(2026, 12, 10),
            time=time(10, 0, 0),
            period='morning',
            is_booked=False,
        )
        self.booking = Booking.objects.create(
            user=self.user,
            astrologer=self.astro,
            language=self.lang,
            topic=self.topic,
            time_slot=self.slot,
            consultation_type='book_call',
            duration_minutes=20,
            amount=Decimal('500.00'),
            status='pending',
        )

    @patch('api.views._post_razorpay_order_request')
    @patch('api.views.config')
    def test_create_razorpay_order_and_webhook_confirmation(self, mock_cfg, mock_order_post):
        import json

        test_key_id = 'rzp_test_Key123'
        test_key_secret = 'test_Secret456'
        test_wh_secret = 'whsec_TestWebhook789'

        def cfg_side_effect(key, default='', **kwargs):
            mapping = {
                'RAZORPAY_KEY_ID': test_key_id,
                'RAZORPAY_KEY_SECRET': test_key_secret,
                'RAZORPAY_WEBHOOK_SECRET': test_wh_secret,
            }
            return mapping.get(key, default)

        mock_cfg.side_effect = cfg_side_effect
        mock_order_post.return_value = (
            200,
            json.dumps({'id': 'order_RzpLive999', 'amount': 50000, 'currency': 'INR'}),
        )

        # 1. Create Razorpay order
        order_res = self.client.post(
            f'/api/bookings/{self.booking.id}/create-order/',
            {},
            format='json',
        )
        self.assertEqual(order_res.status_code, status.HTTP_201_CREATED, order_res.content)
        self.assertEqual(order_res.json()['order_id'], 'order_RzpLive999')
        self.assertEqual(order_res.json()['amount'], 50000)
        self.assertEqual(order_res.json()['key_id'], test_key_id)

        self.booking.refresh_from_db()
        self.assertEqual(self.booking.payment_id, 'order_RzpLive999')
        self.assertEqual(self.booking.status, 'pending')

        # 2. Invalid webhook signature is rejected
        webhook_payload = json.dumps({
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_Captured123',
                        'order_id': 'order_RzpLive999',
                        'notes': {'booking_id': str(self.booking.id)},
                    }
                }
            },
        }).encode('utf-8')

        bad_wh = self.client.post(
            '/api/razorpay/webhook/',
            data=webhook_payload,
            content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE='invalid_sig',
        )
        self.assertEqual(bad_wh.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Valid webhook signature confirms booking and marks time slot booked
        valid_sig = hmac.new(
            test_wh_secret.encode('utf-8'),
            webhook_payload,
            hashlib.sha256,
        ).hexdigest()

        good_wh = self.client.post(
            '/api/razorpay/webhook/',
            data=webhook_payload,
            content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE=valid_sig,
        )
        self.assertEqual(good_wh.status_code, status.HTTP_200_OK)

        self.booking.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(self.booking.status, 'confirmed')
        self.assertEqual(self.booking.payment_id, 'pay_Captured123')
        self.assertTrue(self.slot.is_booked)

    @patch('api.views.config')
    def test_verify_payment_sends_confirmation_email_immediately_and_idempotently(self, mock_cfg):
        from django.core import mail

        test_key_secret = 'test_EmailRzpSecret'
        test_wh_secret = 'whsec_EmailWebhookSecret'
        mock_cfg.side_effect = lambda key, default='', **kw: {
            'RAZORPAY_KEY_SECRET': test_key_secret,
            'RAZORPAY_WEBHOOK_SECRET': test_wh_secret,
        }.get(key, default)

        order_id = 'order_Email123'
        payment_id = 'pay_Email456'
        sig = hmac.new(
            test_key_secret.encode('utf-8'),
            f'{order_id}|{payment_id}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

        mail.outbox.clear()
        self.client.force_authenticate(user=self.user)
        res = self.client.post(
            f'/api/bookings/{self.booking.id}/verify-payment/',
            {
                'razorpay_order_id': order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': sig,
            },
            format='json',
        )
        self.client.force_authenticate(user=None)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        sent_msg = mail.outbox[0]
        self.assertEqual(sent_msg.to, ['rzpcustomer@example.com'])
        self.assertIn(self.booking.booking_reference, sent_msg.subject)
        self.assertIn('Pandit Razorpay', sent_msg.body)
        self.assertIn(payment_id, sent_msg.body)
        self.assertEqual(len(sent_msg.alternatives), 1)

        # Calling verify-payment a second time does not send duplicate email
        self.client.force_authenticate(user=self.user)
        res2 = self.client.post(
            f'/api/bookings/{self.booking.id}/verify-payment/',
            {
                'razorpay_order_id': order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': sig,
            },
            format='json',
        )
        self.client.force_authenticate(user=None)
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)


class CallLifecycleAndSlotLockTests(APITestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone

        self.user_a = CustomUser.objects.create_user(
            email='usera@example.com',
            first_name='Arun',
            last_name='K',
            phone='+919811112222',
            password='StrongPassword123!',
        )
        self.user_b = CustomUser.objects.create_user(
            email='userb@example.com',
            first_name='Binu',
            last_name='M',
            phone='+919833334444',
            password='StrongPassword123!',
        )
        self.lang = Language.objects.create(name='Malayalam', code='ml')
        self.topic = ConsultationTopic.objects.create(name='Career', description='Career')
        self.astro = Astrologer.objects.create(
            name='Pandit Narayanan',
            bio='Vedic Astrologer',
            experience_years=15,
            consultation_types='both',
            price_per_minute=Decimal('25.00'),
        )
        self.astro.languages.add(self.lang)
        self.tomorrow = timezone.localdate() + timedelta(days=1)
        self.slot = TimeSlot.objects.create(
            astrologer=self.astro,
            date=self.tomorrow,
            time=time(11, 0, 0),
            period='morning',
            is_booked=False,
        )

    def test_booking_locks_timeslot_immediately_and_blocks_second_customer(self):
        # User A books the slot
        res_a = self.client.post(
            '/api/bookings/',
            {
                'user': self.user_a.id,
                'astrologer': self.astro.id,
                'language': self.lang.id,
                'topic': self.topic.id,
                'time_slot': self.slot.id,
                'consultation_type': 'book_call',
                'duration_minutes': 20,
                'amount': '500.00',
            },
            format='json',
        )
        self.assertEqual(res_a.status_code, status.HTTP_201_CREATED, res_a.content)

        # DB column is_booked is immediately True
        self.slot.refresh_from_db()
        self.assertTrue(self.slot.is_booked)

        # Website slot listing marks slot as is_booked=True (disabled in UI)
        all_slots = self.client.get(
            f'/api/time-slots/?astrologer={self.astro.id}&date={self.tomorrow}'
        )
        self.assertEqual(all_slots.status_code, status.HTTP_200_OK)
        self.assertTrue(all_slots.json()['results'][0]['is_booked'])

        # Available-only endpoints exclude the booked slot
        unbooked = self.client.get(
            f'/api/time-slots/?astrologer={self.astro.id}&date={self.tomorrow}&is_booked=false'
        )
        self.assertEqual(unbooked.json()['results'], [])
        avail_slots = self.client.get(
            f'/api/time-slots/available_slots/?astrologer={self.astro.id}&date={self.tomorrow}'
        )
        self.assertEqual(avail_slots.json(), [])

        # User B trying to book the same slot gets 400 Bad Request
        res_b = self.client.post(
            '/api/bookings/',
            {
                'user': self.user_b.id,
                'astrologer': self.astro.id,
                'language': self.lang.id,
                'topic': self.topic.id,
                'time_slot': self.slot.id,
                'consultation_type': 'book_call',
                'duration_minutes': 20,
                'amount': '500.00',
            },
            format='json',
        )
        self.assertEqual(res_b.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('time_slot', res_b.json())

    @patch('api.views._get_rtc_token_builder')
    def test_in_call_and_completed_status_lifecycle_blocks_rejoin(self, mock_get_builder):
        import time as _time
        from unittest.mock import MagicMock
        from .views import _AGORA_APP_ID

        booking = Booking.objects.create(
            user=self.user_a,
            astrologer=self.astro,
            language=self.lang,
            topic=self.topic,
            time_slot=None,
            consultation_type='speak_now',
            duration_minutes=20,
            amount=Decimal('500.00'),
            status='confirmed',
        )

        channel = f'call_{booking.id}'
        builder_mock = MagicMock()
        builder_mock.buildTokenWithUid.return_value = _make_synthetic_006_token(
            _AGORA_APP_ID, channel, int(_time.time()) + 86400
        )
        mock_get_builder.return_value = builder_mock

        # 1. Initiate / active call -> booking list shows call_status == 'in_call'
        vc = _insert_test_video_call(
            booking,
            self.astro,
            self.user_a,
            channel,
            agora_token='',
            status_val='initiated',
        )
        init_res = self.client.post(
            '/api/video/initiate/',
            {
                'astrologer_id': self.astro.id,
                'booking_id': str(booking.id),
                'user_id': self.user_a.id,
            },
            format='json',
        )
        self.assertEqual(init_res.status_code, status.HTTP_200_OK, init_res.content)
        call_id = init_res.json()['id']
        self.assertEqual(call_id, str(vc.id))

        astro_list = self.client.get(f'/api/bookings/?astrologer={self.astro.id}')
        self.assertEqual(astro_list.status_code, status.HTTP_200_OK)
        b_item = astro_list.json()['results'][0]
        self.assertEqual(b_item['status'], 'confirmed')
        self.assertEqual(b_item['call_status'], 'in_call')
        self.assertEqual(b_item['active_call_id'], call_id)

        # 2. Connected status keeps call_status == 'in_call' (even without JWT / with expired JWT)
        conn_res = self.client.post(
            f'/api/video/update-status/{call_id}/',
            {'status': 'connected'},
            format='json',
            HTTP_AUTHORIZATION='Bearer expired.invalid.jwt',
        )
        self.assertEqual(conn_res.status_code, status.HTTP_200_OK)
        astro_list2 = self.client.get(f'/api/bookings/?astrologer={self.astro.id}')
        self.assertEqual(astro_list2.json()['results'][0]['call_status'], 'in_call')

        # 3. Ending call transitions VideoCall -> 'ended' AND Booking -> 'completed'
        end_res = self.client.post(
            f'/api/video/update-status/{call_id}/',
            {'status': 'ended'},
            format='json',
        )
        self.assertEqual(end_res.status_code, status.HTTP_200_OK)
        self.assertEqual(end_res.json()['status'], 'ended')

        booking.refresh_from_db()
        self.assertEqual(booking.status, 'completed')

        astro_list3 = self.client.get(f'/api/bookings/?astrologer={self.astro.id}')
        b_done = astro_list3.json()['results'][0]
        self.assertEqual(b_done['status'], 'completed')
        self.assertEqual(b_done['call_status'], 'completed')
        self.assertIsNone(b_done['active_call_id'])

        # 4. Re-initiating or re-joining a completed call is strictly blocked (400)
        reinit_res = self.client.post(
            '/api/video/initiate/',
            {
                'astrologer_id': self.astro.id,
                'booking_id': str(booking.id),
                'user_id': self.user_a.id,
            },
            format='json',
        )
        self.assertEqual(reinit_res.status_code, status.HTTP_400_BAD_REQUEST)

        rejoin_res = self.client.get(f'/api/video/join/{call_id}/')
        self.assertEqual(rejoin_res.status_code, status.HTTP_400_BAD_REQUEST)

        sess_res = self.client.get(f'/api/video/session/?booking_id={booking.id}')
        self.assertEqual(sess_res.status_code, status.HTTP_400_BAD_REQUEST)










