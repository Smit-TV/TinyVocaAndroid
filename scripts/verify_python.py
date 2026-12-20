"""Check the bundled Python libraries against the SHA-256 in their pip RECORD files: every file the
app ships from a published package must be byte-identical to it. Files the build leaves out (training,
export and test code) are allowed to be missing. Used when building without the add-on.
    python3 scripts/verify_python.py app/src/main/python"""
import base64, csv, hashlib, sys
from pathlib import Path

# Files deliberately replaced by Tiny Voca Fast for Android (see SECURITY.md)
REPLACED = {"espeakng_loader/__init__.py"}

root = Path(sys.argv[1])
bad, checked, missing = [], 0, 0
for record in sorted(root.glob("*.dist-info/RECORD")):
    for row in csv.reader(record.open(encoding="utf-8")):
        if len(row) < 2 or not row[1] or ".dist-info/" in row[0] or row[0].endswith(".pyc") or row[0].startswith(".."):
            continue
        path = root / row[0]
        if not path.exists():
            missing += 1
            continue
        algo, _, want = row[1].partition("=")
        got = base64.urlsafe_b64encode(hashlib.new(algo, path.read_bytes()).digest()).rstrip(b"=").decode()
        checked += 1
        if got != want and row[0] not in REPLACED:
            bad.append(row[0])
print(f"{checked} files match their published packages ({missing} left out by the build)")
if bad:
    print("changed:", *bad, sep="\n  ")
    sys.exit(1)
