from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.utils import timezone
from desk.models import Attendance


class Command(BaseCommand):
    help = "Create a fictional local demonstration account with three manual attendance records."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("The sample account is available only in Django DEBUG mode.")
        user, made = get_user_model().objects.get_or_create(username="demo", defaults={"first_name": "Demo"})
        if made:
            user.set_password("FaceLedger-Demo-42")
            user.save(update_fields=["password"])
        for i in (1, 2, 4):
            Attendance.objects.get_or_create(
                person=user, day=timezone.localdate() - timedelta(days=i), defaults={"method": "manual"}
            )
        self.stdout.write(self.style.SUCCESS("Sample history ready. If newly created: demo / FaceLedger-Demo-42"))
