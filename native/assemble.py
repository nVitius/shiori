#!/usr/bin/env python3
"""Rebuild the native companion from the exact revisions of the preview."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata

HERE = Path(__file__).resolve().parent
PLAYER = "ce90cbd9c75b7a642ebcfe39c8f352eaf89ee68c"

def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)

def export(tmp, url, rev, dest, *paths):
    checkout = tmp / "checkout"
    run("git", "init", "-q", checkout)
    run("git", "fetch", "-q", "--depth=1", url, rev, cwd=checkout)
    run("git", "archive", "-o", tmp / "files.tar", rev, *paths, cwd=checkout)
    dest.mkdir()
    run("tar", "-xf", tmp / "files.tar", "-C", dest)
    shutil.rmtree(checkout)

def fingerprint(directory):
    entries = []
    for path in directory.rglob("*"):
        if path.is_symlink():
            data = os.readlink(path).encode()
        elif path.is_file():
            data = path.read_bytes()
        else:
            continue
        name = unicodedata.normalize("NFC", path.relative_to(directory).as_posix())
        entries.append(hashlib.sha256(data).hexdigest() + "  " + name)
    return hashlib.sha256("\n".join(sorted(entries)).encode()).hexdigest()

def assemble(tmp, output):
    stage = tmp / "native"
    stage.mkdir()
    for name in ("REVISIONS.txt", "README.txt"):
        shutil.copy(HERE / name, stage)
    pins = dict(line.split() for line in (stage / "REVISIONS.txt").read_text().splitlines())
    player = tmp / "player"
    export(tmp, "https://github.com/nVitius/shiori.git", PLAYER, player,
           "App/Resources/Acknowledgements", "Scripts/altstore/Package.resolved")
    shutil.copytree(player / "App/Resources/Acknowledgements", stage / "Acknowledgements")
    lock = stage / "Package.resolved"
    shutil.copy(player / "Scripts/altstore/Package.resolved", lock)
    for pkg in json.loads(lock.read_text())["pins"]:
        name = pkg["location"].split("/")[-1].removesuffix(".git")
        if pkg["state"]["revision"] != pins[name]:
            raise ValueError(name)
        export(tmp, pkg["location"], pins[name], stage / name)
    export(tmp, "https://github.com/FFmpeg/FFmpeg.git", pins["FFmpeg"], stage / "ffmpeg")
    # Use the pinned patch list and audio crate checksums. Adapt BSD mktemp to GNU.
    kit = tmp / "kit"
    shutil.copytree(stage / "SiglusKit", kit)
    script = kit / "Scripts/siglus/fetch-siglus.sh"
    script.write_text(script.read_text().replace("mktemp -t kira", "mktemp -t kira.XXXXXXXX")
                      .replace("(cd \"$DEST\" && cargo metadata --locked --format-version 1 > /dev/null)", "true"))
    run("bash", script, cwd=kit)
    src = kit / "Vendor/siglus_rs"
    dest = stage / "siglus_rs"
    dest.mkdir()
    for name in ("Cargo.toml", "Cargo.lock", "LICENSE-MPL-2.0"):
        shutil.copy(src / name, dest)
    for rel in ("crates", "vendor"):
        for path in (src / rel).rglob("*"):
            if path.is_file() and (path.suffix in {".rs", ".h", ".lock", ".toml"} or path.name.startswith("LICENSE")):
                target = dest / path.relative_to(src)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(path, target)
    digest = fingerprint(stage)
    print("Native files SHA-256", digest)
    if digest != (HERE / "fingerprint.txt").read_text().strip():
        raise ValueError("Source files differ from the reviewed bundle")
    output.mkdir(parents=True, exist_ok=True)
    run("tar", "--sort=name", "--owner=0", "--group=0", "--mtime=@0", "-cJf",
        output / "Shiori-Native-Sources.tar.xz", "-C", stage, ".")

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        assemble(Path(temp), Path(sys.argv[1]).resolve())
