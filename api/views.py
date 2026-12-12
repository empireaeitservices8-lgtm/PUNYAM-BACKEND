

# from rest_framework import viewsets, filters, status
# from django.shortcuts import render
# from rest_framework.decorators import action
# from rest_framework.response import Response
# from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
# from rest_framework.views import APIView
# from rest_framework_simplejwt.tokens import RefreshToken
# from django_filters.rest_framework import DjangoFilterBackend
# from django.utils import timezone
# from datetime import timedelta, date
# from decouple import config
# import uuid
# import hmac
# import hashlib
# import base64
# import json
# from django.conf import settings
# from .models import (
#     CustomUser, Language, ConsultationTopic,
#     Astrologer, AstrologerAvailability, TimeSlot, Booking, BookingHistory, VideoCall
# )
# from .serializers import (
#     UserSerializer, UserRegistrationSerializer, LanguageSerializer,
#     ConsultationTopicSerializer, AstrologerSerializer, AstrologerDetailSerializer,
#     AstrologerAvailabilitySerializer, TimeSlotSerializer, BookingSerializer,
#     BookingCreateSerializer, BookingSummarySerializer, BookingHistorySerializer,
#     VideoCallSerializer, VideoCallCreateSerializer,AstrologerSerializer,AstrologerDetailSerializer

# )


# # ============================================================
# # Authentication Views
# # ============================================================

# class RegisterView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         serializer = UserRegistrationSerializer(data=request.data)
#         if serializer.is_valid():
#             user = serializer.save()
#             refresh = RefreshToken.for_user(user)
#             return Response({
#                 'user': UserSerializer(user).data,
#                 'refresh': str(refresh),
#                 'access': str(refresh.access_token),
#             }, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# class LoginView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         email = request.data.get('email')
#         password = request.data.get('password')

#         if not email or not password:
#             return Response(
#                 {'error': 'Email and password are required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             user = CustomUser.objects.get(email=email)
#         except CustomUser.DoesNotExist:
#             return Response(
#                 {'error': 'Invalid credentials.'},
#                 status=status.HTTP_401_UNAUTHORIZED
#             )

#         if user.check_password(password):
#             refresh = RefreshToken.for_user(user)
#             return Response({
#                 'user': UserSerializer(user).data,
#                 'refresh': str(refresh),
#                 'access': str(refresh.access_token),
#             }, status=status.HTTP_200_OK)

#         return Response(
#             {'error': 'Invalid credentials.'},
#             status=status.HTTP_401_UNAUTHORIZED
#         )





# class CheckAstrologerView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         email = request.data.get('email')

#         if not email:
#             return Response(
#                 {'error': 'Email is required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             # Check if email belongs to an astrologer
#             astrologer = Astrologer.objects.get(user__email=email)
#             return Response({
#                 'message': 'Astrologer found',
#                 'astrologer_id': str(astrologer.id),
#                 'astrologer_name': astrologer.name
#             }, status=status.HTTP_200_OK)
#         except Astrologer.DoesNotExist:
#             # Check if user exists but doesn't have astrologer profile
#             try:
#                 user = CustomUser.objects.get(email=email)
#                 return Response(
#                     {'error': 'User exists but is not registered as an astrologer. Please contact admin to link your account.'},
#                     status=status.HTTP_401_UNAUTHORIZED
#                 )
#             except CustomUser.DoesNotExist:
#                 return Response(
#                     {'error': 'No account found with this email. Please register first.'},
#                     status=status.HTTP_401_UNAUTHORIZED
#                 )


# class UserProfileView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request):
#         user_id = request.query_params.get('user_id')
#         if not user_id:
#             return Response(
#                 {'error': 'user_id parameter is required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             user = CustomUser.objects.get(id=user_id)
#         except CustomUser.DoesNotExist:
#             return Response(
#                 {'error': 'User not found.'},
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         serializer = UserSerializer(user)
#         return Response(serializer.data)


# # ============================================================
# # Language ViewSet
# # ============================================================

# class LanguageViewSet(viewsets.ModelViewSet):
#     queryset = Language.objects.all()
#     serializer_class = LanguageSerializer
#     ordering = ['name']
#     permission_classes = [AllowAny]


# # ============================================================
# # Consultation Topic ViewSet
# # ============================================================

# class ConsultationTopicViewSet(viewsets.ModelViewSet):
#     queryset = ConsultationTopic.objects.all()
#     serializer_class = ConsultationTopicSerializer
#     ordering = ['name']
#     permission_classes = [AllowAny]


# # ============================================================
# # Astrologer ViewSet
# # ============================================================

# class AstrologerViewSet(viewsets.ModelViewSet):
#     queryset = Astrologer.objects.select_related('user').prefetch_related('languages').all()
#     serializer_class = AstrologerSerializer
#     filter_backends = [filters.SearchFilter, filters.OrderingFilter]
#     permission_classes = [AllowAny]
#     search_fields = ['name', 'bio']
#     ordering_fields = ['rating', 'total_reviews', 'experience_years', 'price_per_minute']
#     ordering = ['-rating', '-total_reviews']

#     def create(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)

#         # If user is provided in the request, use it. Otherwise, create a simple user
#         if not serializer.validated_data.get('user'):
#             # Create a simple user automatically
#             from .models import CustomUser
#             user = CustomUser.objects.create_user(
#                 email=f"astrologer_{serializer.validated_data['name'].replace(' ', '_').lower()}@punyam.com",
#                 first_name=serializer.validated_data['name'].split(' ')[0],
#                 last_name=' '.join(serializer.validated_data['name'].split(' ')[1:]) if ' ' in serializer.validated_data['name'] else '',
#                 phone='0000000000',
#                 password='password123'
#             )
#             serializer.validated_data['user'] = user

#         self.perform_create(serializer)
#         headers = self.get_success_headers(serializer.data)
#         return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

#     def retrieve(self, request, *args, **kwargs):
#         instance = self.get_object()
#         # serializer = AstrologerDetailSerializer(instance)
#         serializer = AstrologerSerializer(instance)

#         return Response(serializer.data)

#     @action(detail=True, methods=['get'])
#     def availability(self, request, pk=None):
#         astrologer = self.get_object()
#         availabilities = astrologer.availabilities.filter(is_available=True)
#         serializer = AstrologerAvailabilitySerializer(availabilities, many=True)
#         return Response(serializer.data)


# # ============================================================
# # Time Slot ViewSet
# # ============================================================

# # class TimeSlotViewSet(viewsets.ReadOnlyModelViewSet):
# #     queryset = TimeSlot.objects.select_related('astrologer').all()
# #     serializer_class = TimeSlotSerializer
# #     filter_backends = [DjangoFilterBackend]
# #     filterset_fields = ['astrologer', 'date', 'period', 'is_booked']
# #     ordering = ['date', 'time']

# #     @action(detail=False, methods=['get'])
# #     def available_dates(self, request):
# #         astrologer_id = request.query_params.get('astrologer')
# #         if not astrologer_id:
# #             return Response(
# #                 {'error': 'Astrologer ID is required.'},
# #                 status=status.HTTP_400_BAD_REQUEST
# #             )

# #         slots = TimeSlot.objects.filter(
# #             astrologer_id=astrologer_id,
# #             is_booked=False,
# #             date__gte=timezone.now().date()
# #         ).values_list('date', flat=True).distinct()

# #         dates = []
# #         for slot_date in slots[:7]:
# #             if slot_date == timezone.now().date():
# #                 dates.append({'value': slot_date, 'label': 'Today'})
# #             elif slot_date == timezone.now().date() + timedelta(days=1):
# #                 dates.append({'value': slot_date, 'label': 'Tomorrow'})
# #             else:
# #                 dates.append({'value': slot_date, 'label': slot_date.strftime('%A')})

# #         return Response(dates)

# #     @action(detail=False, methods=['get'])
# #     def available_slots(self, request):
# #         astrologer_id = request.query_params.get('astrologer')
# #         slot_date = request.query_params.get('date')

# #         if not astrologer_id or not slot_date:
# #             return Response(
# #                 {'error': 'Astrologer ID and date are required.'},
# #                 status=status.HTTP_400_BAD_REQUEST
# #             )

# #         slots = TimeSlot.objects.filter(
# #             astrologer_id=astrologer_id,
# #             date=slot_date,
# #             is_booked=False
# #         ).order_by('time')

# #         serializer = TimeSlotSerializer(slots, many=True)
# #         return Response(serializer.data)

# class TimeSlotViewSet(viewsets.ModelViewSet):
#     queryset = TimeSlot.objects.select_related('astrologer').all()
#     serializer_class = TimeSlotSerializer
#     filter_backends = [DjangoFilterBackend]
#     filterset_fields = ['astrologer', 'date', 'period', 'is_booked']
#     ordering = ['date', 'time']
#     permission_classes = [AllowAny]

#     @action(detail=False, methods=['get'])
#     def available_dates(self, request):
#         astrologer_id = request.query_params.get('astrologer')
#         if not astrologer_id:
#             return Response(
#                 {'error': 'Astrologer ID is required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         slots = TimeSlot.objects.filter(
#             astrologer_id=astrologer_id,
#             is_booked=False,
#             date__gte=timezone.now().date()
#         ).values_list('date', flat=True).distinct()

#         dates = []
#         for slot_date in slots[:7]:
#             if slot_date == timezone.now().date():
#                 dates.append({'value': slot_date, 'label': 'Today'})
#             elif slot_date == timezone.now().date() + timedelta(days=1):
#                 dates.append({'value': slot_date, 'label': 'Tomorrow'})
#             else:
#                 dates.append({'value': slot_date, 'label': slot_date.strftime('%A')})

#         return Response(dates)

# # ============================================================
# # Booking ViewSet
# # ============================================================

# class BookingViewSet(viewsets.ModelViewSet):
#     queryset = Booking.objects.select_related(
#         'user', 'astrologer', 'language', 'topic', 'time_slot'
#     ).prefetch_related('history').all()
#     serializer_class = BookingSerializer
#     filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
#     filterset_fields = ['user', 'astrologer', 'status', 'consultation_type']
#     ordering_fields = ['created_at', 'date']
#     ordering = ['-created_at']

#     def get_permissions(self):
#         if self.action in ['create', 'my_bookings']:
#             return [AllowAny()]
#         elif self.action in ['update', 'partial_update', 'destroy', 'cancel']:
#             return [AllowAny()]
#         return [AllowAny()]

#     def get_serializer_class(self):
#         if self.action == 'create':
#             return BookingCreateSerializer
#         elif self.action == 'summary':
#             return BookingSummarySerializer
#         return BookingSerializer

#     def perform_create(self, serializer):
#         serializer.save()

#     @action(detail=False, methods=['get'])
#     def my_bookings(self, request):
#         user_id = request.query_params.get('user_id')
#         if not user_id:
#             return Response(
#                 {'error': 'user_id parameter is required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         bookings = self.queryset.filter(user_id=user_id)
#         serializer = self.get_serializer(bookings, many=True)
#         return Response(serializer.data)

#     @action(detail=True, methods=['get'])
#     def summary(self, request, pk=None):
#         booking = self.get_object()
#         if booking.user != request.user:
#             return Response(
#                 {'error': 'You do not have permission to view this booking.'},
#                 status=status.HTTP_403_FORBIDDEN
#             )
#         serializer = BookingSummarySerializer(booking)
#         return Response(serializer.data)

#     @action(detail=True, methods=['post'])
#     def initiate_payment(self, request, pk=None):
#         booking = self.get_object()

#         if booking.status != 'pending':
#             return Response(
#                 {'error': 'Booking is not in pending state.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # In a real implementation, integrate with payment gateway here
#         # For now, we'll simulate payment initiation
#         payment_id = f"PAY_{booking.booking_reference}"
#         booking.payment_id = payment_id
#         booking.save()

#         return Response({
#             'payment_id': payment_id,
#             'amount': booking.amount,
#             'message': 'Payment initiated successfully'
#         })

#     @action(detail=True, methods=['post'])
#     def confirm_payment(self, request, pk=None):
#         booking = self.get_object()

#         if booking.status != 'pending':
#             return Response(
#                 {'error': 'Booking is not in pending state.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # Mark time slot as booked
#         booking.time_slot.is_booked = True
#         booking.time_slot.save()

#         # Update booking status
#         booking.status = 'confirmed'
#         booking.payment_completed_at = timezone.now()
#         booking.save()

#         # Create booking history entry
#         BookingHistory.objects.create(
#             booking=booking,
#             status='confirmed',
#             notes='Payment completed successfully',
#             changed_by=booking.user
#         )

#         serializer = BookingSerializer(booking)
#         return Response(serializer.data)

#     @action(detail=True, methods=['post'])
#     def cancel(self, request, pk=None):
#         booking = self.get_object()

#         if booking.status in ['completed', 'cancelled']:
#             return Response(
#                 {'error': 'Cannot cancel a completed or already cancelled booking.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # Release the time slot
#         booking.time_slot.is_booked = False
#         booking.time_slot.save()

#         # Update booking status
#         booking.status = 'cancelled'
#         booking.save()

#         # Create booking history entry
#         BookingHistory.objects.create(
#             booking=booking,
#             status='cancelled',
#             notes='Booking cancelled by user',
#             changed_by=booking.user
#         )

#         serializer = BookingSerializer(booking)
#         return Response(serializer.data)


# # ============================================================
# # Booking History ViewSet
# # ============================================================

# class BookingHistoryViewSet(viewsets.ReadOnlyModelViewSet):
#     queryset = BookingHistory.objects.select_related('booking', 'changed_by').all()
#     serializer_class = BookingHistorySerializer
#     filter_backends = [DjangoFilterBackend]
#     filterset_fields = ['booking']
#     ordering = ['-changed_at']
#     permission_classes = [AllowAny]


# class VerifyPaymentView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, booking_id):
#         try:
#             booking = Booking.objects.get(id=booking_id)
#         except Booking.DoesNotExist:
#             return Response(
#                 {'error': 'Booking not found'},
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         # Verify user owns this booking
#         if booking.user != request.user:
#             return Response(
#                 {'error': 'Not authorized to verify this booking'},
#                 status=status.HTTP_403_FORBIDDEN
#             )

#         razorpay_order_id = request.data.get('razorpay_order_id')
#         razorpay_payment_id = request.data.get('razorpay_payment_id')
#         razorpay_signature = request.data.get('razorpay_signature')

#         if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
#             return Response(
#                 {'error': 'razorpay_order_id, razorpay_payment_id, and razorpay_signature are required'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # Get Razorpay key secret from settings
#         razorpay_key_secret = config('RAZORPAY_KEY_SECRET', default='')

#         if not razorpay_key_secret:
#             return Response(
#                 {'error': 'Razorpay key secret not configured'},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )

#         # Generate expected signature
#         expected_signature = hmac.new(
#             razorpay_key_secret.encode('utf-8'),
#             f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8'),
#             hashlib.sha256
#         ).hexdigest()

#         # Constant-time comparison to prevent timing attacks
#         if not hmac.compare_digest(expected_signature, razorpay_signature):
#             return Response(
#                 {'error': 'Invalid payment signature'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # Signature is valid, update booking
#         if booking.status == 'pending':
#             booking.status = 'confirmed'
#             booking.payment_id = razorpay_payment_id
#             booking.payment_completed_at = timezone.now()
#             booking.save()

#             # Create booking history entry
#             BookingHistory.objects.create(
#                 booking=booking,
#                 status='confirmed',
#                 notes='Payment verified successfully',
#                 changed_by=request.user
#             )

#         serializer = BookingSerializer(booking)
#         return Response(serializer.data)


# # ============================================================
# # Video Call Views
# # ============================================================

# def validate_booking_time(booking):
#     """
#     Validate if the current time is within the booking's scheduled time slot.
#     Returns None if valid, or a Response object with error if invalid.
#     Only applies to book_call type consultations.
#     """
#     if booking.consultation_type == 'book_call' and booking.time_slot:
#         from datetime import datetime
#         from django.utils import timezone as django_timezone

#         now = django_timezone.now()
#         slot_date = booking.time_slot.date
#         slot_time = booking.time_slot.time

#         # Combine date and time to get the scheduled datetime
#         scheduled_datetime = django_timezone.make_aware(
#             datetime.combine(slot_date, slot_time)
#         )

#         # Allow joining within 5 minutes before the scheduled time
#         # and for the duration of the booking
#         grace_period_minutes = 5
#         booking_duration = booking.duration_minutes or 30

#         start_time = scheduled_datetime - django_timezone.timedelta(minutes=grace_period_minutes)
#         end_time = scheduled_datetime + django_timezone.timedelta(minutes=booking_duration)

#         # Format time for display
#         formatted_time = scheduled_datetime.strftime('%d %b %Y at %I:%M %p')

#         if now < start_time:
#             return Response(
#                 {
#                     'error': 'Please join at the correct time',
#                     'message': f'Your consultation is scheduled for {formatted_time}. You can join {grace_period_minutes} minutes before the scheduled time.',
#                     'scheduled_start': scheduled_datetime.isoformat()
#                 },
#                 status=status.HTTP_403_FORBIDDEN
#             )

#         if now > end_time:
#             return Response(
#                 {
#                     'error': 'Please join at the correct time',
#                     'message': f'Your consultation time has passed. The scheduled time was {formatted_time}.',
#                     'scheduled_start': scheduled_datetime.isoformat()
#                 },
#                 status=status.HTTP_403_FORBIDDEN
#             )

#     return None


# class GenerateAgoraTokenView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         channel_name = request.data.get('channel_name')
#         uid = request.data.get('uid', 0)  # Default to 0 if not provided

#         if not channel_name:
#             return Response(
#                 {'error': 'channel_name is required'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # Validate booking time if channel_name follows the "call_<booking_id>" pattern
#         if channel_name.startswith('call_'):
#             booking_id = channel_name[5:]  # Remove "call_" prefix
#             try:
#                 booking = Booking.objects.get(id=booking_id)
#                 time_validation = validate_booking_time(booking)
#                 if time_validation:
#                     return time_validation
#             except Booking.DoesNotExist:
#                 pass  # No booking, proceed with token generation

#         # Agora credentials
#         app_id = '96dfda91444047d18702f2c4fe78ff9d'
#         app_certificate = '2c56d7dd714d4b44802cd294cae542d6'

#         # Try to use agora-token-builder if available
#         try:
#             from agora_token_builder import RtcTokenBuilder
#             import time

#             # Token expiration (24 hours from now)
#             expire_time = int(time.time()) + 86400

#             # Build RTC token - use the correct API
#             token = RtcTokenBuilder.buildTokenWithUid(
#                 app_id,
#                 app_certificate,
#                 channel_name,
#                 uid,
#                 1,  # Role: 1 = publisher
#                 expire_time
#             )

#             return Response({
#                 'app_id': app_id,
#                 'channel_name': channel_name,
#                 'uid': uid,
#                 'token': token
#             })
#         except ImportError:
#             # Library not installed - return helpful error
#             return Response({
#                 'error': 'agora-token-builder library not installed on server. Please run: pip install agora-token-builder and restart the web application.',
#                 'app_id': app_id,
#                 'channel_name': channel_name,
#                 'uid': uid,
#                 'token': ''
#             }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
#         except Exception as e:
#             # Other errors
#             return Response({
#                 'error': f'Token generation failed: {str(e)}',
#                 'app_id': app_id,
#                 'channel_name': channel_name,
#                 'uid': uid,
#                 'token': ''
#             }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# class InitiateVideoCallView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         astrologer_id = request.data.get('astrologer_id')
#         booking_id = request.data.get('booking_id')
#         user_id = request.data.get('user_id')

#         if not astrologer_id:
#             return Response(
#                 {'error': 'astrologer_id is required'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             astrologer = Astrologer.objects.get(id=astrologer_id)
#         except Astrologer.DoesNotExist:
#             return Response(
#                 {'error': 'Astrologer not found'},
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         # Get user - either from authenticated request or from request data
#         if request.user.is_authenticated:
#             user = request.user
#         elif user_id:
#             try:
#                 user = CustomUser.objects.get(id=user_id)
#             except CustomUser.DoesNotExist:
#                 return Response(
#                     {'error': 'User not found'},
#                     status=status.HTTP_404_NOT_FOUND
#                 )
#         else:
#             return Response(
#                 {'error': 'user_id is required when not authenticated'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # Validate booking_id if provided
#         if booking_id:
#             try:
#                 booking = Booking.objects.get(id=booking_id)

#                 # Validate booking time using shared function
#                 time_validation = validate_booking_time(booking)
#                 if time_validation:
#                     return time_validation

#             except Booking.DoesNotExist:
#                 return Response(
#                     {'error': 'Booking not found'},
#                     status=status.HTTP_404_NOT_FOUND
#                 )

#         # Generate deterministic channel name based on booking_id or random if no booking
#         if booking_id:
#             # Use booking_id as channel name to ensure both sides join the same channel
#             channel_name = f"call_{booking_id}"
#         else:
#             # Generate random channel name for calls without booking
#             channel_name = f"call_{uuid.uuid4().hex[:16]}"

#         # Get existing video call for this booking (newest first), or create new one
#         if booking_id:
#             video_call = VideoCall.objects.filter(
#                 booking_id=booking_id,
#                 astrologer=astrologer,
#                 user=user
#             ).order_by('-created_at').first()

#             if video_call:
#                 # Update existing call with new channel name and reset if ended
#                 video_call.channel_name = channel_name
#                 if video_call.status in ['ended', 'failed']:
#                     video_call.status = 'initiated'
#                     video_call.started_at = None
#                     video_call.ended_at = None
#                     video_call.duration_seconds = 0
#                 video_call.save()
#                 created = False
#             else:
#                 # Create new video call
#                 video_call = VideoCall.objects.create(
#                     booking_id=booking_id,
#                     astrologer=astrologer,
#                     user=user,
#                     channel_name=channel_name,
#                     agora_token='',
#                     status='initiated'
#                 )
#                 created = True
#         else:
#             # No booking - always create new call
#             video_call = VideoCall.objects.create(
#                 booking_id=None,
#                 astrologer=astrologer,
#                 user=user,
#                 channel_name=channel_name,
#                 agora_token='',
#                 status='initiated'
#             )
#             created = True

#         # Generate Agora token for this call
#         try:
#             from agora_token_builder import RtcTokenBuilder
#             import time

#             # Token expiration (24 hours from now)
#             expire_time = int(time.time()) + 86400

#             # Build RTC token
#             token = RtcTokenBuilder.buildTokenWithUid(
#                 '96dfda91444047d18702f2c4fe78ff9d',
#                 '2c56d7dd714d4b44802cd294cae542d6',
#                 channel_name,
#                 0,
#                 1,  # Role: 1 = publisher
#                 expire_time
#             )

#             # Update the video call with the token
#             video_call.agora_token = token
#             video_call.save()
#         except Exception as e:
#             # Token generation failed, continue without it
#             pass

#         serializer = VideoCallSerializer(video_call)
#         if created:
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         else:
#             return Response(serializer.data, status=status.HTTP_200_OK)


# class GetVideoCallByBookingView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request):
#         booking_id = request.query_params.get('booking_id')

#         if not booking_id:
#             return Response(
#                 {'error': 'booking_id query parameter is required'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             # Validate booking time if booking exists
#             try:
#                 booking = Booking.objects.get(id=booking_id)
#                 time_validation = validate_booking_time(booking)
#                 if time_validation:
#                     return time_validation
#             except Booking.DoesNotExist:
#                 pass  # No booking, proceed to check for video call

#             # Get the newest video call for this booking
#             video_call = VideoCall.objects.filter(
#                 booking_id=booking_id
#             ).order_by('-created_at').first()

#             if not video_call:
#                 return Response(
#                     {'error': 'No video call found for this booking'},
#                     status=status.HTTP_404_NOT_FOUND
#                 )

#             serializer = VideoCallSerializer(video_call)
#             return Response(serializer.data)
#         except Exception as e:
#             return Response(
#                 {'error': f'Error retrieving video call: {str(e)}'},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )


# class JoinVideoCallView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request, call_id):
#         try:
#             video_call = VideoCall.objects.get(id=call_id)
#         except VideoCall.DoesNotExist:
#             return Response(
#                 {'error': 'Video call not found'},
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         # Validate booking time if video call has a booking
#         if video_call.booking:
#             time_validation = validate_booking_time(video_call.booking)
#             if time_validation:
#                 return time_validation

#         # Skip authorization check for testing - allow any user to join
#         # In production, uncomment the following:
#         # if video_call.user != request.user and video_call.astrologer.user != request.user:
#         #     return Response(
#         #         {'error': 'Not authorized to join this call'},
#         #         status=status.HTTP_403_FORBIDDEN
#         #     )

#         # Update status to ringing if initiated
#         if video_call.status == 'initiated':
#             video_call.status = 'ringing'
#             video_call.save()

#         serializer = VideoCallSerializer(video_call)
#         return Response(serializer.data)


# class UpdateCallStatusView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, call_id):
#         try:
#             video_call = VideoCall.objects.get(id=call_id)
#         except VideoCall.DoesNotExist:
#             return Response(
#                 {'error': 'Video call not found'},
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         new_status = request.data.get('status')

#         if new_status not in ['connected', 'ended', 'rejected', 'failed']:
#             return Response(
#                 {'error': 'Invalid status'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         video_call.status = new_status

#         if new_status == 'connected' and not video_call.started_at:
#             video_call.started_at = timezone.now()
#         elif new_status == 'ended' and video_call.started_at:
#             video_call.ended_at = timezone.now()
#             if video_call.started_at:
#                 duration = video_call.ended_at - video_call.started_at
#                 video_call.duration_seconds = int(duration.total_seconds())

#         video_call.save()

#         serializer = VideoCallSerializer(video_call)
#         return Response(serializer.data)


# class VideoCallViewSet(viewsets.ModelViewSet):
#     queryset = VideoCall.objects.select_related('astrologer', 'user', 'booking').all()
#     serializer_class = VideoCallSerializer
#     filter_backends = [DjangoFilterBackend]
#     filterset_fields = ['status', 'astrologer', 'user', 'booking']
#     ordering = ['-created_at']
#     permission_classes = [IsAdminUser]

#     @action(detail=False, methods=['get'])
#     def active_calls(self, request):
#         active_calls = self.queryset.filter(status__in=['initiated', 'ringing', 'connected'])
#         serializer = self.get_serializer(active_calls, many=True)
#         return Response(serializer.data)



# def admin_page(request):
#     return render(request, 'admin.html')






from rest_framework import viewsets, filters, status
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.shortcuts import render
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny, BasePermission
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from datetime import timedelta, date
from decouple import config
import logging
import uuid
import hmac
import hashlib
import base64
import json
from django.conf import settings
from .models import (
    CustomUser, Language, ConsultationTopic,
    Astrologer, AstrologerAvailability, TimeSlot, Booking, BookingHistory, VideoCall
)
from .serializers import (
    UserSerializer, UserRegistrationSerializer, LanguageSerializer,
    ConsultationTopicSerializer, AstrologerSerializer,
    AstrologerAvailabilitySerializer, TimeSlotSerializer, BookingSerializer,
    BookingCreateSerializer, BookingSummarySerializer,
    BookingHistorySerializer, VideoCallSerializer, VideoCallCreateSerializer
)
try:
    from .serializers import BookingNotificationDataSerializer
except ImportError:
    BookingNotificationDataSerializer = None

try:
    from .whatsapp_service import (
        send_booking_confirmation_whatsapp,
        send_day_before_reminders,
        send_unpaid_booking_created_whatsapp,
        send_whatsapp_message,
    )
except ImportError:
    def send_booking_confirmation_whatsapp(*args, **kwargs):
        return None

    def send_day_before_reminders(*args, **kwargs):
        return {'sent': 0, 'failed': 0, 'skipped': 0}

    def send_unpaid_booking_created_whatsapp(*args, **kwargs):
        return None

    def send_whatsapp_message(*args, **kwargs):
        return None

logger = logging.getLogger(__name__)


# ============================================================
# Authentication Views
# ============================================================

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')

        if not email or not password:
            return Response(
                {'error': 'Email and password are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response(
                {'error': 'Invalid credentials.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if user.check_password(password):
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)

        return Response(
            {'error': 'Invalid credentials.'},
            status=status.HTTP_401_UNAUTHORIZED
        )





class CheckAstrologerView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')

        if not email:
            return Response(
                {'error': 'Email is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Check if email belongs to an astrologer
            astrologer = Astrologer.objects.get(user__email=email)
            return Response({
                'message': 'Astrologer found',
                'astrologer_id': str(astrologer.id),
                'astrologer_name': astrologer.name
            }, status=status.HTTP_200_OK)
        except Astrologer.DoesNotExist:
            # Check if user exists but doesn't have astrologer profile
            try:
                user = CustomUser.objects.get(email=email)
                return Response(
                    {'error': 'User exists but is not registered as an astrologer. Please contact admin to link your account.'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            except CustomUser.DoesNotExist:
                return Response(
                    {'error': 'No account found with this email. Please register first.'},
                    status=status.HTTP_401_UNAUTHORIZED
                )


class UserProfileView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id parameter is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = UserSerializer(user)
        return Response(serializer.data)


# ============================================================
# Language ViewSet
# ============================================================

from rest_framework.pagination import PageNumberPagination


class AstrologerListPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 200


class LanguageViewSet(viewsets.ModelViewSet):
    queryset = Language.objects.all().order_by('name')
    serializer_class = LanguageSerializer
    pagination_class = AstrologerListPagination
    ordering = ['name']
    authentication_classes = []
    permission_classes = [AllowAny]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ('GET', 'HEAD'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    def destroy(self, request, *args, **kwargs):
        from django.db.models.deletion import ProtectedError

        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'error': 'Cannot delete this language because existing bookings use it.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


# ============================================================
# Consultation Topic ViewSet
# ============================================================

class ConsultationTopicViewSet(viewsets.ModelViewSet):
    queryset = ConsultationTopic.objects.all()
    serializer_class = ConsultationTopicSerializer
    ordering = ['name']
    permission_classes = [AllowAny]


# ============================================================
# Astrologer ViewSet
# ============================================================

class AstrologerViewSet(viewsets.ModelViewSet):
    queryset = Astrologer.objects.select_related('user').prefetch_related('languages').all()
    serializer_class = AstrologerSerializer
    pagination_class = AstrologerListPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    authentication_classes = []
    permission_classes = [AllowAny]
    search_fields = ['name', 'bio']
    ordering_fields = ['id', 'created_at', 'rating', 'total_reviews', 'experience_years', 'price_per_minute']
    ordering = ['-rating', '-total_reviews', '-id']

    def get_queryset(self):
        from django.db.models import Q

        qs = Astrologer.objects.select_related('user').prefetch_related('languages').all()
        params = self.request.query_params

        is_avail = params.get('is_available')
        if is_avail is not None and is_avail != '':
            if str(is_avail).lower() in ('true', '1', 'yes'):
                qs = qs.filter(is_available=True)
            elif str(is_avail).lower() in ('false', '0', 'no'):
                qs = qs.filter(is_available=False)

        ctype = params.get('consultation_type') or params.get('consultation_types')
        if ctype in ('speak_now', 'book_call'):
            qs = qs.filter(Q(consultation_types=ctype) | Q(consultation_types='both'))
        elif ctype == 'both':
            qs = qs.filter(consultation_types='both')

        lang = params.get('language') or params.get('languages')
        if lang:
            if str(lang).isdigit():
                qs = qs.filter(languages__id=int(lang)).distinct()
            else:
                qs = qs.filter(Q(languages__code__iexact=lang) | Q(languages__name__iexact=lang)).distinct()

        return qs

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ('GET', 'HEAD'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # serializer = AstrologerDetailSerializer(instance)
        serializer = AstrologerSerializer(instance)

        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        astrologer = self.get_object()
        availabilities = astrologer.availabilities.filter(is_available=True)
        serializer = AstrologerAvailabilitySerializer(availabilities, many=True)
        return Response(serializer.data)


# ============================================================
# Time Slot ViewSet
# ============================================================

# class TimeSlotViewSet(viewsets.ReadOnlyModelViewSet):
#     queryset = TimeSlot.objects.select_related('astrologer').all()
#     serializer_class = TimeSlotSerializer
#     filter_backends = [DjangoFilterBackend]
#     filterset_fields = ['astrologer', 'date', 'period', 'is_booked']
#     ordering = ['date', 'time']

#     @action(detail=False, methods=['get'])
#     def available_dates(self, request):
#         astrologer_id = request.query_params.get('astrologer')
#         if not astrologer_id:
#             return Response(
#                 {'error': 'Astrologer ID is required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         slots = TimeSlot.objects.filter(
#             astrologer_id=astrologer_id,
#             is_booked=False,
#             date__gte=timezone.now().date()
#         ).values_list('date', flat=True).distinct()

#         dates = []
#         for slot_date in slots[:7]:
#             if slot_date == timezone.now().date():
#                 dates.append({'value': slot_date, 'label': 'Today'})
#             elif slot_date == timezone.now().date() + timedelta(days=1):
#                 dates.append({'value': slot_date, 'label': 'Tomorrow'})
#             else:
#                 dates.append({'value': slot_date, 'label': slot_date.strftime('%A')})

#         return Response(dates)

#     @action(detail=False, methods=['get'])
#     def available_slots(self, request):
#         astrologer_id = request.query_params.get('astrologer')
#         slot_date = request.query_params.get('date')

#         if not astrologer_id or not slot_date:
#             return Response(
#                 {'error': 'Astrologer ID and date are required.'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         slots = TimeSlot.objects.filter(
#             astrologer_id=astrologer_id,
#             date=slot_date,
#             is_booked=False
#         ).order_by('time')

#         serializer = TimeSlotSerializer(slots, many=True)
#         return Response(serializer.data)

class TimeSlotListPagination(PageNumberPagination):
    page_size = 500
    page_size_query_param = 'page_size'
    max_page_size = 2000


class TimeSlotViewSet(viewsets.ModelViewSet):
    queryset = TimeSlot.objects.select_related('astrologer').all()
    serializer_class = TimeSlotSerializer
    pagination_class = TimeSlotListPagination
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['astrologer', 'date', 'period']
    permission_classes = [AllowAny]

    def get_queryset(self):
        from django.db.models import Case, Exists, IntegerField, OuterRef, Q, Value, When

        qs = TimeSlot.objects.select_related('astrologer').all()
        params = self.request.query_params

        is_booked_param = params.get('is_booked')
        if is_booked_param is not None and is_booked_param != '':
            active_bookings = Booking.objects.filter(
                time_slot=OuterRef('pk')
            ).exclude(status__in=['cancelled', 'payment_failed'])
            qs = qs.annotate(_has_active_booking=Exists(active_bookings))
            val = str(is_booked_param).lower()
            if val in ('false', '0', 'no'):
                qs = qs.filter(is_booked=False, _has_active_booking=False)
            elif val in ('true', '1', 'yes'):
                qs = qs.filter(Q(is_booked=True) | Q(_has_active_booking=True))

        ord_param = params.get('ordering', '')
        if ord_param in ('date', '-date', 'time', '-time', 'id', '-id'):
            return qs.order_by(ord_param, 'time')

        today = timezone.localdate()
        if params.get('astrologer') and not params.get('date'):
            return qs.annotate(
                _is_past=Case(
                    When(date__lt=today, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            ).order_by('_is_past', 'date', 'time')

        return qs.order_by('date', 'time')

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ('GET', 'HEAD'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    def destroy(self, request, *args, **kwargs):
        from django.db.models.deletion import ProtectedError

        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'error': 'Cannot delete this time slot because existing bookings use it.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'])
    def available_dates(self, request):
        from django.db.models import Exists, OuterRef

        astrologer_id = request.query_params.get('astrologer')
        if not astrologer_id:
            return Response(
                {'error': 'Astrologer ID is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.localdate()
        active_bookings = Booking.objects.filter(
            time_slot=OuterRef('pk')
        ).exclude(status__in=['cancelled', 'payment_failed'])

        slot_dates = (
            TimeSlot.objects.annotate(_has_active_booking=Exists(active_bookings))
            .filter(
                astrologer_id=astrologer_id,
                is_booked=False,
                _has_active_booking=False,
                date__gte=today,
            )
            .order_by('date')
            .values_list('date', flat=True)
            .distinct()
        )

        dates = []
        for slot_date in slot_dates[:30]:
            if slot_date == today:
                label = 'Today'
            elif slot_date == today + timedelta(days=1):
                label = 'Tomorrow'
            elif (slot_date - today).days < 7:
                label = slot_date.strftime('%A')
            else:
                label = slot_date.strftime('%a, %d %b')
            dates.append({'value': slot_date, 'label': label})

        return Response(dates)

    @action(detail=False, methods=['get'])
    def available_slots(self, request):
        from django.db.models import Exists, OuterRef

        astrologer_id = request.query_params.get('astrologer')
        slot_date = request.query_params.get('date')

        if not astrologer_id or not slot_date:
            return Response(
                {'error': 'Astrologer ID and date are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        active_bookings = Booking.objects.filter(
            time_slot=OuterRef('pk')
        ).exclude(status__in=['cancelled', 'payment_failed'])

        slots = (
            TimeSlot.objects.select_related('astrologer')
            .annotate(_has_active_booking=Exists(active_bookings))
            .filter(
                astrologer_id=astrologer_id,
                date=slot_date,
                is_booked=False,
                _has_active_booking=False,
            )
            .order_by('time')
        )

        period = request.query_params.get('period')
        if period:
            slots = slots.filter(period=period)

        serializer = TimeSlotSerializer(slots, many=True)
        return Response(serializer.data)

# ============================================================
# Booking ViewSet
# ============================================================

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related(
        'user', 'astrologer', 'language', 'topic', 'time_slot'
    ).prefetch_related('history', 'video_calls').all()
    serializer_class = BookingSerializer
    pagination_class = AstrologerListPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['user', 'astrologer', 'status', 'consultation_type']
    ordering_fields = ['created_at', 'date']
    ordering = ['-created_at']

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ('GET', 'HEAD'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    def get_permissions(self):
        if self.action in ['create', 'my_bookings']:
            return [AllowAny()]
        elif self.action in ['update', 'partial_update', 'destroy', 'cancel']:
            return [AllowAny()]
        return [AllowAny()]

    def get_serializer_class(self):
        if self.action == 'create':
            return BookingCreateSerializer
        elif self.action == 'summary':
            return BookingSummarySerializer
        return BookingSerializer

    def perform_create(self, serializer):
        booking = serializer.save()
        if getattr(settings, 'BOOKING_WITHOUT_PAYMENT', False):
            BookingHistory.objects.create(
                booking=booking,
                status=booking.status,
                notes='Booking created without payment (temporary test mode)',
                changed_by=booking.user,
            )
            try:
                send_unpaid_booking_created_whatsapp(booking)
            except Exception:
                logger.exception(
                    'Unexpected error sending unpaid WhatsApp notice for booking %s',
                    booking.id,
                )

    @action(detail=False, methods=['get'])
    def my_bookings(self, request):
        user_id = request.query_params.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id parameter is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        bookings = self.queryset.filter(user_id=user_id)
        serializer = self.get_serializer(bookings, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        booking = self.get_object()
        if booking.user != request.user:
            return Response(
                {'error': 'You do not have permission to view this booking.'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = BookingSummarySerializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def initiate_payment(self, request, pk=None):
        booking = self.get_object()

        if booking.status not in ('pending', 'payment_failed'):
            return Response(
                {'error': 'Booking is not in pending state.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        key_id = (
            config('RAZORPAY_KEY_ID', default='').strip()
            or getattr(settings, 'RAZORPAY_KEY_ID', '')
        )
        key_secret = (
            config('RAZORPAY_KEY_SECRET', default='').strip()
            or getattr(settings, 'RAZORPAY_KEY_SECRET', '')
        )

        if key_id and key_secret:
            try:
                order_data = _create_razorpay_order_for_booking(booking, key_id, key_secret)
            except Exception as exc:
                logger.error(
                    'Razorpay order creation failed for booking %s (%s).',
                    booking.id,
                    type(exc).__name__,
                )
                return Response(
                    {'error': 'Failed to create Razorpay payment order.'},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            order_id = order_data.get('id', '')
            booking.payment_id = order_id
            if booking.status == 'payment_failed':
                booking.status = 'pending'
            booking.save(update_fields=['payment_id', 'status', 'updated_at'])

            return Response({
                'id': order_id,
                'order_id': order_id,
                'payment_id': order_id,
                'key_id': key_id,
                'amount': booking.amount,
                'amount_paise': order_data.get('amount'),
                'currency': order_data.get('currency', 'INR'),
                'booking_id': str(booking.id),
                'booking_reference': booking.booking_reference,
                'message': 'Razorpay order created successfully',
            })

        payment_id = f"PAY_{booking.booking_reference}"
        booking.payment_id = payment_id
        booking.save(update_fields=['payment_id', 'updated_at'])

        return Response({
            'payment_id': payment_id,
            'amount': booking.amount,
            'message': 'Payment initiated successfully'
        })

    @action(detail=True, methods=['post'])
    def confirm_payment(self, request, pk=None):
        booking = self.get_object()

        if booking.status != 'pending':
            return Response(
                {'error': 'Booking is not in pending state.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mark time slot as booked
        booking.time_slot.is_booked = True
        booking.time_slot.save()

        # Update booking status
        booking.status = 'confirmed'
        booking.payment_completed_at = timezone.now()
        booking.save()

        # Create booking history entry
        BookingHistory.objects.create(
            booking=booking,
            status='confirmed',
            notes='Payment completed successfully',
            changed_by=booking.user
        )

        try:
            send_booking_confirmation_email(booking)
        except Exception:
            logger.exception(
                'Unexpected error sending email confirmation for booking %s',
                booking.id,
            )

        try:
            send_booking_confirmation_whatsapp(booking)
        except Exception:
            logger.exception(
                'Unexpected error sending WhatsApp confirmation for booking %s',
                booking.id,
            )

        serializer = BookingSerializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], authentication_classes=[], permission_classes=[AllowAny])
    def confirm(self, request, pk=None):
        booking = self.get_object()
        if booking.status in ('cancelled', 'completed'):
            return Response(
                {'error': f'Cannot confirm a {booking.status} booking.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if booking.status != 'confirmed':
            booking.status = 'confirmed'
            booking.save(update_fields=['status', 'updated_at'])
            if booking.time_slot and not booking.time_slot.is_booked:
                booking.time_slot.is_booked = True
                booking.time_slot.save(update_fields=['is_booked'])
            BookingHistory.objects.create(
                booking=booking,
                status='confirmed',
                notes='Booking confirmed by astrologer',
                changed_by=booking.user,
            )
        serializer = BookingSerializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        booking = self.get_object()

        if booking.status in ['completed', 'cancelled']:
            return Response(
                {'error': 'Cannot cancel a completed or already cancelled booking.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Update booking status first
        booking.status = 'cancelled'
        booking.save()

        # Release the time slot only if no other active booking holds it
        if booking.time_slot:
            other_active = Booking.objects.filter(
                time_slot=booking.time_slot
            ).exclude(status__in=['cancelled', 'payment_failed']).exists()
            if not other_active and booking.time_slot.is_booked:
                booking.time_slot.is_booked = False
                booking.time_slot.save(update_fields=['is_booked'])

        # Create booking history entry
        BookingHistory.objects.create(
            booking=booking,
            status='cancelled',
            notes='Booking cancelled by user',
            changed_by=booking.user
        )

        serializer = BookingSerializer(booking)
        return Response(serializer.data)


# ============================================================
# Booking History ViewSet
# ============================================================

class BookingHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BookingHistory.objects.select_related('booking', 'changed_by').all()
    serializer_class = BookingHistorySerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['booking']
    ordering = ['-changed_at']
    permission_classes = [AllowAny]


def _post_razorpay_order_request(url, payload_bytes, auth_header):
    import urllib.request

    req = urllib.request.Request(
        url,
        data=payload_bytes,
        headers={
            'Authorization': auth_header,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        },
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, resp.read().decode('utf-8')


def _create_razorpay_order_for_booking(booking, key_id, key_secret):
    from decimal import Decimal, ROUND_HALF_UP

    amount_paise = int(
        (Decimal(str(booking.amount)) * Decimal('100')).quantize(
            Decimal('1'), rounding=ROUND_HALF_UP
        )
    )
    if amount_paise <= 0:
        raise ValueError('Booking amount must be greater than zero.')

    payload = {
        'amount': amount_paise,
        'currency': 'INR',
        'receipt': str(booking.booking_reference)[:40],
        'notes': {
            'booking_id': str(booking.id),
            'booking_reference': str(booking.booking_reference),
        },
    }
    raw_auth = f"{key_id}:{key_secret}".encode('utf-8')
    auth_header = f"Basic {base64.b64encode(raw_auth).decode('ascii')}"
    status_code, raw_body = _post_razorpay_order_request(
        'https://api.razorpay.com/v1/orders',
        json.dumps(payload).encode('utf-8'),
        auth_header,
    )
    if status_code not in (200, 201):
        raise RuntimeError(f'Unexpected Razorpay status {status_code}')
    data = json.loads(raw_body)
    if not data.get('id'):
        raise RuntimeError('Missing Razorpay order id')
    return data


def send_booking_confirmation_email(booking):
    from django.core.mail import EmailMultiAlternatives
    from django.utils.html import escape

    customer = getattr(booking, 'user', None)
    customer_email = (getattr(customer, 'email', '') or '').strip()
    if not customer_email or '@' not in customer_email:
        return {'sent': False, 'skipped': True, 'reason': 'missing_customer_email'}

    if BookingHistory.objects.filter(booking=booking, status='email_confirmed').exists():
        return {'sent': False, 'skipped': True, 'reason': 'already_sent'}

    backend = getattr(settings, 'EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
    smtp_user = (
        config('EMAIL_HOST_USER', default='').strip()
        or getattr(settings, 'EMAIL_HOST_USER', '').strip()
    )
    smtp_pass = (
        config('EMAIL_HOST_PASSWORD', default='').strip()
        or getattr(settings, 'EMAIL_HOST_PASSWORD', '').strip()
    )
    if backend == 'django.core.mail.backends.smtp.EmailBackend' and (not smtp_user or not smtp_pass):
        logger.warning(
            'Confirmation email skipped for booking %s: EMAIL_HOST_USER / EMAIL_HOST_PASSWORD not configured.',
            booking.id,
        )
        return {'sent': False, 'skipped': True, 'reason': 'smtp_not_configured'}

    customer_name = (
        f"{getattr(customer, 'first_name', '') or ''} {getattr(customer, 'last_name', '') or ''}".strip()
        or customer_email
    )
    astrologer_name = getattr(getattr(booking, 'astrologer', None), 'name', '') or 'Astrologer'
    consultation_label = 'Book a Call' if booking.consultation_type == 'book_call' else 'Speak Now'

    if getattr(booking, 'time_slot', None):
        slot_date_str = booking.time_slot.date.strftime('%d %b %Y')
        slot_time_str = booking.time_slot.time.strftime('%I:%M %p')
        schedule_text = f"{slot_date_str} at {slot_time_str}"
    else:
        schedule_text = 'Immediate Consultation (Speak Now)'

    language_name = getattr(getattr(booking, 'language', None), 'name', '') or '-'
    topic_name = getattr(getattr(booking, 'topic', None), 'name', '') or '-'
    payment_ref = booking.payment_id or '-'
    raw_from = str(config('DEFAULT_FROM_EMAIL', default='') or '').strip()
    from_email = (
        raw_from if '@' in raw_from
        else (f"Punyam <{smtp_user}>" if '@' in smtp_user else getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@punyam.store'))
    )

    subject = f"Booking Confirmed - Punyam ({booking.booking_reference})"
    text_body = (
        f"Dear {customer_name},\n\n"
        f"Thank you! Your payment was successful and your consultation with Punyam is confirmed.\n\n"
        f"Booking Details:\n"
        f"- Booking Reference: {booking.booking_reference}\n"
        f"- Astrologer: {astrologer_name}\n"
        f"- Consultation Type: {consultation_label}\n"
        f"- Date & Time: {schedule_text}\n"
        f"- Duration: {booking.duration_minutes} minutes\n"
        f"- Language: {language_name}\n"
        f"- Topic: {topic_name}\n"
        f"- Amount Paid: Rs. {booking.amount}\n"
        f"- Payment ID: {payment_ref}\n\n"
        f"You can view and join your consultation at: https://punyam.store\n\n"
        f"Warm regards,\n"
        f"Team Punyam"
    )

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 560px; margin: 0 auto; border: 1px solid #e5e7eb; border-radius: 12px; overflow: hidden;">
        <div style="background: #4f46e5; color: #ffffff; padding: 20px 24px;">
            <h2 style="margin: 0; font-size: 20px;">Punyam — Booking Confirmed</h2>
            <p style="margin: 6px 0 0; font-size: 13px; opacity: 0.9;">Payment received successfully</p>
        </div>
        <div style="padding: 24px; color: #1f2937; line-height: 1.6;">
            <p style="margin-top: 0;">Dear <strong>{escape(customer_name)}</strong>,</p>
            <p>Your payment has been completed and your consultation booking is confirmed. Here are your booking details:</p>
            <table style="width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px;">
                <tr><td style="padding: 8px 0; color: #6b7280;">Booking Reference</td><td style="padding: 8px 0; font-weight: 600;">{escape(str(booking.booking_reference))}</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Astrologer</td><td style="padding: 8px 0; font-weight: 600;">{escape(astrologer_name)}</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Consultation Type</td><td style="padding: 8px 0;">{escape(consultation_label)}</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Schedule</td><td style="padding: 8px 0; font-weight: 600;">{escape(schedule_text)}</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Duration</td><td style="padding: 8px 0;">{escape(str(booking.duration_minutes))} minutes</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Language / Topic</td><td style="padding: 8px 0;">{escape(language_name)} / {escape(topic_name)}</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Amount Paid</td><td style="padding: 8px 0; font-weight: 600; color: #16a34a;">&#8377;{escape(str(booking.amount))}</td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Payment ID</td><td style="padding: 8px 0;">{escape(str(payment_ref))}</td></tr>
            </table>
            <p style="margin: 20px 0 0;">
                <a href="https://punyam.store" style="display: inline-block; background: #4f46e5; color: #ffffff; text-decoration: none; padding: 10px 20px; border-radius: 8px; font-weight: 600; font-size: 14px;">Open Punyam</a>
            </p>
            <p style="margin: 20px 0 0; font-size: 13px; color: #6b7280;">Warm regards,<br>Team Punyam</p>
        </div>
    </div>
    """

    from django.core.mail import get_connection

    raw_host = str(config('EMAIL_HOST', default='') or '').strip()
    email_host = raw_host if '.' in raw_host else getattr(settings, 'EMAIL_HOST', 'smtp.gmail.com')
    raw_port = str(config('EMAIL_PORT', default='') or '').strip()
    email_port = int(raw_port) if raw_port.isdigit() else getattr(settings, 'EMAIL_PORT', 587)
    use_tls = str(config('EMAIL_USE_TLS', default=str(getattr(settings, 'EMAIL_USE_TLS', True)))).lower() in ('true', '1', 'yes')
    use_ssl = str(config('EMAIL_USE_SSL', default=str(getattr(settings, 'EMAIL_USE_SSL', False)))).lower() in ('true', '1', 'yes')

    conn_kwargs = {'fail_silently': False}
    if backend == 'django.core.mail.backends.smtp.EmailBackend':
        conn_kwargs.update({
            'host': email_host,
            'port': email_port,
            'username': smtp_user,
            'password': smtp_pass,
            'use_tls': use_tls,
            'use_ssl': use_ssl,
            'timeout': getattr(settings, 'EMAIL_TIMEOUT', 10),
        })
    connection = get_connection(backend=backend, **conn_kwargs)

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=from_email,
        to=[customer_email],
        connection=connection,
    )
    msg.attach_alternative(html_body, 'text/html')
    msg.send(fail_silently=False)

    BookingHistory.objects.create(
        booking=booking,
        status='email_confirmed',
        notes=f'Confirmation email sent to {customer_email}',
        changed_by=customer,
    )
    return {'sent': True, 'to': customer_email}


def _confirm_paid_booking(booking, payment_id, notes, changed_by=None):
    was_confirmed = booking.status == 'confirmed'
    if not was_confirmed:
        booking.status = 'confirmed'
        if payment_id:
            booking.payment_id = payment_id
        booking.payment_completed_at = timezone.now()
        booking.save()

        if booking.time_slot and not booking.time_slot.is_booked:
            booking.time_slot.is_booked = True
            booking.time_slot.save(update_fields=['is_booked'])

        BookingHistory.objects.create(
            booking=booking,
            status='confirmed',
            notes=notes,
            changed_by=changed_by,
        )

        try:
            send_booking_confirmation_email(booking)
        except Exception:
            logger.exception(
                'Unexpected error sending email confirmation for booking %s',
                booking.id,
            )

        try:
            send_booking_confirmation_whatsapp(booking)
        except Exception:
            logger.exception(
                'Unexpected error sending WhatsApp confirmation for booking %s',
                booking.id,
            )


class CreateRazorpayOrderView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, booking_id=None):
        target_booking_id = booking_id or request.data.get('booking_id')
        if not target_booking_id:
            return Response(
                {'error': 'booking_id is required'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            booking = Booking.objects.select_related('user', 'astrologer', 'time_slot').get(
                id=target_booking_id
            )
        except (Booking.DoesNotExist, ValueError):
            return Response(
                {'error': 'Booking not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if booking.status == 'confirmed':
            return Response(
                {'error': 'Booking is already paid and confirmed'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if booking.status in ('cancelled', 'completed'):
            return Response(
                {'error': f'Cannot create payment order for {booking.status} booking'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        key_id = (
            config('RAZORPAY_KEY_ID', default='').strip()
            or getattr(settings, 'RAZORPAY_KEY_ID', '')
        )
        key_secret = (
            config('RAZORPAY_KEY_SECRET', default='').strip()
            or getattr(settings, 'RAZORPAY_KEY_SECRET', '')
        )
        if not key_id or not key_secret:
            return Response(
                {'error': 'Razorpay credentials not configured'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            order_data = _create_razorpay_order_for_booking(booking, key_id, key_secret)
        except Exception as exc:
            logger.error(
                'Razorpay order creation failed for booking %s (%s).',
                booking.id,
                type(exc).__name__,
            )
            return Response(
                {'error': 'Failed to create Razorpay order'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        order_id = order_data['id']
        if booking.status == 'payment_failed':
            booking.status = 'pending'
        booking.payment_id = order_id
        booking.save(update_fields=['payment_id', 'status', 'updated_at'])

        return Response(
            {
                'id': order_id,
                'order_id': order_id,
                'amount': order_data.get('amount'),
                'currency': order_data.get('currency', 'INR'),
                'key_id': key_id,
                'booking_id': str(booking.id),
                'booking_reference': booking.booking_reference,
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        try:
            booking = Booking.objects.get(id=booking_id)
        except Booking.DoesNotExist:
            return Response(
                {'error': 'Booking not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Verify user owns this booking
        if booking.user != request.user:
            return Response(
                {'error': 'Not authorized to verify this booking'},
                status=status.HTTP_403_FORBIDDEN
            )

        razorpay_order_id = request.data.get('razorpay_order_id')
        razorpay_payment_id = request.data.get('razorpay_payment_id')
        razorpay_signature = request.data.get('razorpay_signature')

        if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
            return Response(
                {'error': 'razorpay_order_id, razorpay_payment_id, and razorpay_signature are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get Razorpay key secret from config / settings
        razorpay_key_secret = (
            config('RAZORPAY_KEY_SECRET', default='').strip()
            or getattr(settings, 'RAZORPAY_KEY_SECRET', '')
        )

        if not razorpay_key_secret:
            return Response(
                {'error': 'Razorpay key secret not configured'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Generate expected signature
        expected_signature = hmac.new(
            razorpay_key_secret.encode('utf-8'),
            f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Constant-time comparison to prevent timing attacks
        if not hmac.compare_digest(expected_signature, razorpay_signature):
            return Response(
                {'error': 'Invalid payment signature'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if booking.status in ('pending', 'payment_failed'):
            _confirm_paid_booking(
                booking,
                payment_id=razorpay_payment_id,
                notes='Payment verified successfully',
                changed_by=request.user,
            )

        serializer = BookingSerializer(booking)
        return Response(serializer.data)


class RazorpayWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    http_method_names = ['post', 'options']

    def _find_booking(self, payment_entity, order_entity):
        notes = {}
        if isinstance(order_entity, dict) and isinstance(order_entity.get('notes'), dict):
            notes.update(order_entity['notes'])
        if isinstance(payment_entity, dict) and isinstance(payment_entity.get('notes'), dict):
            notes.update(payment_entity['notes'])

        booking_id = notes.get('booking_id')
        if booking_id:
            try:
                return Booking.objects.select_related('user', 'astrologer', 'time_slot').get(
                    id=booking_id
                )
            except (Booking.DoesNotExist, ValueError):
                pass

        ref = notes.get('booking_reference') or (
            order_entity.get('receipt') if isinstance(order_entity, dict) else None
        )
        if ref:
            found = Booking.objects.select_related('user', 'astrologer', 'time_slot').filter(
                booking_reference=ref
            ).first()
            if found:
                return found

        order_id = (
            (payment_entity.get('order_id') if isinstance(payment_entity, dict) else None)
            or (order_entity.get('id') if isinstance(order_entity, dict) else None)
        )
        if order_id:
            return Booking.objects.select_related('user', 'astrologer', 'time_slot').filter(
                payment_id=order_id
            ).first()

        return None

    def post(self, request):
        webhook_secret = (
            config('RAZORPAY_WEBHOOK_SECRET', default='').strip()
            or getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', '')
        )
        if not webhook_secret:
            logger.error('RAZORPAY_WEBHOOK_SECRET is not configured.')
            return Response(
                {'error': 'Webhook secret not configured'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        signature = (
            request.META.get('HTTP_X_RAZORPAY_SIGNATURE')
            or request.headers.get('X-Razorpay-Signature')
            or ''
        ).strip()
        if not signature:
            return Response(
                {'error': 'Missing X-Razorpay-Signature header'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_body = request.body or b''
        expected_sig = hmac.new(
            webhook_secret.encode('utf-8'),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, signature):
            return Response(
                {'error': 'Invalid webhook signature'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            event_data = json.loads(raw_body.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return Response(
                {'error': 'Invalid JSON payload'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_type = event_data.get('event', '')
        payload = event_data.get('payload') or {}
        payment_entity = (payload.get('payment') or {}).get('entity') or {}
        order_entity = (payload.get('order') or {}).get('entity') or {}

        booking = self._find_booking(payment_entity, order_entity)
        if not booking:
            return Response({'status': 'ignored', 'reason': 'booking_not_found'}, status=status.HTTP_200_OK)

        payment_id = payment_entity.get('id') or order_entity.get('id') or booking.payment_id

        if event_type in ('payment.captured', 'order.paid'):
            if booking.status in ('pending', 'payment_failed'):
                _confirm_paid_booking(
                    booking,
                    payment_id=payment_id,
                    notes=f'Payment confirmed via Razorpay webhook ({event_type})',
                    changed_by=booking.user,
                )
            return Response({'status': 'ok', 'booking_id': str(booking.id)}, status=status.HTTP_200_OK)

        if event_type == 'payment.failed':
            if booking.status == 'pending':
                booking.status = 'payment_failed'
                if payment_id:
                    booking.payment_id = payment_id
                booking.save(update_fields=['status', 'payment_id', 'updated_at'])
                if booking.time_slot:
                    other_active = Booking.objects.filter(
                        time_slot=booking.time_slot
                    ).exclude(status__in=['cancelled', 'payment_failed']).exists()
                    if not other_active and booking.time_slot.is_booked:
                        booking.time_slot.is_booked = False
                        booking.time_slot.save(update_fields=['is_booked'])
                BookingHistory.objects.create(
                    booking=booking,
                    status='payment_failed',
                    notes='Payment failed via Razorpay webhook',
                    changed_by=booking.user,
                )
            return Response({'status': 'ok', 'booking_id': str(booking.id)}, status=status.HTTP_200_OK)

        return Response({'status': 'ignored', 'event': event_type}, status=status.HTTP_200_OK)


# ============================================================
# Internal Booking Notification API
# ============================================================

class BookingNotificationAPIKeyAuthentication(BaseAuthentication):
    keyword = 'Bearer'

    def authenticate(self, request):
        expected_key = getattr(settings, 'BOOKING_NOTIFICATION_API_KEY', '')
        if not isinstance(expected_key, str) or not expected_key.strip():
            logger.error('BOOKING_NOTIFICATION_API_KEY is not configured.')
            raise AuthenticationFailed('Authentication credentials are not valid.')

        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header:
            raise AuthenticationFailed('Authentication credentials were not provided.')

        parts = auth_header.split(' ')
        if len(parts) != 2 or parts[0] != self.keyword or not parts[1]:
            raise AuthenticationFailed('Invalid authorization header.')

        provided_key = parts[1]
        if not hmac.compare_digest(
            provided_key.encode('utf-8'),
            expected_key.encode('utf-8'),
        ):
            raise AuthenticationFailed('Authentication credentials are not valid.')

        return (None, 'booking_notification_api_key')

    def authenticate_header(self, request):
        return self.keyword


class HasValidBookingNotificationAPIKey(BasePermission):
    def has_permission(self, request, view):
        return request.auth == 'booking_notification_api_key'


class InternalBookingNotificationDataView(APIView):
    authentication_classes = [BookingNotificationAPIKeyAuthentication]
    permission_classes = [HasValidBookingNotificationAPIKey]
    http_method_names = ['get', 'head', 'options']

    def get(self, request, booking_id):
        try:
            booking = Booking.objects.select_related(
                'user', 'astrologer', 'language', 'topic', 'time_slot'
            ).get(id=booking_id)
        except Booking.DoesNotExist:
            return Response(
                {'error': 'Booking not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = BookingNotificationDataSerializer(booking)
        return Response(serializer.data, status=status.HTTP_200_OK)


DEFAULT_WHATSAPP_TEST_MESSAGE = (
    'Hello World! This message was sent from the Punyam Django backend '
    'using WhatsApp Cloud API.'
)


class WhatsAppTestMessageView(APIView):
    """
    Temporary admin-protected endpoint to test Meta WhatsApp Cloud API delivery.
    Uses existing Django authentication (Session / Basic) and requires staff/admin access.
    """
    permission_classes = [IsAdminUser]
    http_method_names = ['post', 'options']

    def post(self, request):
        recipient = request.data.get('to')
        if recipient is None:
            recipient = request.data.get('phone_number')

        if 'message' in request.data and request.data.get('message') is not None:
            message = request.data.get('message')
        else:
            message = DEFAULT_WHATSAPP_TEST_MESSAGE

        result = send_whatsapp_message(recipient, message)

        if result['success']:
            return Response(result, status=status.HTTP_200_OK)

        error_code = result.get('error_code')
        if error_code == 'validation_error':
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        if error_code == 'not_configured':
            return Response(result, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response(result, status=status.HTTP_502_BAD_GATEWAY)


class WhatsAppSendBookingConfirmationView(APIView):
    """
    Admin-protected endpoint to trigger WhatsApp booking confirmation for a confirmed booking.
    """
    permission_classes = [IsAdminUser]
    http_method_names = ['post', 'options']

    def post(self, request, booking_id):
        try:
            booking = Booking.objects.select_related(
                'user', 'astrologer', 'language', 'topic', 'time_slot'
            ).get(id=booking_id)
        except Booking.DoesNotExist:
            return Response(
                {'error': 'Booking not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        result = send_booking_confirmation_whatsapp(booking)

        if result.get('success'):
            return Response(result, status=status.HTTP_200_OK)
        if result.get('skipped'):
            return Response(result, status=status.HTTP_200_OK)

        error_code = result.get('error_code')
        if error_code == 'validation_error':
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        if error_code == 'not_configured':
            return Response(result, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response(result, status=status.HTTP_502_BAD_GATEWAY)


class WhatsAppSendDayBeforeRemindersView(APIView):
    """
    Admin-protected endpoint to trigger day-before WhatsApp reminders
    (defaults to tomorrow in Asia/Kolkata / IST, or optional {"date": "YYYY-MM-DD", "dry_run": false}).
    """
    permission_classes = [IsAdminUser]
    http_method_names = ['post', 'options']

    def post(self, request):
        raw_date = request.data.get('date')
        target_date = None
        if raw_date:
            try:
                target_date = date.fromisoformat(str(raw_date).strip())
            except ValueError:
                return Response(
                    {'error': 'Invalid date format. Expected YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        dry_run = bool(request.data.get('dry_run', False))
        summary = send_day_before_reminders(target_date=target_date, dry_run=dry_run)
        return Response(summary, status=status.HTTP_200_OK)


class BookingConfigView(APIView):
    """
    Read-only booking configuration endpoint exposing the temporary payment-bypass flag.
    Never exposes any credentials or secrets.
    """
    permission_classes = [AllowAny]
    http_method_names = ['get', 'head', 'options']

    def get(self, request):
        return Response(
            {
                'booking_without_payment': bool(
                    getattr(settings, 'BOOKING_WITHOUT_PAYMENT', False)
                ),
            },
            status=status.HTTP_200_OK,
        )


# ============================================================
# Video Call Views
# ============================================================

def validate_booking_time(booking):
    """
    Validate if the current time is within the booking's scheduled time slot.
    Returns None if valid, or a Response object with error if invalid.
    Only applies to book_call type consultations.
    """
    if booking.consultation_type == 'book_call' and booking.time_slot:
        from datetime import datetime
        from django.utils import timezone as django_timezone

        now = django_timezone.now()
        slot_date = booking.time_slot.date
        slot_time = booking.time_slot.time

        # Combine date and time to get the scheduled datetime
        scheduled_datetime = django_timezone.make_aware(
            datetime.combine(slot_date, slot_time)
        )

        # Allow joining within 5 minutes before the scheduled time
        # and for the duration of the booking
        grace_period_minutes = 5
        booking_duration = booking.duration_minutes or 30

        start_time = scheduled_datetime - django_timezone.timedelta(minutes=grace_period_minutes)
        end_time = scheduled_datetime + django_timezone.timedelta(minutes=booking_duration)

        # Format time for display
        formatted_time = scheduled_datetime.strftime('%d %b %Y at %I:%M %p')

        if now < start_time:
            return Response(
                {
                    'error': 'Please join at the correct time',
                    'message': f'Your consultation is scheduled for {formatted_time}. You can join {grace_period_minutes} minutes before the scheduled time.',
                    'scheduled_start': scheduled_datetime.isoformat()
                },
                status=status.HTTP_403_FORBIDDEN
            )

        if now > end_time:
            return Response(
                {
                    'error': 'Please join at the correct time',
                    'message': f'Your consultation time has passed. The scheduled time was {formatted_time}.',
                    'scheduled_start': scheduled_datetime.isoformat()
                },
                status=status.HTTP_403_FORBIDDEN
            )

    return None


class GenerateAgoraTokenView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        channel_name = request.data.get('channel_name')
        uid = request.data.get('uid', 0)  # Default to 0 if not provided

        if not channel_name:
            return Response(
                {'error': 'channel_name is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate booking time if channel_name follows the "call_<booking_id>" pattern
        if channel_name.startswith('call_'):
            booking_id = channel_name[5:]  # Remove "call_" prefix
            try:
                booking = Booking.objects.get(id=booking_id)
                time_validation = validate_booking_time(booking)
                if time_validation:
                    return time_validation
            except Booking.DoesNotExist:
                pass  # No booking, proceed with token generation

        # Agora credentials
        app_id = '96dfda91444047d18702f2c4fe78ff9d'
        app_certificate = '2c56d7dd714d4b44802cd294cae542d6'

        # Try to use agora-token-builder if available
        try:
            from agora_token_builder import RtcTokenBuilder
            import time

            # Token expiration (24 hours from now)
            expire_time = int(time.time()) + 86400

            # Build RTC token - use the correct API
            token = RtcTokenBuilder.buildTokenWithUid(
                app_id,
                app_certificate,
                channel_name,
                uid,
                1,  # Role: 1 = publisher
                expire_time
            )

            return Response({
                'app_id': app_id,
                'channel_name': channel_name,
                'uid': uid,
                'token': token
            })
        except ImportError:
            # Library not installed - return helpful error
            return Response({
                'error': 'agora-token-builder library not installed on server. Please run: pip install agora-token-builder and restart the web application.',
                'app_id': app_id,
                'channel_name': channel_name,
                'uid': uid,
                'token': ''
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            # Other errors
            return Response({
                'error': f'Token generation failed: {str(e)}',
                'app_id': app_id,
                'channel_name': channel_name,
                'uid': uid,
                'token': ''
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class InitiateVideoCallView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        astrologer_id = request.data.get('astrologer_id')
        booking_id = request.data.get('booking_id')
        user_id = request.data.get('user_id')

        if not astrologer_id:
            return Response(
                {'error': 'astrologer_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            astrologer = Astrologer.objects.get(id=astrologer_id)
        except Astrologer.DoesNotExist:
            return Response(
                {'error': 'Astrologer not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get user - either from authenticated request or from request data
        if request.user.is_authenticated:
            user = request.user
        elif user_id:
            try:
                user = CustomUser.objects.get(id=user_id)
            except CustomUser.DoesNotExist:
                return Response(
                    {'error': 'User not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            return Response(
                {'error': 'user_id is required when not authenticated'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate booking_id if provided
        if booking_id:
            try:
                booking = Booking.objects.get(id=booking_id)

                if booking.status == 'completed':
                    return Response(
                        {'error': 'This consultation has already been completed.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                if booking.status in ('cancelled', 'payment_failed'):
                    return Response(
                        {'error': f'Cannot initiate call for {booking.status} booking.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Validate booking time using shared function
                time_validation = validate_booking_time(booking)
                if time_validation:
                    return time_validation

            except Booking.DoesNotExist:
                return Response(
                    {'error': 'Booking not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

        # Generate deterministic channel name based on booking_id or random if no booking
        if booking_id:
            # Use booking_id as channel name to ensure both sides join the same channel
            channel_name = f"call_{booking_id}"
        else:
            # Generate random channel name for calls without booking
            channel_name = f"call_{uuid.uuid4().hex[:16]}"

        # Get existing video call for this booking (newest first), or create new one
        if booking_id:
            video_call = VideoCall.objects.filter(
                booking_id=booking_id,
                astrologer=astrologer,
                user=user
            ).order_by('-created_at').first()

            if video_call:
                if video_call.status == 'ended':
                    if booking.status != 'completed':
                        booking.status = 'completed'
                        booking.save(update_fields=['status', 'updated_at'])
                    return Response(
                        {'error': 'This consultation call has already been completed.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                video_call.channel_name = channel_name
                if video_call.status in ['failed', 'rejected']:
                    video_call.status = 'initiated'
                    video_call.started_at = None
                    video_call.ended_at = None
                    video_call.duration_seconds = 0
                video_call.save()
                created = False
            else:
                # Create new video call
                video_call = VideoCall.objects.create(
                    booking_id=booking_id,
                    astrologer=astrologer,
                    user=user,
                    channel_name=channel_name,
                    agora_token='',
                    status='initiated'
                )
                created = True
        else:
            # No booking - always create new call
            video_call = VideoCall.objects.create(
                booking_id=None,
                astrologer=astrologer,
                user=user,
                channel_name=channel_name,
                agora_token='',
                status='initiated'
            )
            created = True

        # Generate Agora token for this call
        try:
            from agora_token_builder import RtcTokenBuilder
            import time

            # Token expiration (24 hours from now)
            expire_time = int(time.time()) + 86400

            # Build RTC token
            token = RtcTokenBuilder.buildTokenWithUid(
                '96dfda91444047d18702f2c4fe78ff9d',
                '2c56d7dd714d4b44802cd294cae542d6',
                channel_name,
                0,
                1,  # Role: 1 = publisher
                expire_time
            )

            # Update the video call with the token
            video_call.agora_token = token
            video_call.save()
        except Exception as e:
            # Token generation failed, continue without it
            pass

        serializer = VideoCallSerializer(video_call)
        if created:
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.data, status=status.HTTP_200_OK)


_AGORA_APP_ID = '96dfda91444047d18702f2c4fe78ff9d'
_AGORA_APP_CERTIFICATE = '2c56d7dd714d4b44802cd294cae542d6'
_AGORA_TOKEN_TTL_SECONDS = 86400
_AGORA_TOKEN_EXPIRY_BUFFER_SECONDS = 60


def _get_rtc_token_builder():
    from agora_token_builder import RtcTokenBuilder
    return RtcTokenBuilder


def _is_agora_token_missing_or_expired(video_call, expected_app_id, now_ts=None):
    token = (video_call.agora_token or '').strip()
    if not token:
        return True

    if now_ts is None:
        import time as _time
        now_ts = int(_time.time())

    if token.startswith('006'):
        if len(token) <= 35 or not token.startswith(f'006{expected_app_id}'):
            return True
        try:
            import struct
            import zlib

            raw = base64.b64decode(token[35:])
            sig_len = struct.unpack_from('<H', raw, 0)[0]
            offset = 2 + sig_len
            crc_channel, _crc_uid = struct.unpack_from('<II', raw, offset)
            expected_crc = zlib.crc32(video_call.channel_name.encode('utf-8')) & 0xFFFFFFFF
            if crc_channel != expected_crc:
                return True

            offset += 8
            msg_len = struct.unpack_from('<H', raw, offset)[0]
            offset += 2
            msg_buf = raw[offset:offset + msg_len]
            _salt, _ts, map_count = struct.unpack_from('<IIH', msg_buf, 0)
            if map_count == 0:
                return True

            m_offset = 10
            min_expire = None
            for _ in range(map_count):
                _priv_key, expire_ts = struct.unpack_from('<HI', msg_buf, m_offset)
                m_offset += 6
                if min_expire is None or expire_ts < min_expire:
                    min_expire = expire_ts

            if min_expire is None or min_expire <= now_ts + _AGORA_TOKEN_EXPIRY_BUFFER_SECONDS:
                return True
            return False
        except Exception:
            return True

    if video_call.created_at is not None:
        age = timezone.now() - video_call.created_at
        if age >= timedelta(seconds=_AGORA_TOKEN_TTL_SECONDS - _AGORA_TOKEN_EXPIRY_BUFFER_SECONDS):
            return True

    return False


def _build_agora_rtc_token(channel_name, uid=0):
    if not channel_name or not str(channel_name).strip():
        raise ValueError('Video call channel_name is missing.')

    import time as _time

    token_builder = _get_rtc_token_builder()
    expire_time = int(_time.time()) + _AGORA_TOKEN_TTL_SECONDS
    token = token_builder.buildTokenWithUid(
        _AGORA_APP_ID,
        _AGORA_APP_CERTIFICATE,
        channel_name,
        int(uid or 0),
        1,  # Role: 1 = publisher
        expire_time,
    )
    if not token or not str(token).strip():
        raise RuntimeError('Generated Agora token is empty.')
    return token


def _ensure_valid_video_call_token(video_call):
    if not video_call.channel_name or not str(video_call.channel_name).strip():
        logger.error('VideoCall %s has an empty channel_name.', video_call.id)
        return False, Response(
            {'error': 'Video call channel is invalid.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if not _is_agora_token_missing_or_expired(video_call, _AGORA_APP_ID):
        return True, None

    try:
        fresh_token = _build_agora_rtc_token(video_call.channel_name, uid=0)
    except ImportError:
        logger.error(
            'Agora token generation failed for call %s: agora-token-builder is not installed.',
            video_call.id,
        )
        return False, Response(
            {'error': 'Agora token service is not available on the server.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    except Exception as exc:
        logger.error(
            'Agora token generation failed for call %s (%s).',
            video_call.id,
            type(exc).__name__,
        )
        return False, Response(
            {'error': 'Failed to generate video call token.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    video_call.agora_token = fresh_token
    video_call.save(update_fields=['agora_token'])
    return True, None


class GetVideoCallByBookingView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from django.core.exceptions import ValidationError as DjangoValidationError

        booking_id = request.query_params.get('booking_id')

        if not booking_id:
            return Response(
                {'error': 'booking_id query parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            uuid.UUID(str(booking_id))
        except (ValueError, TypeError, AttributeError):
            return Response(
                {'error': 'Invalid booking_id format'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Validate booking time / completion if booking exists
            try:
                booking = Booking.objects.get(id=booking_id)
                if booking.status == 'completed':
                    return Response(
                        {'error': 'This consultation call has already been completed.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                time_validation = validate_booking_time(booking)
                if time_validation:
                    return time_validation
            except Booking.DoesNotExist:
                pass  # No booking, proceed to check for video call

            # Get the newest video call for this booking
            video_call = VideoCall.objects.filter(
                booking_id=booking_id
            ).order_by('-created_at').first()

            if not video_call:
                return Response(
                    {'error': 'No video call found for this booking'},
                    status=status.HTTP_404_NOT_FOUND
                )

            if video_call.status == 'ended':
                return Response(
                    {'error': 'This consultation call has already been completed.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            token_ok, error_response = _ensure_valid_video_call_token(video_call)
            if not token_ok:
                return error_response

            serializer = VideoCallSerializer(video_call)
            return Response(serializer.data)
        except DjangoValidationError:
            return Response(
                {'error': 'Invalid booking_id format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as exc:
            logger.error(
                'Error retrieving video call session (%s).',
                type(exc).__name__,
            )
            return Response(
                {'error': 'Error retrieving video call'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class JoinVideoCallView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, call_id):
        try:
            video_call = VideoCall.objects.get(id=call_id)
        except VideoCall.DoesNotExist:
            return Response(
                {'error': 'Video call not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        if video_call.status == 'ended' or (video_call.booking and video_call.booking.status == 'completed'):
            return Response(
                {'error': 'This consultation call has already been completed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate booking time if video call has a booking
        if video_call.booking:
            time_validation = validate_booking_time(video_call.booking)
            if time_validation:
                return time_validation

        token_ok, error_response = _ensure_valid_video_call_token(video_call)
        if not token_ok:
            return error_response

        # Update status to ringing if initiated
        if video_call.status == 'initiated':
            video_call.status = 'ringing'
            video_call.save(update_fields=['status'])

        serializer = VideoCallSerializer(video_call)
        return Response(serializer.data)


class UpdateCallStatusView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, call_id):
        try:
            video_call = VideoCall.objects.select_related('booking', 'user').get(id=call_id)
        except VideoCall.DoesNotExist:
            return Response(
                {'error': 'Video call not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        raw_status = str(request.data.get('status') or '').strip().lower()
        new_status = 'ended' if raw_status == 'completed' else raw_status

        if new_status not in ['ringing', 'connected', 'ended', 'rejected', 'failed']:
            return Response(
                {'error': 'Invalid status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        video_call.status = new_status

        if new_status == 'connected' and not video_call.started_at:
            video_call.started_at = timezone.now()
        elif new_status == 'ended':
            now = timezone.now()
            video_call.ended_at = now
            if video_call.started_at:
                duration = now - video_call.started_at
                video_call.duration_seconds = max(0, int(duration.total_seconds()))

        video_call.save()

        if new_status == 'ended' and video_call.booking:
            booking = video_call.booking
            if booking.status not in ('completed', 'cancelled'):
                booking.status = 'completed'
                booking.save(update_fields=['status', 'updated_at'])
                BookingHistory.objects.create(
                    booking=booking,
                    status='completed',
                    notes='Consultation call completed',
                    changed_by=video_call.user,
                )

        serializer = VideoCallSerializer(video_call)
        return Response(serializer.data)


class VideoCallViewSet(viewsets.ModelViewSet):
    queryset = VideoCall.objects.select_related('astrologer', 'user', 'booking').all()
    serializer_class = VideoCallSerializer
    pagination_class = AstrologerListPagination
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'astrologer', 'user', 'booking']
    ordering = ['-created_at']
    authentication_classes = []
    permission_classes = [AllowAny]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ('GET', 'HEAD'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    @action(detail=False, methods=['get'])
    def active_calls(self, request):
        active_calls = self.queryset.filter(status__in=['initiated', 'ringing', 'connected'])
        serializer = self.get_serializer(active_calls, many=True)
        return Response(serializer.data)



from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def admin_page(request):
    return render(request, 'admin.html')




def astrologer_page(request):
    return render(request, 'astrologer.html')


class CheckAstrologerView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        astrologer_id = request.data.get('astrologer_id')

        if not astrologer_id:
            return Response(
                {'error': 'Astrologer ID is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Convert to integer
            astrologer_id = int(astrologer_id)
            astrologer = Astrologer.objects.get(id=astrologer_id)
            return Response({
                'astrologer_id': str(astrologer.id),
                'name': astrologer.name
            })
        except Astrologer.DoesNotExist:
            return Response(
                {'error': f'Astrologer with ID {astrologer_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except (ValueError, TypeError):
            return Response(
                {'error': 'Astrologer ID must be a number'},
                status=status.HTTP_400_BAD_REQUEST
            )




def login_page(request):
    return render(request, 'login.html')


























