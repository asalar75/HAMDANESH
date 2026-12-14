from django.core.management.base import BaseCommand

from apps.rbac.services.seed import seed_catalog


class Command(BaseCommand):
    help = "Seed the RBAC role/permission catalog (idempotent; creates no users or user grants)."

    def handle(self, *args, **options):
        result = seed_catalog()
        self.stdout.write(
            f"roles+{result.roles_created} permissions+{result.permissions_created} "
            f"grants+{result.grants_created} drift={len(result.drift)}"
        )
