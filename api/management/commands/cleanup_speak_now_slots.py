from django.core.management.base import BaseCommand
from api.models import Booking


class Command(BaseCommand):
    help = 'Clear time_slot from speak_now bookings that incorrectly have a time_slot'

    def handle(self, *args, **options):
        # Find speak_now bookings with a time_slot
        speak_now_with_slots = Booking.objects.filter(
            consultation_type='speak_now',
            time_slot__isnull=False
        )

        count = speak_now_with_slots.count()
        self.stdout.write(f"Found {count} speak_now bookings with time_slot")

        for booking in speak_now_with_slots:
            self.stdout.write(f"Clearing time_slot from booking {booking.booking_reference}")
            booking.time_slot = None
            booking.save()

        self.stdout.write(self.style.SUCCESS(f"Cleared time_slot from {count} speak_now bookings"))
