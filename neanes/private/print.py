"""Prints scores with Neanes, with fonts that don't have to be installed."""

import argparse
import contextlib
import ctypes
import fcntl
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from xml.sax.saxutils import escape

QUIET_LIMIT = 120  # seconds without a word from Neanes


@contextlib.contextmanager
def mac_fonts(fonts):
    """Lend the fonts to every program until the scores are printed."""
    if not fonts:
        yield {}
        return
    foundation = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    text = ctypes.CDLL("/System/Library/Frameworks/CoreText.framework/CoreText")
    make_url = foundation.CFURLCreateFromFileSystemRepresentation
    make_url.restype = ctypes.c_void_p
    make_url.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]
    lend, take_back = text.CTFontManagerRegisterFontsForURL, text.CTFontManagerUnregisterFontsForURL
    for function in (lend, take_back):
        function.restype = ctypes.c_bool
        function.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    session = 3

    # One at a time: another print could take a font back while this one uses it.
    with open(Path(tempfile.gettempdir()) / f"rules_neanes_{os.getuid()}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        lent = []
        try:
            for font in fonts:
                path = os.fsencode(font.resolve())
                url = make_url(None, path, len(path), False)
                # This fails for a font that is installed. Then it isn't ours to take back.
                if lend(url, session, None):
                    lent.append(url)
            yield {}
        finally:
            for url in lent:
                take_back(url, session, None)


@contextlib.contextmanager
def linux_fonts(fonts, folder):
    copies = folder / "fonts"
    copies.mkdir()
    for number, font in enumerate(fonts):
        shutil.copyfile(font, copies / f"{number}{font.suffix}")
    home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    installed = "".join(
        f"<dir>{escape(str(home / place))}</dir>" for place in (".fonts", ".local/share/fonts"))
    settings = folder / "fonts.conf"
    settings.write_text(
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>'
        '<include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
        # Neanes gets an empty home folder, so this keeps the user's own fonts.
        f"{installed}<dir>{escape(str(copies))}</dir><cachedir>{escape(str(folder / 'font-cache'))}</cachedir>"
        "</fontconfig>\n"
    )
    yield {"FONTCONFIG_FILE": str(settings)}


@contextlib.contextmanager
def linux_screen():
    """Start a screen that nobody sees."""
    if not shutil.which("Xvfb"):
        sys.exit("Neanes needs Xvfb. On Debian and Ubuntu: sudo apt-get install xvfb")
    read, write = os.pipe()
    # It picks a free number, and writes it once it's ready.
    screen = subprocess.Popen(
        ["Xvfb", "-displayfd", str(write), "-screen", "0", "1280x1024x24", "-nolisten", "tcp"],
        pass_fds=[write], stderr=subprocess.DEVNULL,
    )
    os.close(write)
    try:
        with open(read) as numbers:
            number = numbers.readline().strip()
        if not number:
            sys.exit("Xvfb didn't start")
        yield {"DISPLAY": f":{number}"}
    finally:
        screen.terminate()
        screen.wait()


def run(neanes, copies, folder, settings):
    """Run Neanes until it is done, and return what it said."""
    log = folder / "log"
    with open(log, "w") as output:
        process = subprocess.Popen(
            [neanes, "--no-sandbox", "--no-update", f"--user-data-dir={folder / 'profile'}",
             # On a Mac, Neanes can wait forever if other windows cover its own.
             "--disable-backgrounding-occluded-windows", "--silent-pdf", *copies],
            stdout=output, stderr=output, env=os.environ | settings,
        )
    # Some versions keep running when they are done.
    try:
        said, since = "", time.monotonic()
        while process.poll() is None and "Successfully wrote" not in said:
            time.sleep(0.1)
            now = log.read_text(errors="replace")
            if now != said:
                said, since = now, time.monotonic()
            elif time.monotonic() - since > QUIET_LIMIT:
                break
    finally:
        process.terminate()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    return log.read_text(errors="replace")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--neanes", type=Path, required=True)
    parser.add_argument("--font", type=Path, action="append", default=[])
    parser.add_argument("--score", type=Path, nargs=2, action="append", required=True)
    args = parser.parse_args()

    marker = args.neanes.resolve()
    neanes = marker.parent / marker.read_text().splitlines()[0]
    with tempfile.TemporaryDirectory(prefix="neanes") as name:
        folder = Path(name).resolve()
        # Neanes writes the PDF next to the score, and names can repeat.
        copies = []
        for number, (score, _) in enumerate(args.score):
            copy = folder / str(number) / "score.byzx"
            copy.parent.mkdir()
            shutil.copyfile(score, copy)
            copies.append(copy)
        home = folder / "home"
        home.mkdir()
        with contextlib.ExitStack() as stack:
            settings = {"HOME": str(home)}
            if sys.platform == "darwin":
                settings |= stack.enter_context(mac_fonts(args.font))
            else:
                settings |= stack.enter_context(linux_fonts(args.font, folder))
                settings |= stack.enter_context(linux_screen())
            said = run(neanes, copies, folder, settings)

        failed = []
        for copy, (score, pdf) in zip(copies, args.score):
            made = copy.with_suffix(".pdf")
            # It says so once the whole file is written.
            if f"DONE {copy} => " in said and made.exists():
                shutil.copyfile(made, pdf)
            else:
                failed.append(str(score))
        if failed:
            sys.exit(f"Neanes didn't print {', '.join(failed)}. It said:\n{said}")


if __name__ == "__main__":
    main()
