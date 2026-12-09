from django.conf import settings
from django.db import models
from django.db.models import UniqueConstraint


class Enrollment(models.Model):
    person = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    encrypted_template = models.BinaryField(editable=False)
    consented_on = models.DateTimeField(auto_now=True)


class Attendance(models.Model):
    class Method(models.TextChoices):
        SELF_CHECK = "face", "Face self-check"
        MANUAL = "manual", "Manual check-in"

    person = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    day = models.DateField()
    recorded_on = models.DateTimeField(auto_now_add=True)
    method = models.CharField(max_length=6, choices=Method.choices)

    class Meta:
        ordering = ["-day", "-recorded_on"]
        constraints = [UniqueConstraint(fields=["person", "day"], name="one_attendance_per_day")]
