from ipaddress import ip_address
from django.core.files.uploadhandler import MemoryFileUploadHandler
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.utils.datastructures import MultiValueDict


class LoopbackOnly:
    """This offline learning demo is not a remotely hosted attendance service."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Ignore X-Forwarded-For completely. Do not put the app behind a proxy.
        try:
            address = ip_address(request.META.get("REMOTE_ADDR", ""))
            local = address.is_loopback
        except ValueError:
            local = False
        if not local:
            return HttpResponseForbidden("FaceLedger is for local, loopback use only.")
        if request.method == "POST" and request.content_type == "multipart/form-data":
            try:
                length = int(request.META.get("CONTENT_LENGTH") or "")
            except ValueError:
                length = 0
            if not (0 < length <= MemoryOnlyUpload.request_limit):
                return render(request, "too-large.html", status=413)
        response = self.get_response(request)
        response["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        return response


class MemoryOnlyUpload(MemoryFileUploadHandler):
    """Reject oversized multipart transfers instead of spooling portraits to disk."""
    def handle_raw_input(self, input_data, META, content_length, boundary, encoding=None):
        if content_length is None or content_length > self.request_limit:
            return MultiValueDict(), MultiValueDict()
        return super().handle_raw_input(input_data, META, content_length, boundary, encoding)

    request_limit = 3 * 1024 * 1024
