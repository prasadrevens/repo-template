import os
import time

ROOT = "/data/uploads/tmp"


def main():
    limit = time.time() - 86400
    for name in os.listdir(ROOT):
        path = os.path.join(ROOT, name)
        if os.path.isfile(path) and os.path.getmtime(path) < limit:
            os.remove(path)


if __name__ == "__main__":
    main()
