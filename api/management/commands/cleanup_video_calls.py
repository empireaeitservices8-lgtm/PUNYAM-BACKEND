from django.core.management.base import BaseCommand
from django.db.models import Count
from api.models import VideoCall


class Command(BaseCommand):
    help = 'Clean up duplicate video calls and update channel names to new format'

    def handle(self, *args, **options):
        # Find bookings with multiple video calls
        dupes = VideoCall.objects.values('booking_id').annotate(
            count=Count('id')
        ).filter(count__gt=1, booking_id__isnull=False)

        self.stdout.write(f"Found {dupes.count()} bookings with duplicate video calls")

        for row in dupes:
            booking_id = row['booking_id']
            video_calls = VideoCall.objects.filter(
                booking_id=booking_id
            ).order_by('-created_at')

            self.stdout.write(f"\nProcessing booking {booking_id}: {video_calls.count()} video calls")

            # Keep the newest one
            keep = video_calls.first()
            if not keep:
                self.stdout.write(f"  No video calls found, skipping")
                continue

            self.stdout.write(f"  Keeping: {keep.id} - {keep.channel_name} - {keep.created_at}")

            # Update channel name to new format if needed
            new_channel_name = f"call_{booking_id}"
            if keep.channel_name != new_channel_name:
                old_channel = keep.channel_name
                keep.channel_name = new_channel_name
                keep.save()
                self.stdout.write(f"  Updated channel: {old_channel} -> {new_channel_name}")
            else:
                self.stdout.write(f"  Channel already correct: {keep.channel_name}")

            # Delete the rest
            to_delete = video_calls.exclude(pk=keep.pk)
            for vc in to_delete:
                self.stdout.write(f"  Deleting: {vc.id} - {vc.channel_name} - {vc.created_at}")
            to_delete.delete()

        # Also update any single video calls with old channel name format
        old_format_calls = VideoCall.objects.filter(
            booking_id__isnull=False,
            channel_name__regex=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        )

        self.stdout.write(f"\nFound {old_format_calls.count()} single video calls with old channel format")

        for vc in old_format_calls:
            new_channel_name = f"call_{vc.booking_id}"
            self.stdout.write(f"Updating {vc.id}: {vc.channel_name} -> {new_channel_name}")
            vc.channel_name = new_channel_name
            vc.save()

        self.stdout.write(self.style.SUCCESS("\nCleanup complete!"))
