"""Fetch the released objects and check the selected rosbag or metadata file."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path


def manifest():
    # The standalone code release can read an archive without the recording list.
    path = Path(__file__).with_name("manifest.csv")
    if not path.exists():
        return {}
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for key in ("files", "source_url", "sha256", "file_bytes", "members", "selected_topics"):
            row[key] = json.loads(row[key])
    return {row["id"]: row for row in rows}


def verify(path, size, expected):
    if path.stat().st_size != size:
        raise ValueError(f"File size differs for {path.name}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"SHA-256 differs for {path.name}")


def extract(archive, member, target, size):
    fmt, name = member.split(":", 1)
    with (zipfile.ZipFile(archive) if fmt == "zip" else tarfile.open(archive)) as source:
        if fmt == "zip":
            matches = [v for v in source.infolist() if Path(v.filename).name == name and v.file_size == size and not v.is_dir()]
        else:
            matches = [v for v in source if Path(v.name).name == name and v.size == size and v.isfile()]
        if len(matches) != 1:
            raise ValueError(f"Expected one {name} of {size} bytes in the release")
        with (source.open(matches[0]) if fmt == "zip" else source.extractfile(matches[0])) as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst, 4 << 20)


def fetch(dataset, directory, verify_only=False):
    releases = manifest()
    if not releases:
        raise FileNotFoundError("Fetching recordings requires the release manifest in data/manifest.csv")
    row = releases[dataset]
    directory = Path(directory).expanduser().resolve()
    repo = Path(__file__).resolve().parents[1]
    folder = directory / dataset
    if folder.resolve().is_relative_to(repo) or folder.is_symlink():
        raise ValueError("Use a data directory outside the checkout")
    if dataset=="vehicle" and not folder.is_dir():
        raise FileNotFoundError("Vehicle files are not publicly released. Use make q4 for the released drive aggregates.")
    folder.mkdir(parents=True, exist_ok=True)
    items = zip(*(row[k] for k in ("files","source_url","sha256","file_bytes","members")), strict=True)
    for name, url, digest, size, member in items:
        target = folder / name
        if target.exists() or verify_only:
            verify(target, size, digest)
            continue
        if not url or dataset=="vehicle":
            raise FileNotFoundError("The complete local vehicle data are required")
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            download = Path(tmp) / "download"
            request = urllib.request.Request(url, headers={"User-Agent": "DREAM research artifact"})
            with urllib.request.urlopen(request, timeout=120) as response, download.open("xb") as dst:
                shutil.copyfileobj(response, dst, 4 << 20)
            output = download
            if member:
                output = Path(tmp) / "member"
                extract(download, member, output, size)
            verify(output, size, digest)
            os.replace(output, target)
    return folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=manifest())
    parser.add_argument("--directory",type=Path,default=Path(os.environ.get("DREAM_DATA", Path.home()/".cache/dream/data")))
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    print(fetch(args.dataset, args.directory, args.verify_only))
