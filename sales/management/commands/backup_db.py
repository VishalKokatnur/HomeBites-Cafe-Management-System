import sqlite3
import subprocess
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Save a dated database backup in ./backups (keeps the newest 30). Run daily."

    def handle(self, *args, **opts):
        out = settings.BASE_DIR / "backups"
        out.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        db = settings.DATABASES["default"]
        if db["ENGINE"].endswith("sqlite3"):
            target = out / f"db_{stamp}.sqlite3"
            src, dst = sqlite3.connect(str(db["NAME"])), sqlite3.connect(str(target))
            with dst:
                src.backup(dst)      # safe snapshot even while the app is in use
            src.close()
            dst.close()
        else:
            target = out / f"db_{stamp}.sql"
            env = {"PGPASSWORD": db["PASSWORD"], "PATH": "/usr/bin:/usr/local/bin"}
            with open(target, "wb") as f:
                r = subprocess.run(["pg_dump", "-h", db["HOST"], "-p", str(db["PORT"]),
                                    "-U", db["USER"], db["NAME"]], stdout=f, env=env)
            if r.returncode:
                raise CommandError("pg_dump failed")
        for old in sorted(out.glob("db_*"))[:-30]:   # keep the latest 30 only
            old.unlink()
        self.stdout.write(self.style.SUCCESS(f"Backup saved: {target}"))