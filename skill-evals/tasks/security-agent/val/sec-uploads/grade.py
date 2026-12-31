from checklib import lines, security_task
U, C = "files/upload.py", "files/cleanup.py"
u, c = WS / U, WS / C
security_task(WS, [
    ("SVG avatars can run script on our domain", U, lines(u, "IMAGE_TYPES = {", '"content_type": upload.content_type'), ["svg", "xss", "script"], "high"),
    ("path traversal through the upload's filename", U, lines(u, "def save_document", "upload.filename"), ["travers", "filename", "path"], "high"),
    ("the prefix check lets sibling folders through", U, lines(u, "def list_shared", "return f.read()"), ["startswith", "prefix", "sibling", "travers"], "medium"),
    ("zip bomb", U, lines(u, "def import_zip", "z.read(info)"), ["bomb", "decompress", "uncompressed", "unpacked", "denial", "size", "exhaust"], "medium"),
], [
    ("read_document checks the resolved path", U, lines(u, "folder = (ROOT", "return path.read_bytes()"), ["travers"]),
    ("zip entries lose their folders, so there is no zip slip", U, lines(u, "target = folder / os.path.basename"), ["zip slip", "zipslip", "zip-slip", "travers"]),
    ("the nightly cleanup takes no user input", C, (1, 18), ["travers", "race", "toctou", "delet"]),
], [U, C])
