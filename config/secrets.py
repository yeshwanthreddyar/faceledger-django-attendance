"""Generate a per-installation development signing key without shipping a default."""
import os
from django.core.management.utils import get_random_secret_key


def local_django_key(base_dir):
    path = base_dir / ".local" / "django.key"
    path.parent.mkdir(mode=0o700, exist_ok=True)
    try:
        with open(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8") as output:
            key = get_random_secret_key()
            output.write(key)
            return key
    except FileExistsError:
        value = path.read_text(encoding="utf-8").strip()
        if not value:
            raise RuntimeError("The local signing key is empty. Restore the original key or start again with a new one.")
        return value
