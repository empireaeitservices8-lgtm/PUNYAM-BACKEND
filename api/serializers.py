from rest_framework import serializers
from .models import (
    CustomUser, Language, ConsultationTopic,
    Astrologer, AstrologerAvailability, TimeSlot, Booking, BookingHistory,VideoCall
)
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'email', 'first_name', 'last_name', 'phone']
        read_only_fields = ['id']


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'phone', 'email', 'password', 'confirm_password']

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')
        user = CustomUser.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        return user


class LanguageSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=50)
    code = serializers.CharField(max_length=10, required=False, allow_blank=True)

    class Meta:
        model = Language
        fields = ['id', 'name', 'code']

    def validate(self, attrs):
        import re

        name = (attrs.get('name') if 'name' in attrs else getattr(self.instance, 'name', '') or '').strip()
        if not name:
            raise serializers.ValidationError({'name': 'Language name is required.'})

        pk = getattr(self.instance, 'pk', None)
        if self.instance and Language.objects.filter(name__iexact=name).exclude(pk=pk).exists():
            raise serializers.ValidationError({'name': 'This language already exists.'})

        if 'code' in attrs:
            raw_code = (attrs.get('code') or '').strip()
            code = re.sub(r'[^a-zA-Z0-9_-]', '', raw_code.lower())[:10]
        elif self.instance:
            code = self.instance.code
        else:
            code = ''

        existing_same_name = None if self.instance else Language.objects.filter(name__iexact=name).first()
        if existing_same_name:
            attrs['name'] = name
            attrs['code'] = code or existing_same_name.code
            return attrs

        if not code or Language.objects.filter(code__iexact=code).exclude(pk=pk).exists():
            base = (code or re.sub(r'[^a-z0-9]', '', name.lower())[:4] or 'lang')
            candidate = base[:2] if (not code and len(base) >= 2) else base[:10]
            suffix = 1
            while Language.objects.filter(code__iexact=candidate).exclude(pk=pk).exists():
                candidate = f"{base[:6]}{suffix}"[:10]
                suffix += 1
            code = candidate

        attrs['name'] = name
        attrs['code'] = code
        return attrs

    def create(self, validated_data):
        existing = Language.objects.filter(name__iexact=validated_data['name']).first()
        if existing:
            if existing.name != validated_data['name']:
                existing.name = validated_data['name']
                existing.save(update_fields=['name'])
            return existing
        return super().create(validated_data)


class ConsultationTopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsultationTopic
        fields = ['id', 'name', 'description']


# class AstrologerDetailSerializer(serializers.ModelSerializer):
#     languages = LanguageSerializer(many=True, read_only=True)
#     availabilities = serializers.SerializerMethodField()
#     time_slots = serializers.SerializerMethodField()

#     class Meta:
#         model = Astrologer
#         fields = [
#             'id', 'name', 'bio', 'experience_years', 'languages', 'availabilities',
#             'time_slots', 'consultation_types', 'price_per_minute', 'rating',
#             'total_reviews', 'is_available', 'profile_image', 'created_at', 'updated_at'
#         ]

#     def get_availabilities(self, obj):
#         availabilities = obj.availabilities.filter(is_available=True)
#         return AstrologerAvailabilitySerializer(availabilities, many=True).data

#     def get_time_slots(self, obj):
#         slots = obj.time_slots.filter(is_booked=False)
#         return TimeSlotSerializer(slots, many=True).data


class AstrologerSerializer(serializers.ModelSerializer):
    CONSULTATION_TYPE_CHOICES = [
        ('speak_now', 'Speak Now'),
        ('book_call', 'Book a Call'),
        ('both', 'Both'),
    ]

    languages = LanguageSerializer(many=True, read_only=True)
    language_ids = serializers.PrimaryKeyRelatedField(
        queryset=Language.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source='languages',
    )
    user_details = UserSerializer(source='user', read_only=True)
    bio = serializers.CharField(required=False, allow_blank=True, default='')
    consultation_types = serializers.ChoiceField(
        choices=CONSULTATION_TYPE_CHOICES,
        required=False,
        default='both',
    )
    email = serializers.CharField(write_only=True, required=False, allow_blank=True)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Astrologer
        fields = [
            'id', 'name', 'bio', 'experience_years', 'languages', 'language_ids', 'user_details',
            'consultation_types', 'price_per_minute', 'rating', 'total_reviews',
            'is_available', 'profile_image', 'created_at', 'updated_at', 'email', 'phone'
        ]
        read_only_fields = ['rating', 'total_reviews', 'created_at', 'updated_at']
        extra_kwargs = {'user': {'required': False, 'allow_null': True}}

    def to_internal_value(self, data):
        if hasattr(data, 'copy') and 'language_ids' not in data and 'languages' in data:
            raw_langs = data.get('languages')
            if isinstance(raw_langs, list):
                mutable = data.copy() if hasattr(data, 'setlist') else dict(data)
                parsed_ids = [
                    item.get('id') if isinstance(item, dict) else item
                    for item in raw_langs
                    if item is not None and item != ''
                ]
                if hasattr(mutable, 'setlist'):
                    mutable.setlist('language_ids', [str(i) for i in parsed_ids])
                else:
                    mutable['language_ids'] = parsed_ids
                data = mutable
        return super().to_internal_value(data)

    def validate(self, attrs):
        import re

        raw_email = attrs.get('email')
        raw_phone = attrs.get('phone')

        email = raw_email.strip().lower() if isinstance(raw_email, str) else ''
        phone = re.sub(r'[^0-9+]', '', raw_phone.strip()) if isinstance(raw_phone, str) else ''

        if email and '@' not in email:
            raise serializers.ValidationError({'email': 'Enter a valid email address.'})

        if 'email' in attrs:
            attrs['email'] = email
        if 'phone' in attrs:
            attrs['phone'] = phone

        return attrs

    def _sync_user_account(self, instance, name_str, email, phone):
        import secrets
        import time

        parts = (name_str or 'Astrologer').strip().split(None, 1)
        first_name = parts[0] if parts else 'Astrologer'
        last_name = parts[1] if len(parts) > 1 else ''

        current_user = getattr(instance, 'user', None) if instance else None
        if current_user:
            current_user.first_name = first_name
            current_user.last_name = last_name
            if email and not CustomUser.objects.filter(email__iexact=email).exclude(pk=current_user.pk).exists():
                current_user.email = email
            if phone and len(phone) >= 9 and not CustomUser.objects.filter(phone=phone).exclude(pk=current_user.pk).exists():
                current_user.phone = phone
            current_user.save()
            return current_user

        if not email:
            return None

        existing_user = CustomUser.objects.filter(email__iexact=email).first()
        if existing_user:
            if not Astrologer.objects.filter(user=existing_user).exclude(pk=getattr(instance, 'pk', None)).exists():
                existing_user.first_name = first_name
                existing_user.last_name = last_name
                if phone and len(phone) >= 9 and not CustomUser.objects.filter(phone=phone).exclude(pk=existing_user.pk).exists():
                    existing_user.phone = phone
                existing_user.save()
                return existing_user
            return None

        use_phone = phone if (phone and len(phone) >= 9 and not CustomUser.objects.filter(phone=phone).exists()) else None
        if not use_phone:
            for idx in range(1000):
                cand = f"+919000{int(time.time() * 1000) % 100000:05d}{idx % 10}"[:13]
                if not CustomUser.objects.filter(phone=cand).exists():
                    use_phone = cand
                    break

        try:
            return CustomUser.objects.create_user(
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone=use_phone,
                password=secrets.token_urlsafe(16),
            )
        except Exception:
            return None

    def create(self, validated_data):
        email = validated_data.pop('email', '')
        phone = validated_data.pop('phone', '')
        languages = validated_data.pop('languages', None)

        if not validated_data.get('user'):
            user = self._sync_user_account(None, validated_data.get('name'), email, phone)
            if user:
                validated_data['user'] = user

        astrologer = super().create(validated_data)
        if languages is not None:
            astrologer.languages.set(languages)
        return astrologer

    def update(self, instance, validated_data):
        email = validated_data.pop('email', None)
        phone = validated_data.pop('phone', None)
        languages = validated_data.pop('languages', None)

        astrologer = super().update(instance, validated_data)
        if languages is not None:
            astrologer.languages.set(languages)

        if email is not None or phone is not None or 'name' in validated_data:
            user = self._sync_user_account(astrologer, astrologer.name, email or '', phone or '')
            if user and astrologer.user_id != user.pk:
                astrologer.user = user
                astrologer.save(update_fields=['user'])

        return astrologer


class AstrologerAvailabilitySerializer(serializers.ModelSerializer):
    astrologer_name = serializers.CharField(source='astrologer.name', read_only=True)

    class Meta:
        model = AstrologerAvailability
        fields = ['id', 'astrologer', 'astrologer_name', 'date', 'start_time', 'end_time', 'is_available']


# class TimeSlotSerializer(serializers.ModelSerializer):
#     astrologer_name = serializers.CharField(source='astrologer.name', read_only=True)

#     class Meta:
#         model = TimeSlot
#         fields = ['id', 'astrologer', 'astrologer_name', 'date', 'time', 'period', 'is_booked']

class TimeSlotSerializer(serializers.ModelSerializer):
    astrologer_name = serializers.CharField(source='astrologer.name', read_only=True)
    is_booked = serializers.SerializerMethodField()
    period = serializers.ChoiceField(choices=TimeSlot.TIME_PERIODS, required=False, allow_blank=True)

    class Meta:
        model = TimeSlot
        fields = ['id', 'astrologer', 'astrologer_name', 'date', 'time', 'period', 'is_booked']

    def validate(self, attrs):
        slot_time = attrs.get('time') or (self.instance.time if self.instance else None)
        period = attrs.get('period')
        if not period and slot_time is not None:
            if slot_time.hour < 12:
                attrs['period'] = 'morning'
            elif slot_time.hour < 17:
                attrs['period'] = 'afternoon'
            else:
                attrs['period'] = 'evening'
        return attrs

    def get_is_booked(self, obj):
        # Dynamically check if this slot (or same astrologer+date+time) is booked
        from .models import Booking
        if getattr(obj, 'is_booked', False):
            return True
        return Booking.objects.filter(
            astrologer_id=obj.astrologer_id,
            time_slot__date=obj.date,
            time_slot__time=obj.time,
        ).exclude(
            status__in=['cancelled', 'payment_failed']
        ).exists()

class BookingSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source='user', read_only=True)
    astrologer_details = AstrologerSerializer(source='astrologer', read_only=True)
    language_details = LanguageSerializer(source='language', read_only=True)
    topic_details = ConsultationTopicSerializer(source='topic', read_only=True)
    time_slot_details = TimeSlotSerializer(source='time_slot', read_only=True)
    call_status = serializers.SerializerMethodField()
    active_call_id = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id', 'booking_reference', 'user', 'user_details', 'astrologer',
            'astrologer_details', 'language', 'language_details', 'topic',
            'topic_details', 'time_slot', 'time_slot_details', 'consultation_type',
            'duration_minutes', 'amount', 'status', 'call_status', 'active_call_id',
            'payment_id', 'payment_completed_at',
            'contact_phone', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'booking_reference', 'user', 'status', 'call_status', 'active_call_id', 'payment_completed_at', 'contact_phone', 'created_at', 'updated_at']

    def _latest_video_call(self, obj):
        prefetched = getattr(obj, '_prefetched_objects_cache', {})
        if 'video_calls' in prefetched:
            calls = list(prefetched['video_calls'])
            return calls[0] if calls else None
        return obj.video_calls.order_by('-created_at').first()

    def get_call_status(self, obj):
        if obj.status == 'completed':
            return 'completed'
        if obj.status in ('cancelled', 'payment_failed'):
            return obj.status
        vc = self._latest_video_call(obj)
        if vc:
            if vc.status == 'ended':
                return 'completed'
            if vc.status in ('initiated', 'ringing', 'connected'):
                return 'in_call'
        return None

    def get_active_call_id(self, obj):
        if obj.status in ('completed', 'cancelled', 'payment_failed'):
            return None
        vc = self._latest_video_call(obj)
        if vc and vc.status in ('initiated', 'ringing', 'connected'):
            return str(vc.id)
        return None


# class BookingCreateSerializer(serializers.ModelSerializer):
#     user = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.all())

#     class Meta:
#         model = Booking
#         fields = [
#             'user', 'astrologer', 'language', 'topic', 'time_slot', 'consultation_type',
#             'duration_minutes', 'amount', 'notes'
#         ]

#     def validate_time_slot(self, value):
#         if value.is_booked:
#             raise serializers.ValidationError("This time slot is already booked.")
#         return value



# class BookingCreateSerializer(serializers.ModelSerializer):
#     user = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.all())

#     class Meta:
#         model = Booking
#         fields = [
#             'user', 'astrologer', 'language', 'topic', 'time_slot', 'consultation_type',
#             'duration_minutes', 'amount', 'notes'
#         ]

#     def validate(self, attrs):
#         user = attrs.get('user')
#         time_slot = attrs.get('time_slot')

#         # Check if this user has already booked this specific time slot
#         if user and time_slot:
#             existing_booking = Booking.objects.filter(user=user, time_slot=time_slot).exists()
#             if existing_booking:
#                 raise serializers.ValidationError({
#                     'time_slot': 'You have already booked this time slot.'
#                 })

#         # Check if the time slot is already booked by someone else
#         if time_slot and time_slot.is_booked:
#             raise serializers.ValidationError({
#                 'time_slot': 'This time slot is already booked by another user.'
#             })

#         return attrs

#     def validate_time_slot(self, value):
#         return value


class BookingCreateSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.all())
    contact_phone = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    class Meta:
        model = Booking
        fields = [
            'id', 'booking_reference', 'status',
            'user', 'astrologer', 'language', 'topic', 'time_slot', 'consultation_type',
            'duration_minutes', 'amount', 'contact_phone', 'notes'
        ]
        read_only_fields = ['id', 'booking_reference', 'status']

    def validate_contact_phone(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    def validate(self, attrs):
        user = attrs.get('user')
        time_slot = attrs.get('time_slot')
        astrologer = attrs.get('astrologer')

        # Check if this time slot is already booked by ANY user (concurrency control)
        if time_slot:
            if astrologer and time_slot.astrologer_id != astrologer.id:
                raise serializers.ValidationError({
                    'time_slot': ['Selected time slot does not belong to this astrologer.']
                })
            existing_booking = Booking.objects.filter(
                astrologer_id=time_slot.astrologer_id,
                time_slot__date=time_slot.date,
                time_slot__time=time_slot.time,
            ).exclude(
                status__in=['cancelled', 'payment_failed']
            ).exists()
            if time_slot.is_booked or existing_booking:
                raise serializers.ValidationError({
                    'time_slot': ['This slot is already booked.']
                })

        return attrs

    def create(self, validated_data):
        from django.db import transaction

        with transaction.atomic():
            time_slot = validated_data.get('time_slot')
            if time_slot is not None:
                locked_slot = TimeSlot.objects.select_for_update().get(pk=time_slot.pk)
                already_taken = locked_slot.is_booked or Booking.objects.filter(
                    astrologer_id=locked_slot.astrologer_id,
                    time_slot__date=locked_slot.date,
                    time_slot__time=locked_slot.time,
                ).exclude(status__in=['cancelled', 'payment_failed']).exists()
                if already_taken:
                    raise serializers.ValidationError({
                        'time_slot': ['This slot is already booked.']
                    })
                locked_slot.is_booked = True
                locked_slot.save(update_fields=['is_booked'])
                validated_data['time_slot'] = locked_slot

            return super().create(validated_data)

    def validate_time_slot(self, value):
        return value


class BookingNotificationDataSerializer(serializers.ModelSerializer):
    booking_id = serializers.UUIDField(source='id', read_only=True)
    customer_name = serializers.SerializerMethodField()
    customer_email = serializers.EmailField(source='user.email', read_only=True)
    whatsapp_number = serializers.SerializerMethodField()
    astrologer_name = serializers.CharField(source='astrologer.name', read_only=True)
    consultation_date = serializers.SerializerMethodField()
    consultation_time = serializers.SerializerMethodField()
    language = serializers.CharField(source='language.name', read_only=True)
    topic = serializers.CharField(source='topic.name', read_only=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    payment_id = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'booking_id',
            'booking_reference',
            'status',
            'customer_name',
            'customer_email',
            'whatsapp_number',
            'astrologer_name',
            'consultation_date',
            'consultation_time',
            'duration_minutes',
            'language',
            'topic',
            'amount',
            'payment_id',
        ]
        read_only_fields = fields

    def get_customer_name(self, obj):
        return ' '.join(
            part for part in (
                (obj.user.first_name or '').strip(),
                (obj.user.last_name or '').strip(),
            ) if part
        )

    def get_whatsapp_number(self, obj):
        if not obj.contact_phone:
            return None
        cleaned = obj.contact_phone.strip()
        return cleaned if cleaned else None

    def get_consultation_date(self, obj):
        if obj.time_slot is not None and obj.time_slot.date is not None:
            return obj.time_slot.date.isoformat()
        return None

    def get_consultation_time(self, obj):
        if obj.time_slot is not None and obj.time_slot.time is not None:
            return obj.time_slot.time.strftime('%H:%M:%S')
        return None

    def get_payment_id(self, obj):
        if not obj.payment_id:
            return None
        cleaned = obj.payment_id.strip()
        return cleaned if cleaned else None


class BookingSummarySerializer(serializers.ModelSerializer):
    astrologer_name = serializers.CharField(source='astrologer.name', read_only=True)
    language_name = serializers.CharField(source='language.name', read_only=True)
    topic_name = serializers.CharField(source='topic.name', read_only=True)
    date = serializers.CharField(source='time_slot.date', read_only=True)
    time = serializers.CharField(source='time_slot.time', read_only=True)

    class Meta:
        model = Booking
        fields = [
            'booking_reference', 'astrologer_name', 'language_name', 'topic_name',
            'date', 'time', 'duration_minutes', 'amount', 'consultation_type'
        ]


class BookingHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingHistory
        fields = ['id', 'booking', 'status', 'notes', 'changed_at', 'changed_by']
        read_only_fields = ['id', 'changed_at']






class VideoCallSerializer(serializers.ModelSerializer):
    astrologer_name = serializers.CharField(source='astrologer.name', read_only=True)
    user_name = serializers.CharField(source='user.first_name', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = VideoCall
        fields = [
            'id', 'booking', 'astrologer', 'astrologer_name', 'user', 'user_name',
            'user_email', 'channel_name', 'agora_token', 'status', 'started_at',
            'ended_at', 'duration_seconds', 'created_at'
        ]
        read_only_fields = ['id', 'agora_token', 'created_at']


class VideoCallCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoCall
        fields = ['booking', 'astrologer', 'user']










