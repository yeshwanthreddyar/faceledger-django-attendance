import os
from io import BytesIO
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
import numpy as np
from PIL import Image
from . import face
from .models import Attendance, Enrollment


def image_upload():
    payload = BytesIO()
    Image.new("RGB", (240, 200), (241, 244, 236)).save(payload, "PNG")
    return SimpleUploadedFile("blank.png", payload.getvalue(), content_type="image/png")


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class WorkflowsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.owner = User.objects.create_user("owner", password="longer-local-test-pass")
        cls.other = User.objects.create_user("someone-else", password="longer-local-test-pass")

    def setUp(self):
        patcher = patch.dict(os.environ, {"FACELEDGER_TEMPLATE_KEY": Fernet.generate_key().decode()})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client.force_login(self.owner)
        self.vector = np.zeros(face.FEATURE_COUNT, dtype=np.float32)
        self.vector[0] = 1

    def test_login_registration_and_no_signup_elevation(self):
        self.client.logout()
        self.assertRedirects(self.client.get("/"), "/login/?next=/")
        self.assertContains(self.client.get("/login/"), "Welcome back.")
        self.assertContains(self.client.get("/register/"), "Create an account.")
        self.assertRedirects(self.client.post("/register/", {
            "username": "sample",
            "password1": "Local-example-registration-321",
            "password2": "Local-example-registration-321",
            "is_staff": True, "is_superuser": True,
        }), "/")
        user = get_user_model().objects.get(username="sample")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_non_loopback_denied_and_proxy_header_not_trusted(self):
        request = self.client.get("/", REMOTE_ADDR="192.0.2.1", HTTP_X_FORWARDED_FOR="127.0.0.1")
        self.assertEqual(request.status_code, 403)

    def test_manual_one_record_daily_and_private(self):
        Attendance.objects.create(person=self.other, day=timezone.localdate(), method="face")
        self.assertContains(self.client.get("/"), "No check-ins yet")
        for _ in range(2):
            self.assertRedirects(self.client.post(reverse("manual_checkin")), "/")
        record = Attendance.objects.get(person=self.owner)
        self.assertEqual(record.method, "manual")
        self.assertEqual(Attendance.objects.count(), 2)
        self.assertContains(self.client.get("/"), "Checked in today")

    def test_requires_csrf_and_post(self):
        self.assertEqual(self.client.get(reverse("manual_checkin")).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.owner)
        self.assertEqual(csrf.post(reverse("manual_checkin")).status_code, 403)

    def test_enrollment_is_explicit_and_blank_photo_is_rejected_by_real_yunet(self):
        self.assertContains(self.client.post(reverse("enroll"), follow=True), "Please confirm")
        self.assertContains(self.client.post(reverse("enroll"), {"consent": "yes", "photo": image_upload()}, follow=True), "exactly one face")
        self.assertFalse(Enrollment.objects.exists())

    def test_full_portrait_flow_with_synthetic_model_output(self):
        with patch("desk.face.feature", return_value=self.vector):
            r = self.client.post(reverse("enroll"), {"consent": "yes", "photo": image_upload()}, follow=True)
        self.assertContains(r, "The original photo was not retained.")
        saved = Enrollment.objects.get(person=self.owner)
        self.assertNotEqual(saved.encrypted_template, self.vector.tobytes())
        with patch("desk.face.feature", return_value=-self.vector):
            self.assertContains(self.client.post(reverse("face_checkin"), {"photo": image_upload()}, follow=True), "did not match")
        self.assertFalse(Attendance.objects.exists())
        with patch("desk.face.feature", return_value=self.vector):
            self.assertContains(self.client.post(reverse("face_checkin"), {"photo": image_upload()}, follow=True), "Check-in recorded")
        self.assertEqual(Attendance.objects.get(person=self.owner).method, "face")
        self.client.force_login(self.other)
        self.assertContains(self.client.post(reverse("face_checkin"), follow=True), "requires your optional enrollment")
        self.client.force_login(self.owner)
        self.assertContains(self.client.post(reverse("revoke"), follow=True), "Your face template was removed")
        self.assertFalse(Enrollment.objects.exists())
        self.assertEqual(Attendance.objects.count(), 1)

    def test_sface_bundled_model_computes_native_embedding(self):
        detector, recognizer = face._load_networks()
        input_image = np.random.default_rng(8).integers(0, 255, (112, 112, 3), dtype=np.uint8)
        output = recognizer.feature(input_image)
        self.assertEqual(output.size, face.FEATURE_COUNT)
        self.assertTrue(np.isfinite(output).all())

    def test_invalid_file_does_not_enroll(self):
        invalid = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        response = self.client.post(reverse("enroll"), {"consent": "yes", "photo": invalid}, follow=True)
        self.assertContains(response, "not a readable JPEG or PNG")
        self.assertFalse(Enrollment.objects.exists())

    def test_oversize_multipart_does_not_spool_to_disk(self):
        oversized = SimpleUploadedFile("large.png", b"0" * (3 * 1024 * 1024 + 1), content_type="image/png")
        response = self.client.post(reverse("enroll"), {"consent": "yes", "photo": oversized}, follow=True)
        self.assertContains(response, "Choose a smaller photo", status_code=413)
        self.assertFalse(Enrollment.objects.exists())
