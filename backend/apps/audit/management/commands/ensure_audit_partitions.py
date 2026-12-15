from django.core.management.base import BaseCommand

from apps.audit.services.partitions import ensure_partitions


class Command(BaseCommand):
    help = "Create missing monthly audit_events partitions (current month + N ahead). Idempotent."

    def add_arguments(self, parser):
        parser.add_argument("--months-ahead", type=int, default=3)

    def handle(self, *args, **opts):
        created = ensure_partitions(opts["months_ahead"])
        self.stdout.write(f"created={len(created)} {' '.join(created)}".strip())
