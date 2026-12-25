"""Runtime guard for the text front ends (third-party code from Hugging Face).

Installed once, before any front end is imported, with sys.addaudithook: a hook cannot be removed,
so no front end can undo it. Inside the app's Python:
* no network at all (voices are downloaded by the Kotlin side, never by Python);
* no programs started (subprocess, os.system, exec*, spawn*, fork);
* native libraries only from the allowed list (eSpeak NG and libc, which phonemizer loads);
* files written only inside the app's own folders (TVF_WRITABLE, separated by os.pathsep).
A blocked action raises PermissionError and is logged; the text piece is skipped, the app goes on."""
import os
import sys

_BLOCKED_PREFIXES = ("socket.", "http.", "urllib.", "ftplib.", "smtplib.", "poplib.", "imaplib.", "nntplib.",
                     "telnetlib.", "webbrowser.", "subprocess.", "os.exec", "os.spawn", "os.posix_spawn")
_BLOCKED = {"os.system", "os.fork", "os.forkpty", "os.startfile", "pty.spawn", "os.kill", "os.killpg"}
_LIBRARIES = {"libespeak-ng.so", "libespeak-arz.so", "libc.so", "libc.so.6", "libm.so", "libdl.so"}
_installed = False
_writable = ()
blocked = []  # (event, detail) for the log


def _deny(event, detail):
    blocked.append((event, str(detail)[:200]))
    raise PermissionError(f"Tiny Voca Fast blocked {event}: {str(detail)[:200]}")


def _inside(path, dir_fd=None):
    try:
        path = os.fsdecode(path)
        if dir_fd is not None and not os.path.isabs(path):
            path = os.path.join(os.readlink(f"/proc/self/fd/{dir_fd}"), path)
        real = os.path.realpath(path)
    except (TypeError, ValueError):
        return False
    return any(real == w or real.startswith(w + os.sep) for w in _writable)


def _hook(event, args):
    if event in _BLOCKED or event.startswith(_BLOCKED_PREFIXES):
        _deny(event, args)
    elif event == "ctypes.dlopen":
        name = args[0] if args else None
        if name is None:
            return
        name = os.fsdecode(name); base = os.path.basename(name)
        if base in _LIBRARIES:
            return
        # phonemizer loads a private copy of eSpeak NG (libespeak-ng.so.<version>) from its temp folder
        if base.startswith("libespeak-ng.so") and (name == os.environ.get("TVF_ESPEAK_LIB") or _inside(name)):
            return
        _deny(event, name)
    elif event == "open":
        path, mode = args[0], args[1]
        if isinstance(path, int):
            return
        flags = args[2] if len(args) > 2 else 0
        writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or \
                 (mode is None and isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
        if writes and not _inside(path):
            _deny(event, path)
    elif event in _PATH_EVENTS:
        where, fd_at = _PATH_EVENTS[event]
        path = args[where] if len(args) > where else None
        dir_fd = args[fd_at] if fd_at is not None and len(args) > fd_at else None
        if isinstance(path, (str, bytes, os.PathLike)) and not _inside(path, dir_fd if isinstance(dir_fd, int) else None):
            _deny(event, path)


# event: (index of the path it changes, index of its dir_fd or None); for a copy or move, where it goes
_PATH_EVENTS = {"os.remove": (0, 1), "os.rmdir": (0, 1), "os.mkdir": (0, 2), "os.rename": (1, 3), "os.chmod": (0, 2),
                "os.truncate": (0, None), "os.symlink": (1, 2), "os.link": (1, 3), "os.chown": (0, 3),
                "os.utime": (0, 3), "shutil.rmtree": (0, 2), "shutil.copyfile": (1, None), "shutil.move": (1, None)}


def install():
    """Install the guard (idempotent). TVF_WRITABLE: the folders Python may write in."""
    global _installed, _writable
    if _installed:
        return
    import tempfile
    folders = [p for p in os.environ.get("TVF_WRITABLE", "").split(os.pathsep) if p] + [tempfile.gettempdir()]
    _writable = tuple(sorted({os.path.realpath(p) for p in folders}))
    sys.dont_write_bytecode = True  # the app's Python sources are read-only; no __pycache__ beside them
    sys.addaudithook(_hook)
    _installed = True
