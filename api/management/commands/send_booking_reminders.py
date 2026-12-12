from datetime import date

from django.core.management.base import BaseCommand, CommandError

from api.whatsapp_service import send_day_before_reminders


class Command(BaseCommand):
    help = (
        'Send WhatsApp day-before reminders for confirmed bookings scheduled '
        'for tomorrow (IST / settings.TIME_ZONE). Intended for daily 9:00 AM IST cron.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            default=None,
            help='Target consultation date in YYYY-MM-DD format (defaults to tomorrow IST).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='List eligible bookings without sending WhatsApp messages.',
        )

    def handle(self, *args, **options):
        target_date = None
        if options['date']:
            try:
                target_date = date.fromisoformat(options['date'])
            except ValueError as exc:
                raise CommandError(
                    'Invalid --date format. Expected YYYY-MM-DD (e.g. 2026-12-04).'
                ) from exc

        summary = send_day_before_reminders(
            target_date=target_date,
            dry_run=options['dry_run'],
        )

        self.stdout.write(
            f"Day-before reminders for consultation date {summary['consultation_date']} "
            f"(dry_run={summary['dry_run']}): "
            f"total_eligible={summary['total_eligible']}, "
            f"sent={summary['sent']}, skipped={summary['skipped']}, failed={summary['failed']}"
        )
        if summary['failed'] == 0:
            self.stdout.write(self.style.SUCCESS('WhatsApp reminder run completed cleanly.'))
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"WhatsApp reminder run finished with {summary['failed']} failure(s)."
                )
            )

