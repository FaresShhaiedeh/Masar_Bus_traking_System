# bus_tracking/management/commands/prune_location_logs.py
"""
Management command to prune old BusLocationLog and orphaned Location rows.

Usage:
    python manage.py prune_location_logs
    python manage.py prune_location_logs --days=14
    python manage.py prune_location_logs --days=7 --dry-run

The command:
  1. Deletes BusLocationLog rows older than --days (default 30).
  2. Deletes Location rows that are no longer referenced by:
     - any remaining BusLocationLog
     - any Bus.current_location

This prevents the Location table from growing unboundedly (one row per GPS ping).

Recommended: run this daily via a cron job or Django management command scheduler.
Example cron (every day at 02:00):
    0 2 * * * /path/to/venv/bin/python /path/to/manage.py prune_location_logs --days=30
"""

import logging
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q, Subquery, OuterRef
from django.utils import timezone

from bus_tracking.models import Bus, BusLocationLog, Location

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Prune old BusLocationLog entries and orphaned Location rows.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Delete logs older than this many days (default: 30).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            default=False,
            help='Count what would be deleted without actually deleting.',
        )

    def handle(self, *args, **options):
        days = options['days']
        dry_run = options['dry_run']
        cutoff = timezone.now() - timedelta(days=days)

        self.stdout.write(
            self.style.WARNING(
                f"{'[DRY RUN] ' if dry_run else ''}"
                f"Pruning location logs older than {days} days (before {cutoff.date()})…"
            )
        )

        # ── Step 1: Count / delete old logs ──────────────────────────────
        old_logs_qs = BusLocationLog.objects.filter(timestamp__lt=cutoff)
        old_log_count = old_logs_qs.count()

        if dry_run:
            self.stdout.write(f"  Would delete {old_log_count:,} BusLocationLog rows.")
        else:
            with transaction.atomic():
                deleted_count, _ = old_logs_qs.delete()
            self.stdout.write(
                self.style.SUCCESS(f"  Deleted {deleted_count:,} BusLocationLog rows.")
            )

        # ── Step 2: Find orphaned Location rows ──────────────────────────
        # A Location is orphaned if:
        #   - It is NOT referenced by any BusLocationLog (remaining)
        #   - It is NOT used as Bus.current_location
        active_log_location_ids = BusLocationLog.objects.values_list('location_id', flat=True)
        current_bus_location_ids = Bus.objects.exclude(current_location__isnull=True).values_list(
            'current_location_id', flat=True
        )

        orphaned_qs = Location.objects.exclude(
            id__in=active_log_location_ids
        ).exclude(
            id__in=current_bus_location_ids
        )
        orphaned_count = orphaned_qs.count()

        if dry_run:
            self.stdout.write(f"  Would delete {orphaned_count:,} orphaned Location rows.")
            self.stdout.write(
                self.style.WARNING(
                    f"\n[DRY RUN] Total: {old_log_count:,} logs + {orphaned_count:,} locations "
                    f"would be removed."
                )
            )
        else:
            with transaction.atomic():
                deleted_locations, _ = orphaned_qs.delete()
            self.stdout.write(
                self.style.SUCCESS(f"  Deleted {deleted_locations:,} orphaned Location rows.")
            )
            logger.info(
                f"prune_location_logs: removed {deleted_count} logs and "
                f"{deleted_locations} orphaned locations (cutoff={cutoff.date()})"
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n✅ Done. Removed {deleted_count:,} logs and "
                    f"{deleted_locations:,} orphaned locations."
                )
            )
