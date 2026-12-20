"""Download the APK catalog's packages into build/voices (for samples and tests on the PC), checking
every file's SHA-256, with the add-on's own downloader."""
import json, os, sys
from pathlib import Path
os.environ.setdefault("TINY_VOCA_FAST_DATA", str(Path(__file__).parents[1] / "build/voices"))
sys.path.insert(0, str(Path.home() / ".config/linda/addons/tinyVocaFast/synthDrivers/_tinyVocaFast"))
import voicestore  # noqa: E402
voicestore._catalog = json.loads(Path(sys.argv[1]).read_text())["packages"]
for pid in sys.argv[2:] or voicestore._catalog:
    if not voicestore.isInstalled(pid):
        print("downloading", pid, flush=True)
        voicestore.install(pid)
