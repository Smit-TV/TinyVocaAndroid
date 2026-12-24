"""What JsFrontEnd.kt does on the phone, on a PC: the JavaScript front ends (app/src/main/assets/js) in Node.js, in a box without network
or the home folder. tvf.js.run is replaced by run(language, text); one Node.js for each language is kept."""
import atexit
import json
import subprocess
from pathlib import Path

JS = Path(__file__).resolve().parents[1] / "app/src/main/assets/js"
SCRIPT = """delete globalThis.module; const fs = require("fs"), vm = require("vm"), [l] = process.argv.slice(1);
    for (const f of [l + "/normalize.js", l + "/g2p.js", "tvf.js"]) vm.runInThisContext(fs.readFileSync("/js/" + f, "utf8"));
    require("readline").createInterface({input: process.stdin}).on("line", (t) => {
      let answer; try { answer = {out: tvfRead(l, JSON.parse(t))}; } catch (e) { answer = {error: String(e)}; }
      process.stdout.write(JSON.stringify(answer) + "\\n"); });"""
BOX = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin",
       "--dev", "/dev", "--proc", "/proc", "--ro-bind", str(JS), "/js", "--unshare-all", "--die-with-parent", "--clearenv", "--chdir", "/"]
_running = {}


def run(language: str, text: str) -> str:
    process = _running.get(language)
    if process is None:
        process = _running[language] = subprocess.Popen([*BOX, "/usr/bin/node", "-e", SCRIPT, language], stdin=subprocess.PIPE,
                                                        stdout=subprocess.PIPE, text=True, encoding="utf-8")
        atexit.register(process.kill)
    process.stdin.write(json.dumps(text) + "\n")
    process.stdin.flush()
    answer = json.loads(process.stdout.readline())
    if "error" in answer:
        raise RuntimeError(answer["error"])
    return answer["out"]
