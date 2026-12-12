from datetime import timedelta
import json
import logging
import re
from urllib import error as urllib_error
from urllib import request as urllib_request

from django.conf import settings
from django.utils import timezone

try:
    import requests
except ImportError:  # pragma: no cover - stdlib fallback
    requests = None

logger = logging.getLogger(__name__)

DEFAULT_REQUEST_TIMEOUT_SECONDS = 15
MAX_WHATSAPP_TEXT_LENGTH = 4096
_PHONE_ALLOWED_CHARS_RE = re.compile(r'^\+?[\d\s().-]+$')
_WHITESPACE_RUN_RE = re.compile(r'\s+')

WHATSAPP_CONFIRMATION_HISTORY_STATUS = 'wa_confirmed'
WHATSAPP_REMINDER_HISTORY_STATUS = 'wa_reminder'
WHATSAPP_UNPAID_CREATED_HISTORY_STATUS = 'wa_created_unpaid'


def normalize_whatsapp_phone(phone):
    """
    Normalize a phone number to E.164 digits-only format for Meta WhatsApp Cloud API
    while preserving the provided country code.

    Examples:
        "+91 98765-43210" -> "919876543210"
        "+1 (415) 555-2671" -> "14155552671"
        "919876543210" -> "919876543210"
    """
    if not isinstance(phone, str):
        raise ValueError('Recipient phone number is required.')

    stripped = phone.strip()
    if not stripped:
        raise ValueError('Recipient phone number is required.')

    if not _PHONE_ALLOWED_CHARS_RE.fullmatch(stripped):
        raise ValueError(
            'Recipient phone number contains invalid characters. '
            'Use international format with country code (e.g. +919876543210).'
        )

    digits = re.sub(r'\D', '', stripped)
    if digits.startswith('0'):
        raise ValueError(
            'Recipient phone number must include a valid country code without a leading 0.'
        )

    if not (8 <= len(digits) <= 15):
        raise ValueError(
            'Recipient phone number must be between 8 and 15 digits including country code.'
        )

    return digits


def _sanitize_text(text, secret):
    if not text:
        return ''
    sanitized = str(text)
    if secret:
        sanitized = sanitized.replace(secret, '[REDACTED]')
    return sanitized


def _sanitize_template_param(value):
    """Meta rejects newlines, tabs, or >4 consecutive spaces inside template parameters."""
    cleaned = _WHITESPACE_RUN_RE.sub(' ', str(value or '')).strip()
    return cleaned or '-'


def _parse_meta_error(response_text, status_code, access_token):
    error_message = f'WhatsApp Cloud API request failed with HTTP {status_code}.'
    error_code = None

    if response_text:
        try:
            body = json.loads(response_text)
        except (ValueError, TypeError):
            body = None

        if isinstance(body, dict) and isinstance(body.get('error'), dict):
            meta_err = body['error']
            raw_msg = meta_err.get('message')
            if raw_msg:
                error_message = _sanitize_text(raw_msg, access_token)
            error_code = meta_err.get('code')

    return error_message, error_code


def _post_json(url, headers, payload, timeout):
    """
    Send an HTTP POST JSON request using `requests` if installed,
    otherwise fall back to Python's standard library `urllib.request`.
    Returns (status_code, response_text).
    """
    if requests is not None:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=timeout,
        )
        return response.status_code, response.text

    data = json.dumps(payload).encode('utf-8')
    req = urllib_request.Request(url, data=data, headers=headers, method='POST')
    try:
        with urllib_request.urlopen(req, timeout=timeout) as resp:
            return resp.getcode(), resp.read().decode('utf-8', errors='replace')
    except urllib_error.HTTPError as exc:
        body = exc.read().decode('utf-8', errors='replace') if exc.fp else ''
        return exc.code, body


def _send_whatsapp_payload(normalized_recipient, payload, timeout=DEFAULT_REQUEST_TIMEOUT_SECONDS):
    access_token = (getattr(settings, 'WHATSAPP_ACCESS_TOKEN', '') or '').strip()
    phone_number_id = (getattr(settings, 'WHATSAPP_PHONE_NUMBER_ID', '') or '').strip()
    api_version = (getattr(settings, 'WHATSAPP_API_VERSION', '') or 'v25.0').strip() or 'v25.0'

    if not access_token or not phone_number_id:
        logger.warning('WhatsApp Cloud API credentials are not configured.')
        return {
            'success': False,
            'message_id': None,
            'recipient': normalized_recipient,
            'status_code': None,
            'error': 'WhatsApp Cloud API credentials are not configured.',
            'error_code': 'not_configured',
        }

    url = f'https://graph.facebook.com/{api_version}/{phone_number_id}/messages'
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json',
    }

    try:
        status_code, response_text = _post_json(url, headers, payload, timeout=timeout)
    except TimeoutError:
        logger.error('WhatsApp Cloud API request timed out.')
        return {
            'success': False,
            'message_id': None,
            'recipient': normalized_recipient,
            'status_code': None,
            'error': 'WhatsApp Cloud API request timed out.',
            'error_code': 'timeout',
        }
    except Exception as exc:
        if requests is not None and isinstance(exc, requests.Timeout):
            logger.error('WhatsApp Cloud API request timed out.')
            return {
                'success': False,
                'message_id': None,
                'recipient': normalized_recipient,
                'status_code': None,
                'error': 'WhatsApp Cloud API request timed out.',
                'error_code': 'timeout',
            }

        logger.error(
            'WhatsApp Cloud API network error: %s',
            _sanitize_text(type(exc).__name__, access_token),
        )
        return {
            'success': False,
            'message_id': None,
            'recipient': normalized_recipient,
            'status_code': None,
            'error': 'Failed to communicate with WhatsApp Cloud API.',
            'error_code': 'network_error',
        }

    if 200 <= status_code < 300:
        try:
            data = json.loads(response_text) if response_text else {}
        except (ValueError, TypeError):
            logger.error('WhatsApp Cloud API returned invalid JSON (HTTP %s).', status_code)
            return {
                'success': False,
                'message_id': None,
                'recipient': normalized_recipient,
                'status_code': status_code,
                'error': 'WhatsApp Cloud API returned an invalid response.',
                'error_code': 'invalid_response',
            }

        messages = data.get('messages') if isinstance(data, dict) else None
        message_id = None
        if isinstance(messages, list) and messages and isinstance(messages[0], dict):
            message_id = messages[0].get('id')

        if not message_id:
            logger.error('WhatsApp Cloud API succeeded without returning a message ID.')
            return {
                'success': False,
                'message_id': None,
                'recipient': normalized_recipient,
                'status_code': status_code,
                'error': 'WhatsApp Cloud API did not return a message ID.',
                'error_code': 'missing_message_id',
            }

        logger.info(
            'WhatsApp message sent successfully (message_id=%s, status=%s).',
            message_id,
            status_code,
        )
        return {
            'success': True,
            'message_id': message_id,
            'recipient': normalized_recipient,
            'status_code': status_code,
            'error': None,
        }

    error_message, error_code = _parse_meta_error(response_text, status_code, access_token)
    logger.error(
        'WhatsApp Cloud API error (status=%s, error_code=%s): %s',
        status_code,
        error_code,
        error_message,
    )
    return {
        'success': False,
        'message_id': None,
        'recipient': normalized_recipient,
        'status_code': status_code,
        'error': error_message,
        'error_code': error_code,
    }


def send_whatsapp_message(to_phone, message, timeout=DEFAULT_REQUEST_TIMEOUT_SECONDS):
    """
    Send a WhatsApp text message via Meta WhatsApp Cloud API.

    Credentials are read dynamically from Django settings / environment variables
    and are never logged or returned in responses or error messages.
    """
    try:
        normalized_recipient = normalize_whatsapp_phone(to_phone)
    except ValueError as exc:
        return {
            'success': False,
            'message_id': None,
            'recipient': None,
            'status_code': None,
            'error': str(exc),
            'error_code': 'validation_error',
        }

    if not isinstance(message, str) or not message.strip():
        return {
            'success': False,
            'message_id': None,
            'recipient': normalized_recipient,
            'status_code': None,
            'error': 'Message text is required and cannot be empty.',
            'error_code': 'validation_error',
        }

    cleaned_message = message.strip()
    if len(cleaned_message) > MAX_WHATSAPP_TEXT_LENGTH:
        return {
            'success': False,
            'message_id': None,
            'recipient': normalized_recipient,
            'status_code': None,
            'error': f'Message text cannot exceed {MAX_WHATSAPP_TEXT_LENGTH} characters.',
            'error_code': 'validation_error',
        }

    payload = {
        'messaging_product': 'whatsapp',
        'recipient_type': 'individual',
        'to': normalized_recipient,
        'type': 'text',
        'text': {
            'preview_url': False,
            'body': cleaned_message,
        },
    }
    return _send_whatsapp_payload(normalized_recipient, payload, timeout=timeout)


def send_whatsapp_template_message(
    to_phone,
    template_name,
    language_code=None,
    body_parameters=None,
    timeout=DEFAULT_REQUEST_TIMEOUT_SECONDS,
):
    """
    Send an approved Meta WhatsApp Utility/Template message via Meta Cloud API.
    """
    try:
        normalized_recipient = normalize_whatsapp_phone(to_phone)
    except ValueError as exc:
        return {
            'success': False,
            'message_id': None,
            'recipient': None,
            'status_code': None,
            'error': str(exc),
            'error_code': 'validation_error',
        }

    if not isinstance(template_name, str) or not template_name.strip():
        return {
            'success': False,
            'message_id': None,
            'recipient': normalized_recipient,
            'status_code': None,
            'error': 'WhatsApp template name is required.',
            'error_code': 'validation_error',
        }

    lang = (
        (language_code or '').strip()
        or (getattr(settings, 'WHATSAPP_TEMPLATE_LANG', '') or 'en').strip()
        or 'en'
    )

    template_obj = {
        'name': template_name.strip(),
        'language': {'code': lang},
    }
    if body_parameters:
        template_obj['components'] = [
            {
                'type': 'body',
                'parameters': [
                    {'type': 'text', 'text': _sanitize_template_param(param)}
                    for param in body_parameters
                ],
            }
        ]

    payload = {
        'messaging_product': 'whatsapp',
        'recipient_type': 'individual',
        'to': normalized_recipient,
        'type': 'template',
        'template': template_obj,
    }
    return _send_whatsapp_payload(normalized_recipient, payload, timeout=timeout)


def _build_booking_whatsapp_context(booking):
    customer_name = ' '.join(
        part for part in (
            (booking.user.first_name or '').strip(),
            (booking.user.last_name or '').strip(),
        ) if part
    ) or 'Customer'
    astrologer_name = (booking.astrologer.name or '').strip() or 'Astrologer'
    language_name = (booking.language.name or '').strip() if booking.language_id else ''
    topic_name = (booking.topic.name or '').strip() if booking.topic_id else ''

    # Always derive consultation date & time strictly from TimeSlot (never Booking.created_at)
    if booking.time_slot is not None and booking.time_slot.date is not None:
        consultation_date = booking.time_slot.date.strftime('%d %b %Y')
    else:
        consultation_date = 'As scheduled'

    if booking.time_slot is not None and booking.time_slot.time is not None:
        consultation_time = booking.time_slot.time.strftime('%I:%M %p')
    else:
        consultation_time = 'As scheduled'

    return {
        'customer_name': customer_name,
        'astrologer_name': astrologer_name,
        'consultation_date': consultation_date,
        'consultation_time': consultation_time,
        'booking_reference': booking.booking_reference,
        'duration_minutes': booking.duration_minutes,
        'language_name': language_name,
        'topic_name': topic_name,
    }


def _format_booking_confirmation_text(ctx):
    topic_line = ctx['topic_name']
    if ctx['language_name']:
        topic_line = f"{topic_line} ({ctx['language_name']})" if topic_line else ctx['language_name']

    lines = [
        f"Namaste {ctx['customer_name']}, your Punyam Astrology consultation is confirmed!",
        '',
        f"Booking Ref: {ctx['booking_reference']}",
        f"Astrologer: {ctx['astrologer_name']}",
        f"Date: {ctx['consultation_date']}",
        f"Time: {ctx['consultation_time']}",
        f"Duration: {ctx['duration_minutes']} mins",
    ]
    if topic_line:
        lines.append(f"Topic: {topic_line}")
    lines.extend(['', 'Thank you for booking with Punyam Astrology.'])
    return '\n'.join(lines)


def _format_booking_reminder_text(ctx):
    return '\n'.join([
        f"Namaste {ctx['customer_name']}, this is a reminder for your Punyam Astrology consultation tomorrow!",
        '',
        f"Booking Ref: {ctx['booking_reference']}",
        f"Astrologer: {ctx['astrologer_name']}",
        f"Date: {ctx['consultation_date']}",
        f"Time: {ctx['consultation_time']}",
        f"Duration: {ctx['duration_minutes']} mins",
        '',
        'Please join on time. We look forward to speaking with you!',
    ])


def _format_unpaid_booking_created_text(ctx):
    topic_line = ctx['topic_name']
    if ctx['language_name']:
        topic_line = f"{topic_line} ({ctx['language_name']})" if topic_line else ctx['language_name']

    lines = [
        f"Namaste {ctx['customer_name']}, your Punyam Astrology booking request has been received (Payment Pending - Test Mode).",
        '',
        f"Booking Ref: {ctx['booking_reference']}",
        f"Astrologer: {ctx['astrologer_name']}",
        f"Date: {ctx['consultation_date']}",
        f"Time: {ctx['consultation_time']}",
        f"Duration: {ctx['duration_minutes']} mins",
        'Payment Status: Pending (No payment collected)',
    ]
    if topic_line:
        lines.append(f"Topic: {topic_line}")
    lines.extend(['', 'Thank you for booking with Punyam Astrology.'])
    return '\n'.join(lines)


def send_unpaid_booking_created_whatsapp(booking):
    """
    Send a plain-text booking-received WhatsApp notice for an unpaid test booking
    ONLY when settings.BOOKING_WITHOUT_PAYMENT is enabled and booking is unpaid/pending.
    Never claims payment success, never modifies approved payment-confirmation templates,
    never substitutes CustomUser.phone, and prevents duplicates via BookingHistory.
    """
    from .models import BookingHistory

    booking_id = str(booking.id)

    if not getattr(settings, 'BOOKING_WITHOUT_PAYMENT', False):
        return {
            'success': False,
            'skipped': True,
            'reason': 'feature_disabled',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    if booking.status != 'pending' or booking.payment_id:
        return {
            'success': False,
            'skipped': True,
            'reason': 'not_unpaid_pending',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    contact_phone = (booking.contact_phone or '').strip()
    if not contact_phone:
        logger.info(
            'Skipping unpaid WhatsApp booking notice for %s: contact_phone is empty.',
            booking.booking_reference,
        )
        return {
            'success': False,
            'skipped': True,
            'reason': 'missing_contact_phone',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    if BookingHistory.objects.filter(
        booking=booking,
        status=WHATSAPP_UNPAID_CREATED_HISTORY_STATUS,
    ).exists():
        return {
            'success': False,
            'skipped': True,
            'reason': 'already_sent',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    ctx = _build_booking_whatsapp_context(booking)
    result = send_whatsapp_message(
        contact_phone,
        _format_unpaid_booking_created_text(ctx),
    )

    response_data = {
        **result,
        'skipped': False,
        'mode': 'text',
        'booking_id': booking_id,
        'booking_reference': booking.booking_reference,
        'status': booking.status,
    }

    if result['success']:
        BookingHistory.objects.create(
            booking=booking,
            status=WHATSAPP_UNPAID_CREATED_HISTORY_STATUS,
            notes=f"WhatsApp unpaid booking notice sent (text, message_id={result['message_id']})",
            changed_by=None,
        )

    return response_data


def send_booking_confirmation_whatsapp(booking):
    """
    Send WhatsApp booking confirmation for a confirmed booking to Booking.contact_phone.
    Uses approved Meta template if WHATSAPP_CONFIRMATION_TEMPLATE is configured;
    otherwise falls back to a formatted text message (ideal for Meta Test Number testing).
    Never substitutes CustomUser.phone and prevents duplicate sends via BookingHistory.
    """
    from .models import BookingHistory

    booking_id = str(booking.id)

    if booking.status != 'confirmed':
        return {
            'success': False,
            'skipped': True,
            'reason': 'not_confirmed',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    # Strictly use Booking.contact_phone — never fall back to CustomUser.phone
    contact_phone = (booking.contact_phone or '').strip()
    if not contact_phone:
        logger.info(
            'Skipping WhatsApp confirmation for booking %s: contact_phone is empty.',
            booking.booking_reference,
        )
        return {
            'success': False,
            'skipped': True,
            'reason': 'missing_contact_phone',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    if BookingHistory.objects.filter(
        booking=booking,
        status=WHATSAPP_CONFIRMATION_HISTORY_STATUS,
    ).exists():
        logger.info(
            'Skipping duplicate WhatsApp confirmation for booking %s.',
            booking.booking_reference,
        )
        return {
            'success': False,
            'skipped': True,
            'reason': 'already_sent',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    ctx = _build_booking_whatsapp_context(booking)
    template_name = (getattr(settings, 'WHATSAPP_CONFIRMATION_TEMPLATE', '') or '').strip()
    template_lang = (getattr(settings, 'WHATSAPP_TEMPLATE_LANG', '') or 'en').strip() or 'en'

    if template_name:
        result = send_whatsapp_template_message(
            contact_phone,
            template_name=template_name,
            language_code=template_lang,
            body_parameters=[
                ctx['customer_name'],
                ctx['astrologer_name'],
                ctx['consultation_date'],
                ctx['consultation_time'],
                ctx['booking_reference'],
            ],
        )
        mode = 'template'
    else:
        result = send_whatsapp_message(
            contact_phone,
            _format_booking_confirmation_text(ctx),
        )
        mode = 'text'

    response_data = {
        **result,
        'skipped': False,
        'mode': mode,
        'template_name': template_name or None,
        'booking_id': booking_id,
        'booking_reference': booking.booking_reference,
        'status': booking.status,
    }

    if result['success']:
        BookingHistory.objects.create(
            booking=booking,
            status=WHATSAPP_CONFIRMATION_HISTORY_STATUS,
            notes=f"WhatsApp booking confirmation sent ({mode}, message_id={result['message_id']})",
            changed_by=None,
        )

    return response_data


def send_booking_reminder_whatsapp(booking):
    """
    Send WhatsApp day-before reminder for a confirmed booking to Booking.contact_phone.
    Uses approved Meta template if WHATSAPP_REMINDER_TEMPLATE is configured;
    otherwise falls back to a formatted text message.
    Never substitutes CustomUser.phone, never uses Booking.created_at, and prevents duplicates.
    """
    from .models import BookingHistory

    booking_id = str(booking.id)

    if booking.status != 'confirmed':
        return {
            'success': False,
            'skipped': True,
            'reason': 'not_confirmed',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    if booking.time_slot is None or booking.time_slot.date is None:
        return {
            'success': False,
            'skipped': True,
            'reason': 'missing_time_slot',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    # Strictly use Booking.contact_phone — never fall back to CustomUser.phone
    contact_phone = (booking.contact_phone or '').strip()
    if not contact_phone:
        logger.info(
            'Skipping WhatsApp reminder for booking %s: contact_phone is empty.',
            booking.booking_reference,
        )
        return {
            'success': False,
            'skipped': True,
            'reason': 'missing_contact_phone',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    if BookingHistory.objects.filter(
        booking=booking,
        status=WHATSAPP_REMINDER_HISTORY_STATUS,
    ).exists():
        logger.info(
            'Skipping duplicate WhatsApp reminder for booking %s.',
            booking.booking_reference,
        )
        return {
            'success': False,
            'skipped': True,
            'reason': 'already_sent',
            'booking_id': booking_id,
            'booking_reference': booking.booking_reference,
            'status': booking.status,
            'message_id': None,
            'error': None,
        }

    ctx = _build_booking_whatsapp_context(booking)
    template_name = (getattr(settings, 'WHATSAPP_REMINDER_TEMPLATE', '') or '').strip()
    template_lang = (getattr(settings, 'WHATSAPP_TEMPLATE_LANG', '') or 'en').strip() or 'en'

    if template_name:
        result = send_whatsapp_template_message(
            contact_phone,
            template_name=template_name,
            language_code=template_lang,
            body_parameters=[
                ctx['customer_name'],
                ctx['astrologer_name'],
                ctx['consultation_date'],
                ctx['consultation_time'],
                ctx['booking_reference'],
            ],
        )
        mode = 'template'
    else:
        result = send_whatsapp_message(
            contact_phone,
            _format_booking_reminder_text(ctx),
        )
        mode = 'text'

    response_data = {
        **result,
        'skipped': False,
        'mode': mode,
        'template_name': template_name or None,
        'booking_id': booking_id,
        'booking_reference': booking.booking_reference,
        'status': booking.status,
    }

    if result['success']:
        BookingHistory.objects.create(
            booking=booking,
            status=WHATSAPP_REMINDER_HISTORY_STATUS,
            notes=f"WhatsApp day-before reminder sent ({mode}, message_id={result['message_id']})",
            changed_by=None,
        )

    return response_data


def send_day_before_reminders(target_date=None, dry_run=False):
    """
    Send WhatsApp reminders for all confirmed bookings whose TimeSlot.date
    matches `target_date` (defaults to tomorrow in local TIME_ZONE = Asia/Kolkata / IST).
    Skips cancelled, pending, payment_failed, completed, missing contact_phone, and already reminded bookings.
    """
    from .models import Booking, BookingHistory

    consultation_date = target_date or (timezone.localdate() + timedelta(days=1))

    bookings = Booking.objects.select_related(
        'user', 'astrologer', 'language', 'topic', 'time_slot'
    ).filter(
        status='confirmed',
        time_slot__date=consultation_date,
    ).order_by('time_slot__time', 'created_at')

    sent_count = 0
    skipped_count = 0
    failed_count = 0
    results = []

    for booking in bookings:
        if dry_run:
            contact_phone = (booking.contact_phone or '').strip()
            already_sent = BookingHistory.objects.filter(
                booking=booking,
                status=WHATSAPP_REMINDER_HISTORY_STATUS,
            ).exists()
            if not contact_phone:
                skipped_count += 1
                results.append({
                    'booking_id': str(booking.id),
                    'booking_reference': booking.booking_reference,
                    'skipped': True,
                    'reason': 'missing_contact_phone',
                })
            elif already_sent:
                skipped_count += 1
                results.append({
                    'booking_id': str(booking.id),
                    'booking_reference': booking.booking_reference,
                    'skipped': True,
                    'reason': 'already_sent',
                })
            else:
                results.append({
                    'booking_id': str(booking.id),
                    'booking_reference': booking.booking_reference,
                    'skipped': False,
                    'would_send': True,
                })
            continue

        result = send_booking_reminder_whatsapp(booking)
        results.append(result)
        if result.get('success'):
            sent_count += 1
        elif result.get('skipped'):
            skipped_count += 1
        else:
            failed_count += 1

    return {
        'consultation_date': consultation_date.isoformat(),
        'dry_run': dry_run,
        'total_eligible': bookings.count(),
        'sent': sent_count,
        'skipped': skipped_count,
        'failed': failed_count,
        'results': results,
    }
