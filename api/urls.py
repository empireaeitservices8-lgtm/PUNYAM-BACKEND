
# from django.urls import path, include
# from rest_framework.routers import DefaultRouter
# from api.views import admin_page
# from rest_framework_simplejwt.views import TokenRefreshView
# from .views import (
#     RegisterView, LoginView, UserProfileView, LanguageViewSet,
#     ConsultationTopicViewSet, AstrologerViewSet, TimeSlotViewSet,
#     BookingViewSet, BookingHistoryViewSet, VideoCallViewSet,
#     GenerateAgoraTokenView, InitiateVideoCallView, JoinVideoCallView,
#     UpdateCallStatusView, GetVideoCallByBookingView
# )

# router = DefaultRouter()
# router.register(r'languages', LanguageViewSet)
# router.register(r'consultation-topics', ConsultationTopicViewSet)
# router.register(r'astrologers', AstrologerViewSet)
# router.register(r'time-slots', TimeSlotViewSet)
# router.register(r'bookings', BookingViewSet)
# router.register(r'booking-history', BookingHistoryViewSet)
# router.register(r'video-calls', VideoCallViewSet)

# urlpatterns = [
#     path('admin-page/', admin_page, name='admin_page'),
#     path('', include(router.urls)),
#     path('auth/register/', RegisterView.as_view(), name='register'),
#     path('auth/login/', LoginView.as_view(), name='login'),
#     path('auth/profile/', UserProfileView.as_view(), name='profile'),
#     path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
#     path('video/agora-token/', GenerateAgoraTokenView.as_view(), name='agora_token'),
#     path('video/initiate/', InitiateVideoCallView.as_view(), name='initiate_call'),
#     path('video/session/', GetVideoCallByBookingView.as_view(), name='get_video_call_by_booking'),
#     path('video/join/<uuid:call_id>/', JoinVideoCallView.as_view(), name='join_call'),
#     path('video/update-status/<uuid:call_id>/', UpdateCallStatusView.as_view(), name='update_call_status'),
# ]

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from api.views import admin_page,astrologer_page
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    RegisterView, LoginView, UserProfileView, LanguageViewSet,
    ConsultationTopicViewSet, AstrologerViewSet, TimeSlotViewSet,
    BookingViewSet, BookingHistoryViewSet, VideoCallViewSet,
    GenerateAgoraTokenView, InitiateVideoCallView, JoinVideoCallView,
    UpdateCallStatusView, GetVideoCallByBookingView, VerifyPaymentView,
    CreateRazorpayOrderView, RazorpayWebhookView, CheckAstrologerView,
    InternalBookingNotificationDataView, WhatsAppTestMessageView,
    WhatsAppSendBookingConfirmationView, WhatsAppSendDayBeforeRemindersView,
    BookingConfigView
)

router = DefaultRouter()
router.register(r'languages', LanguageViewSet)
router.register(r'consultation-topics', ConsultationTopicViewSet)
router.register(r'astrologers', AstrologerViewSet)
router.register(r'time-slots', TimeSlotViewSet)
router.register(r'bookings', BookingViewSet)
router.register(r'booking-history', BookingHistoryViewSet)
router.register(r'video-calls', VideoCallViewSet)

urlpatterns = [
        path('astrologer-page/', astrologer_page, name='astrologer_page'),
    path('check-astrologer/', CheckAstrologerView.as_view(), name='check_astrologer'),


    path('admin-page/', admin_page, name='admin_page'),
    path('', include(router.urls)),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/profile/', UserProfileView.as_view(), name='profile'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('booking-config/', BookingConfigView.as_view(), name='booking_config'),
    path('bookings/<uuid:booking_id>/create-order/', CreateRazorpayOrderView.as_view(), name='create_razorpay_order'),
    path('bookings/<uuid:booking_id>/verify-payment/', VerifyPaymentView.as_view(), name='verify_payment'),
    path('razorpay/create-order/', CreateRazorpayOrderView.as_view(), name='razorpay_create_order'),
    path('razorpay/webhook/', RazorpayWebhookView.as_view(), name='razorpay_webhook'),
    path('webhooks/razorpay/', RazorpayWebhookView.as_view(), name='webhooks_razorpay'),
    path(
        'internal/bookings/<uuid:booking_id>/notification-data/',
        InternalBookingNotificationDataView.as_view(),
        name='internal_booking_notification_data',
    ),
    path(
        'internal/whatsapp/test-send/',
        WhatsAppTestMessageView.as_view(),
        name='whatsapp_test_send',
    ),
    path(
        'internal/whatsapp/send-booking-confirmation/<uuid:booking_id>/',
        WhatsAppSendBookingConfirmationView.as_view(),
        name='whatsapp_send_booking_confirmation',
    ),
    path(
        'internal/whatsapp/send-reminders/',
        WhatsAppSendDayBeforeRemindersView.as_view(),
        name='whatsapp_send_reminders',
    ),
    path('video/agora-token/', GenerateAgoraTokenView.as_view(), name='agora_token'),
    path('video/initiate/', InitiateVideoCallView.as_view(), name='initiate_call'),
    path('video/session/', GetVideoCallByBookingView.as_view(), name='get_video_call_by_booking'),
    path('video/join/<uuid:call_id>/', JoinVideoCallView.as_view(), name='join_call'),
    path('video/update-status/<uuid:call_id>/', UpdateCallStatusView.as_view(), name='update_call_status'),
]
