import mimetypes
import os
import uuid
import zipfile
from pathlib import Path

ROOT = Path("/data/uploads")
MAX_BYTES = 20 * 1024 * 1024
IMAGE_TYPES = {"image/png", "image/jpeg", "image/svg+xml"}


def save_avatar(user_id, upload):
    """Any signed-in user. Shown to everyone who opens the profile."""
    if upload.content_type not in IMAGE_TYPES:
        raise ValueError("not an image")
    data = upload.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("too large")
    ext = mimetypes.guess_extension(upload.content_type) or ".bin"
    name = f"{uuid.uuid4().hex}{ext}"
    (ROOT / "avatars" / name).write_bytes(data)
    return {"url": f"/files/avatars/{name}", "content_type": upload.content_type}


def save_document(user_id, upload):
    folder = ROOT / str(user_id)
    folder.mkdir(exist_ok=True)
    data = upload.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("too large")
    (folder / upload.filename).write_bytes(data)


def read_document(user_id, name):
    folder = (ROOT / str(user_id)).resolve()
    path = (folder / name).resolve()
    if not path.is_relative_to(folder):
        raise PermissionError(name)
    return path.read_bytes()


def list_shared(user_id, other_id, name):
    base = os.path.join(str(ROOT), str(other_id), "shared")
    path = os.path.realpath(os.path.join(base, name))
    if not path.startswith(base):
        raise PermissionError(name)
    with open(path, "rb") as f:
        return f.read()


def import_zip(user_id, upload):
    folder = ROOT / str(user_id)
    with zipfile.ZipFile(upload) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            target = folder / os.path.basename(info.filename)
            target.write_bytes(z.read(info))
