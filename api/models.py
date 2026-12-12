# from django.db import models
# from django.contrib.auth.models import AbstractUser,BaseUserManager
# from django.core.validators import RegexValidator
# from django.conf import settings
# import uuid

# class CustomUserManager(BaseUserManager):
#     def create_user(self, email, first_name, last_name, phone, password=None, **extra_fields):
#         if not email:
#             raise ValueError('The Email field must be set')
#         email = self.normalize_email(email)
#         user = self.model(
#             email=email,
#             first_name=first_name,
#             last_name=last_name,
#             phone=phone,
#             **extra_fields
#         )
#         user.set_password(password)
#         user.save(using=self._db)
#         return user

#     def create_superuser(self, email, first_name, last_name, phone, password=None, **extra_fields):
#         extra_fields.setdefault('is_staff', True)
#         extra_fields.setdefault('is_superuser', True)
#         extra_fields.setdefault('is_active', True)

#         if extra_fields.get('is_staff') is not True:
#             raise ValueError('Superuser must have is_staff=True.')
#         if extra_fields.get('is_superuser') is not True:
#             raise ValueError('Superuser must have is_superuser=True.')

#         return self.create_user(email, first_name, last_name, phone, password, **extra_fields)


# class CustomUser(AbstractUser):
#     phone_regex = RegexValidator(
#         regex=r'^\+?1?\d{9,15}$',
#         message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
#     )

#     first_name = models.CharField(max_length=150)
#     last_name = models.CharField(max_length=150)
#     phone = models.CharField(validators=[phone_regex], max_length=17, unique=True)
#     email = models.EmailField(unique=True)
#     username = None

#     objects = CustomUserManager()


#     USERNAME_FIELD = 'email'
#     REQUIRED_FIELDS = ['first_name', 'last_name', 'phone']

#     class Meta:
#         verbose_name = 'User'
#         verbose_name_plural = 'Users'

#     def __str__(self):
#         return f"{self.first_name} {self.last_name} ({self.email})"


# class Language(models.Model):
#     name = models.CharField(max_length=50, unique=True)
#     code = models.CharField(max_length=10, unique=True)

#     class Meta:
#         ordering = ['name']

#     def __str__(self):
#         return self.name


# class ConsultationTopic(models.Model):
#     name = models.CharField(max_length=100, unique=True)
#     description = models.TextField(blank=True)

#     class Meta:
#         ordering = ['name']
#         verbose_name_plural = 'Consultation Topics'

#     def __str__(self):
#         return self.name


# class Astrologer(models.Model):
#     CONSULTATION_TYPES = [
#         ('speak_now', 'Speak Now'),
#         ('book_call', 'Book a Call'),
#     ]

#     # user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='astrologer_profile')
#     user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='astrologer_profile', null=True, blank=True)

#     name = models.CharField(max_length=200)
#     bio = models.TextField()
#     experience_years = models.IntegerField()
#     languages = models.ManyToManyField(Language, related_name='astrologers')
#     consultation_types = models.CharField(max_length=20, choices=CONSULTATION_TYPES, default='book_call')
#     price_per_minute = models.DecimalField(max_digits=10, decimal_places=2)
#     rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
#     total_reviews = models.IntegerField(default=0)
#     is_available = models.BooleanField(default=True)
#     profile_image = models.ImageField(upload_to='astrologer_profiles/', blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         ordering = ['-rating', '-total_reviews']

#     def __str__(self):
#         return self.name


# class AstrologerAvailability(models.Model):
#     astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='availabilities')
#     date = models.DateField()
#     start_time = models.TimeField()
#     end_time = models.TimeField()
#     is_available = models.BooleanField(default=True)

#     class Meta:
#         unique_together = ['astrologer', 'date', 'start_time']
#         ordering = ['date', 'start_time']

#     def __str__(self):
#         return f"{self.astrologer.name} - {self.date} {self.start_time}"


# class TimeSlot(models.Model):
#     TIME_PERIODS = [
#         ('morning', 'Morning'),
#         ('afternoon', 'Afternoon'),
#         ('evening', 'Evening'),
#     ]

#     astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='time_slots')
#     date = models.DateField()
#     time = models.TimeField()
#     period = models.CharField(max_length=20, choices=TIME_PERIODS)
#     is_booked = models.BooleanField(default=False)
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         unique_together = ['astrologer', 'date', 'time']
#         ordering = ['date', 'time']

#     def __str__(self):
#         return f"{self.astrologer.name} - {self.date} {self.time} ({self.period})"


# class Booking(models.Model):
#     STATUS_CHOICES = [
#         ('pending', 'Pending'),
#         ('confirmed', 'Confirmed'),
#         ('completed', 'Completed'),
#         ('cancelled', 'Cancelled'),
#         ('payment_failed', 'Payment Failed'),
#     ]

#     CONSULTATION_TYPES = [
#         ('speak_now', 'Speak Now'),
#         ('book_call', 'Book a Call'),
#     ]

#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     booking_reference = models.CharField(max_length=20, unique=True)
#     user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='bookings')
#     astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='bookings')
#     language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name='bookings')
#     topic = models.ForeignKey(ConsultationTopic, on_delete=models.PROTECT, related_name='bookings')
#     # time_slot = models.ForeignKey(TimeSlot, on_delete=models.PROTECT, related_name='bookings')
#     time_slot = models.ForeignKey(TimeSlot, on_delete=models.PROTECT, related_name='bookings', blank=True, null=True)

#     consultation_type = models.CharField(max_length=20, choices=CONSULTATION_TYPES)
#     duration_minutes = models.IntegerField(default=30)
#     amount = models.DecimalField(max_digits=10, decimal_places=2)
#     status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
#     payment_id = models.CharField(max_length=100, blank=True, null=True)
#     payment_completed_at = models.DateTimeField(blank=True, null=True)
#     contact_phone = models.CharField(max_length=20, blank=True, null=True)

#     notes = models.TextField(blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         ordering = ['-created_at']

#     def __str__(self):
#         return f"{self.booking_reference} - {self.user.email}"

#     def save(self, *args, **kwargs):
#         if not self.booking_reference:
#             self.booking_reference = f"BK{uuid.uuid4().hex[:12].upper()}"
#         super().save(*args, **kwargs)


# class BookingHistory(models.Model):
#     booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='history')
#     status = models.CharField(max_length=20)
#     notes = models.TextField(blank=True)
#     changed_at = models.DateTimeField(auto_now_add=True)
#     changed_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)

#     class Meta:
#         ordering = ['-changed_at']

#     def __str__(self):
#         return f"{self.booking.booking_reference} - {self.status}"


# class VideoCall(models.Model):
#     CALL_STATUS = [
#         ('initiated', 'Initiated'),
#         ('ringing', 'Ringing'),
#         ('connected', 'Connected'),
#         ('ended', 'Ended'),
#         ('rejected', 'Rejected'),
#         ('failed', 'Failed'),
#     ]

#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='video_calls', null=True, blank=True)
#     astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='video_calls')
#     user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='video_calls')
#     channel_name = models.CharField(max_length=100, unique=True)
#     agora_token = models.TextField()
#     status = models.CharField(max_length=20, choices=CALL_STATUS, default='initiated')
#     started_at = models.DateTimeField(null=True, blank=True)
#     ended_at = models.DateTimeField(null=True, blank=True)
#     duration_seconds = models.IntegerField(default=0)
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         ordering = ['-created_at']

#     def __str__(self):
#         return f"{self.channel_name} - {self.astrologer.name} & {self.user.email}"

from django.db import models
from django.contrib.auth.models import AbstractUser,BaseUserManager
from django.core.validators import RegexValidator
from django.conf import settings
import uuid

class CustomUserManager(BaseUserManager):
    def create_user(self, email, first_name, last_name, phone, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, first_name, last_name, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, first_name, last_name, phone, password, **extra_fields)


class CustomUser(AbstractUser):
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )

    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone = models.CharField(validators=[phone_regex], max_length=17, unique=True)
    email = models.EmailField(unique=True)
    username = None

    objects = CustomUserManager()


    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name', 'phone']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email})"


class Language(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=10, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class ConsultationTopic(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Consultation Topics'

    def __str__(self):
        return self.name


class Astrologer(models.Model):
    CONSULTATION_TYPES = [
        ('speak_now', 'Speak Now'),
        ('book_call', 'Book a Call'),
        ('both', 'Both'),
    ]

    # user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='astrologer_profile')
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='astrologer_profile', null=True, blank=True)

    name = models.CharField(max_length=200)
    bio = models.TextField(blank=True, default='')
    experience_years = models.IntegerField()
    languages = models.ManyToManyField(Language, related_name='astrologers', blank=True)
    consultation_types = models.CharField(max_length=20, choices=CONSULTATION_TYPES, default='book_call')
    price_per_minute = models.DecimalField(max_digits=10, decimal_places=2)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    total_reviews = models.IntegerField(default=0)
    is_available = models.BooleanField(default=True)
    profile_image = models.ImageField(upload_to='astrologer_profiles/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-rating', '-total_reviews']

    def __str__(self):
        return self.name


class AstrologerAvailability(models.Model):
    astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='availabilities')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)

    class Meta:
        unique_together = ['astrologer', 'date', 'start_time']
        ordering = ['date', 'start_time']

    def __str__(self):
        return f"{self.astrologer.name} - {self.date} {self.start_time}"


class TimeSlot(models.Model):
    TIME_PERIODS = [
        ('morning', 'Morning'),
        ('afternoon', 'Afternoon'),
        ('evening', 'Evening'),
    ]

    astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='time_slots')
    date = models.DateField()
    time = models.TimeField()
    period = models.CharField(max_length=20, choices=TIME_PERIODS)
    is_booked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['astrologer', 'date', 'time']
        ordering = ['date', 'time']

    def __str__(self):
        return f"{self.astrologer.name} - {self.date} {self.time} ({self.period})"


class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('payment_failed', 'Payment Failed'),
    ]

    CONSULTATION_TYPES = [
        ('speak_now', 'Speak Now'),
        ('book_call', 'Book a Call'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking_reference = models.CharField(max_length=20, unique=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='bookings')
    astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='bookings')
    language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name='bookings')
    topic = models.ForeignKey(ConsultationTopic, on_delete=models.PROTECT, related_name='bookings')
    time_slot = models.ForeignKey(TimeSlot, on_delete=models.PROTECT, related_name='bookings', blank=True, null=True)
    consultation_type = models.CharField(max_length=20, choices=CONSULTATION_TYPES)
    duration_minutes = models.IntegerField(default=30)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_id = models.CharField(max_length=100, blank=True, null=True)
    payment_completed_at = models.DateTimeField(blank=True, null=True)
    contact_phone = models.CharField(max_length=20, blank=True, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.booking_reference} - {self.user.email}"

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = f"BK{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)


class BookingHistory(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='history')
    status = models.CharField(max_length=20)
    notes = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    changed_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-changed_at']

    def __str__(self):
        return f"{self.booking.booking_reference} - {self.status}"


class VideoCall(models.Model):
    CALL_STATUS = [
        ('initiated', 'Initiated'),
        ('ringing', 'Ringing'),
        ('connected', 'Connected'),
        ('ended', 'Ended'),
        ('rejected', 'Rejected'),
        ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='video_calls', null=True, blank=True)
    astrologer = models.ForeignKey(Astrologer, on_delete=models.CASCADE, related_name='video_calls')
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='video_calls')
    channel_name = models.CharField(max_length=100, unique=True)
    agora_token = models.TextField()
    status = models.CharField(max_length=20, choices=CALL_STATUS, default='initiated')
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    # updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.channel_name} - {self.status}"
