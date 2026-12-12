from django.contrib import admin
from .models import (
    CustomUser, Language, ConsultationTopic,
    Astrologer, AstrologerAvailability, TimeSlot, Booking, BookingHistory,VideoCall
)


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'phone', 'is_active', 'is_staff']
    list_filter = ['is_active', 'is_staff', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name', 'phone']


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ['name', 'code']
    search_fields = ['name', 'code']


@admin.register(ConsultationTopic)
class ConsultationTopicAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name', 'description']


@admin.register(Astrologer)
class AstrologerAdmin(admin.ModelAdmin):
    list_display = ['name', 'experience_years', 'price_per_minute', 'rating', 'total_reviews', 'is_available']
    list_filter = ['is_available', 'consultation_types', 'created_at']
    search_fields = ['name', 'bio']
    filter_horizontal = ['languages']
    raw_id_fields = ['user']


@admin.register(AstrologerAvailability)
class AstrologerAvailabilityAdmin(admin.ModelAdmin):
    list_display = ['astrologer', 'date', 'start_time', 'end_time', 'is_available']
    list_filter = ['is_available', 'date']
    raw_id_fields = ['astrologer']


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ['astrologer', 'date', 'time', 'period', 'is_booked']
    list_filter = ['period', 'is_booked', 'date']
    raw_id_fields = ['astrologer']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_reference', 'user', 'astrologer', 'language', 'status', 'amount', 'created_at']
    list_filter = ['status', 'consultation_type', 'created_at']
    search_fields = ['booking_reference', 'user__email']
    raw_id_fields = ['user', 'astrologer', 'language', 'topic', 'time_slot']


@admin.register(BookingHistory)
class BookingHistoryAdmin(admin.ModelAdmin):
    list_display = ['booking', 'status', 'changed_at', 'changed_by']
    list_filter = ['status', 'changed_at']
    raw_id_fields = ['booking', 'changed_by']





@admin.register(VideoCall)
class VideoCallAdmin(admin.ModelAdmin):
    list_display = ['id', 'channel_name', 'astrologer', 'user', 'status', 'duration_seconds', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['channel_name', 'astrologer__name', 'user__email']
    raw_id_fields = ['booking', 'astrologer', 'user']
    readonly_fields = ['id', 'channel_name', 'agora_token', 'created_at']






