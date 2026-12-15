#!/usr/bin/env python3
"""Assemble the Shiori Ren'Py iPhone companion using public inputs."""
import argparse
import hashlib
import io
import lzma
import os
from pathlib import Path
import struct
import subprocess
import tarfile
import tempfile
from urllib.parse import quote
import zipfile

NAME = "Shiori-RenPy-iOS-Device"
TEMPLATE = "fa10854468b21e967214ea502f52a11c04d778a4a5781bd90541e3f93127185f"
MANIFEST = "57fc276626cfecb8033972f6cc412601029ba158fe9c8a4ee96800d66a986168"
TAR = "1547845627cf9a534e08132935f8ba6c1face9a71d41e4f930c6dcd399fc4ce8"
BUILDS = {
    "7.8.7": "7cca685a19d18d8d2c330616fdb160618b5a9669",
    "8.1.3": "b040baf351729bfbabfbb75b43d5606aa80dc6ed",
}


def check(content, expected, name):
    actual = hashlib.sha256(content).hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {name}: {actual}")
    return content


def template():
    raw = Path(__file__).with_name("template.tar.xz").read_bytes()
    check(raw, TEMPLATE, "template.tar.xz")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as tar:
        files = {m.name: tar.extractfile(m).read() for m in tar if m.isfile()}
    executables = set(files.pop("EXECUTABLES").decode().splitlines())
    manifest = check(files["SHA256SUMS"], MANIFEST, "SHA256SUMS")
    expected = {"SHA256SUMS": MANIFEST}
    for line in manifest.decode().splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    for name, content in files.items():
        check(content, expected[name], name)
    return expected, files, executables


def download(url, dest):
    subprocess.run([
        "curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
        "--retry", "4", "--retry-delay", "3", "--connect-timeout", "30",
        "--max-time", "600", "-o", str(dest), url,
    ], check=True)
    return dest.read_bytes()


def arm64_only(data):
    """Reproduce lipo -remove armv7, retaining the one-slice universal header."""
    magic, count = struct.unpack_from(">II", data)
    if (magic, count) != (0xCAFEBABE, 2):
        raise ValueError("Unexpected MetalANGLE universal header")
    slices = [struct.unpack_from(">IIIII", data, 8 + 20*i) for i in range(count)]
    (cpu, subtype, offset, size, align), = [s for s in slices if s[0] == 0x0100000C]
    if align != 14 or offset + size > len(data):
        raise ValueError("Unexpected MetalANGLE slice")
    start = 1 << align
    header = struct.pack(">7I", magic, 1, cpu, subtype, start, size, align)
    return header.ljust(start, b"\0") + data[offset:offset+size]


def collect_release(v, inputs, expected, files):
    base = f"Sources/{v}/"
    vendor = "Vendor/renios7/" if v == "7.8.7" else "Vendor/renios/"
    source = f"renpy-{v}-source"
    with tarfile.open(inputs[source + ".tar.bz2"], "r|bz2") as tar:
        for item in tar:
            if not item.isfile() or not item.name.startswith(source + "/"):
                continue
            name = base + "renpy/" + item.name[len(source)+1:]
            if name in expected:
                files[name] = check(tar.extractfile(item).read(), expected[name], name)
    prefix = "renios/prototype/"
    mgl = "MetalANGLE.framework/"
    with zipfile.ZipFile(inputs[f"renpy-{v}-renios.zip"]) as z:
        for name in expected:
            if not name.startswith(vendor):
                continue
            rel = name[len(vendor):]
            if rel.startswith("prebuilt/release/"):
                data = z.read(prefix + rel)
            elif rel == mgl + "PrivacyInfo.xcprivacy":
                data = files["Scripts/privacy/Framework.xcprivacy"]
            elif rel.startswith(mgl):
                data = z.read(prefix + "Frameworks/MetalANGLE.xcframework/ios-arm64_armv7/" + rel)
                if rel == mgl + "MetalANGLE":
                    data = arm64_only(data)
            else:
                raise ValueError(f"Unexpected device input {name}")
            files[name] = check(data, expected[name], name)


def collect_recipes(tmp, caches, expected, files):
    # The manifest pins every file's SHA-256. Fetch only the listed Git objects.
    items = {}
    for version, commit in BUILDS.items():
        base = f"Sources/{version}/"
        for line in files[base + "BUILD-INPUTS.tsv"].decode().splitlines()[1:]:
            blob, path = line.split("\t", 1)
            items.setdefault(blob, []).append((commit, path, base + "renpy-build/" + path))
    repo = next((c / "source.git" for c in caches if (c / "source.git").is_dir()), None)
    if not caches:
        repo = tmp / "recipes.git"
        subprocess.run(["git", "init", "--bare", "-q", str(repo)], check=True)
        cmd = ["git", "-C", str(repo), "-c", "credential.helper=", "fetch",
               "--no-tags", "--no-write-fetch-head", "--stdin",
               "https://github.com/renpy/renpy-build.git"]
        for _ in range(2):
            result = subprocess.run(cmd, input="".join(h + "\n" for h in items),
                                    text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
            if result.returncode == 0:
                break
        else:
            print("Using pinned raw GitHub files instead of Git transport.", flush=True)
            repo = None
    elif repo is None:
        raise FileNotFoundError("Offline cache needs a bare source.git with the pinned blobs")
    for blob, destinations in items.items():
        if repo:
            raw = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", blob])
        else:
            commit, path, _ = destinations[0]
            url = f"https://raw.githubusercontent.com/renpy/renpy-build/{commit}/{quote(path)}"
            raw = download(url, tmp / "recipe")
        git_digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if git_digest != blob:
            raise ValueError(f"Wrong Git object {blob}")
        for _, _, name in destinations:
            files[name] = check(raw, expected[name], name)
    print(f"Verified {len(items)} unique renpy-build blobs.", flush=True)


def archive(output, tmp, expected, files, executables):
    if files.keys() != expected.keys() or not executables <= files.keys():
        raise ValueError("File set differs from reference package")
    target = output / (NAME + ".tar.xz")
    options = [{"id": lzma.FILTER_LZMA2, "dict_size": 64*1024*1024,
                "mode": lzma.MODE_FAST, "mf": lzma.MF_HC4, "nice_len": 96}]
    packed = tmp / target.name
    with lzma.open(packed, "xb", filters=options) as xz:
        with tarfile.open(fileobj=xz, mode="w|", format=tarfile.PAX_FORMAT) as tar:
            for name in sorted(expected, key=lambda n: (Path(n).name, n)):
                data = check(files[name], expected[name], name)
                info = tarfile.TarInfo(NAME + "/" + name)
                info.size = len(data)
                info.mode = 0o755 if name in executables else 0o644
                tar.addfile(info, io.BytesIO(data))
    digest = hashlib.sha256()
    with lzma.open(packed, "rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    if digest.hexdigest() != TAR:
        raise ValueError("Uncompressed tar differs from the verified device archive")
    print(f"Verified {len(files)} members and tar SHA-256 {TAR}", flush=True)
    packed.replace(target)
    print(hashlib.sha256(target.read_bytes()).hexdigest(), target, sep="  ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path.cwd(), help="Destination directory")
    parser.add_argument("--cache", action="append", type=Path, default=[],
                        help="Offline input directory, repeat to search more directories")
    args = parser.parse_args()
    expected, files, executables = template()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output) as work:
        tmp = Path(work)
        inputs = {}
        for line in files["UPSTREAM.tsv"].decode().splitlines()[1:]:
            digest, url = line.split("\t", 1)
            name = url.rsplit("/", 1)[1]
            if name.endswith("-sdk.tar.bz2"):
                continue  # SDKs provide app runtime data omitted from the device companion.
            if args.cache:
                path = next((c/name for c in args.cache if (c/name).is_file()), None)
                if path is None:
                    raise FileNotFoundError(f"Missing cached input {name}")
                data = path.read_bytes()
            else:
                path = tmp / name
                data = download(url, path)
            check(data, digest, name)
            print(f"Verified {name}", flush=True)
            inputs[name] = path
            if name.endswith(".tar.gz"):
                dest, = [n for n in expected if n.endswith("/" + name)]
                files[dest] = check(data, expected[dest], dest)
            del data
        for version in BUILDS:
            collect_release(version, inputs, expected, files)
        collect_recipes(tmp, args.cache, expected, files)
        archive(args.output, tmp, expected, files, executables)


if __name__ == "__main__":
    main()
