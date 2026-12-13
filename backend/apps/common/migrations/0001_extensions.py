from django.contrib.postgres.operations import (
    BtreeGistExtension,
    CryptoExtension,
    TrigramExtension,
)
from django.db import migrations


class Migration(migrations.Migration):
    """Enables pgcrypto (gen_random_uuid fallback), pg_trgm (search) and btree_gist (booking)."""

    initial = True
    dependencies: list = []
    operations = [CryptoExtension(), TrigramExtension(), BtreeGistExtension()]
