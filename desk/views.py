from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from . import face
from .models import Attendance, Enrollment


@never_cache
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
@never_cache
@require_GET
def dashboard(request):
    today = timezone.localdate()
    records = Attendance.objects.filter(person=request.user)
    week_from = today - timedelta(days=today.weekday())
    dates = [week_from + timedelta(days=i) for i in range(7)]
    present = set(records.filter(day__range=(dates[0], dates[-1])).values_list("day", flat=True))
    return render(request, "dashboard.html", {
        "history": records[:10],
        "checked": records.filter(day=today).first(),
        "enrolled": Enrollment.objects.filter(person=request.user).exists(),
        "today": today,
        "recent_count": sum(day in present for day in dates),
        "week_days": [{"date": day, "present": day in present, "today": day == today} for day in dates],
    })


def _record(request, method):
    _, created = Attendance.objects.get_or_create(
        person=request.user, day=timezone.localdate(), defaults={"method": method}
    )
    if created:
        messages.success(request, "Check-in recorded. You’re all set for today.")
    else:
        messages.info(request, "You’re already checked in today. Your first record was kept.")
    return redirect("dashboard")


@login_required
@require_POST
def enroll(request):
    if request.POST.get("consent") != "yes":
        messages.error(request, "Please confirm that this is your own face and that enrollment is your choice.")
        return redirect("dashboard")
    try:
        token = face.seal(face.feature(request.FILES.get("photo")))
        Enrollment.objects.update_or_create(person=request.user, defaults={"encrypted_template": token})
        messages.success(request, "Face template saved. The original photo was not retained.")
    except (face.InputError, face.EngineUnavailable) as error:
        messages.error(request, str(error))
    return redirect("dashboard")


@login_required
@require_POST
def face_checkin(request):
    if Attendance.objects.filter(person=request.user, day=timezone.localdate()).exists():
        messages.info(request, "You’re already checked in today. Your first record was kept.")
        return redirect("dashboard")
    enrollment = Enrollment.objects.filter(person=request.user).first()
    if not enrollment:
        messages.error(request, "Face check-in requires your optional enrollment. Manual check-in is available instead.")
        return redirect("dashboard")
    try:
        sample = face.feature(request.FILES.get("photo"))
        if face.verify(enrollment.encrypted_template, sample):
            return _record(request, Attendance.Method.SELF_CHECK)
        messages.error(request, "The photo did not match your template. Try different lighting or check in manually.")
    except (face.InputError, face.EngineUnavailable) as error:
        messages.error(request, str(error))
    return redirect("dashboard")


@login_required
@require_POST
def manual_checkin(request):
    return _record(request, Attendance.Method.MANUAL)


@login_required
@require_POST
def revoke(request):
    Enrollment.objects.filter(person=request.user).delete()
    messages.success(request, "Your face template was removed. Your dated attendance records are unchanged.")
    return redirect("dashboard")
