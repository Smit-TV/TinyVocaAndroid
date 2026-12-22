"""Security check of a text front end's Python code, before it is added to the app. Lists every line
that touches the network, runs programs, evaluates code, loads pickles/torch, writes or deletes files,
reads environment variables, or imports something outside the standard library and the app's own
packages; each listed line must then be read and explained in SOURCES.md. Exit 1 if anything is found.
Usage: audit_frontend.py DIR [DIR ...]"""
import re, sys
from pathlib import Path

RULES = [
    ("network", r"\b(urllib|requests|http\.client|httpx|socket|aiohttp|urlopen|hf_hub_download|snapshot_download|huggingface_hub|ftplib|smtplib|webbrowser)\b"),
    ("programs", r"\b(subprocess|os\.system|os\.popen|os\.exec\w*|os\.spawn\w*|pty|commands)\b"),
    ("code", r"(?<![\w.])(eval|exec|compile|__import__|importlib\.import_module|runpy|marshal\.loads?)\s*\("),
    ("pickle", r"\b(pickle|cPickle|dill|joblib\.load|torch\.load|np\.load\([^)]*allow_pickle\s*=\s*True|shelve)\b"),
    ("native", r"\b(ctypes|cffi|CDLL|LoadLibrary|dlopen)\b"),
    ("files", r"(open\([^)]*['\"][wax+]|\.write_text|\.write_bytes|os\.remove|os\.unlink|shutil\.rmtree|\.unlink\(|os\.rename|shutil\.(copy|move)|mkdir|tempfile)"),
    ("environment", r"\bos\.environ\b|\bgetenv\b"),
]
STD = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else set()
OWN = {"tvf", "dizione", "tiny_voca_ru", "tiny_vanya", "phonemizer", "num2words", "numpy", "segments", "attr", "attrs",
       "joblib", "espeakng_loader", "catt_tashkeel", "onnxruntime", "typing_extensions",
       "pypinyin", "java"}

found = 0
for root in sys.argv[1:]:
    for path in sorted(Path(root).rglob("*.py")):
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            code = line.split("#", 1)[0]
            hits = [name for name, rx in RULES if re.search(rx, code)]
            m = re.match(r"\s*(?:from|import)\s+([A-Za-z_]\w*)", code)
            if m and m.group(1) not in STD and m.group(1) not in OWN and not code.lstrip().startswith("from ."):
                hits.append(f"import {m.group(1)}")
            if hits:
                found += 1
                print(f"{path}:{n}: [{', '.join(hits)}] {line.strip()[:140]}")
print(f"{found} line(s) to read", file=sys.stderr)
sys.exit(1 if found else 0)
