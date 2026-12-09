"""Offline, claimed-identity facial similarity for this local demo."""
from functools import lru_cache
from io import BytesIO
import math
import os
from threading import Lock

from cryptography.fernet import Fernet, InvalidToken
import cv2
from django.conf import settings
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


class InputError(ValueError):
    pass


class EngineUnavailable(RuntimeError):
    pass


MAX_UPLOAD = 2 * 1024 * 1024
MAX_PIXELS = 8 * 1024 * 1024
FEATURE_COUNT = 128
# An illustrative conservative cut-off; not a measured operating point.
DEMO_COSINE_MIN = 0.55
_lock = Lock()


@lru_cache(maxsize=1)
def _load_networks():
    path = settings.BASE_DIR / "model-assets"
    try:
        detector = cv2.FaceDetectorYN.create(
            str(path / "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8, 0.3, 5000
        )
        recognizer = cv2.FaceRecognizerSF.create(
            str(path / "face_recognition_sface_2021dec_int8.onnx"), ""
        )
    except cv2.error as error:
        raise EngineUnavailable("The local OpenCV models could not load. Manual check-in is still available.") from error
    return detector, recognizer


def feature(upload) -> np.ndarray:
    if upload is None:
        raise InputError("Choose a JPEG or PNG portrait or take a camera snapshot first.")
    if upload.size > MAX_UPLOAD:
        raise InputError("The photo exceeds 2 MB. Try a smaller JPEG or PNG.")
    raw = upload.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise InputError("The photo exceeds 2 MB.")
    try:
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG")) as image:
            if image.width * image.height > MAX_PIXELS:
                raise InputError("The photo resolution is too high. Use fewer than 8 million pixels.")
            if min(image.width, image.height) < 96:
                raise InputError("Use an image of at least 96 × 96 pixels.")
            oriented = ImageOps.exif_transpose(image)
            oriented.thumbnail((768, 768), Image.Resampling.LANCZOS)
            bgr = cv2.cvtColor(np.asarray(oriented.convert("RGB")), cv2.COLOR_RGB2BGR)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise InputError("That file is not a readable JPEG or PNG.") from error
    try:
        with _lock:
            detector, recognizer = _load_networks()
            detector.setInputSize((bgr.shape[1], bgr.shape[0]))
            _, matches = detector.detect(bgr)
            if matches is None or len(matches) != 1:
                raise InputError("Use a clear, front-facing portrait with exactly one face.")
            if min(float(matches[0][2]), float(matches[0][3])) < 48:
                raise InputError("Move a little closer to the camera so the face is clear.")
            aligned = recognizer.alignCrop(bgr, matches[0])
            result = recognizer.feature(aligned).reshape(-1).astype("<f4")
    except cv2.error as error:
        raise EngineUnavailable("OpenCV could not process this photo. Try manual check-in.") from error
    norm = float(np.linalg.norm(result))
    if result.size != FEATURE_COUNT or not math.isfinite(norm) or norm < 1e-8:
        raise EngineUnavailable("OpenCV returned an invalid template. No face data was saved.")
    return result / norm


def _cipher() -> Fernet:
    # Keep the encryption key off the database and out of exported project source.
    key_path = settings.BASE_DIR / ".local" / "template.key"
    try:
        key = os.environ.get("FACELEDGER_TEMPLATE_KEY")
        if key is None:
            with _lock:
                key_path.parent.mkdir(mode=0o700, exist_ok=True)
                try:
                    key = key_path.read_bytes()
                except FileNotFoundError:
                    key = Fernet.generate_key()
                    try:
                        with open(os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as output:
                            output.write(key)
                    except FileExistsError:
                        key = key_path.read_bytes()
        return Fernet(key)
    except (OSError, ValueError) as error:
        raise EngineUnavailable("The local template key is unavailable. Use manual check-in or remove enrollment.") from error


def seal(vector: np.ndarray) -> bytes:
    return _cipher().encrypt(np.asarray(vector, dtype="<f4").tobytes())


def verify(encrypted_template: bytes, sample: np.ndarray) -> bool:
    try:
        original = np.frombuffer(_cipher().decrypt(bytes(encrypted_template)), dtype="<f4")
    except InvalidToken as error:
        raise EngineUnavailable("The saved template can no longer be opened. Remove it and enroll again if you wish.") from error
    if original.size != FEATURE_COUNT:
        raise EngineUnavailable("The template format has changed. Remove your old enrollment before retrying.")
    similarity = float(np.dot(original, sample))
    return math.isfinite(similarity) and similarity >= DEMO_COSINE_MIN
