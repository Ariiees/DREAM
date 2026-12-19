"""Pin only the article, its compilation inputs and its editable figure sources."""
import argparse
import hashlib
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
SOURCE = PAPER / "source"
INDEX = PAPER / "author.sha256"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def entries():
    return {Path(name): sha for sha, name in
            (line.split("  ", 1) for line in INDEX.read_text().splitlines())}


def verify():
    manifest = entries()
    for rel, expected in manifest.items():
        if digest(SOURCE / rel) != expected:
            raise ValueError(f"Paper snapshot changed at {rel}")
    print(f"{len(manifest)} paper files match SHA-256")
    return manifest


def import_paper(folder):
    names = ["main.tex", "pvldb.sty", "acmart.cls", "ACM-Reference-Format.bst",
             "references.bib", "README-evaluation.md"]
    for pattern in ("sections/*.tex", "fig/raw/**/*"):
        names.extend(p.relative_to(folder).as_posix() for p in folder.glob(pattern)
                     if p.is_file() and p.suffix in {".py", ".tex", ".md", ".json", ".csv", ".drawio", ".png"})
    names.extend(p.relative_to(folder).as_posix() for p in folder.glob("figures/*.pdf"))
    recorded = {}
    for name in sorted(names):
        path = folder / name
        if path.is_symlink() or not path.resolve().is_relative_to(folder):
            raise ValueError(name)
        recorded[name] = digest(path)
    if not set(entries()).issubset({Path(n) for n in recorded}) and (SOURCE/"fig/raw").exists():
        raise ValueError("An input disappeared. Review the manifest before refreshing.")
    for name, sha in recorded.items():
        dest = SOURCE / name
        if dest.is_symlink() or not dest.resolve().is_relative_to(SOURCE):
            raise ValueError(name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest.chmod(0o644)
        dest.write_bytes((folder/name).read_bytes())
        dest.chmod(0o444)
        if digest(dest) != sha:
            raise ValueError(f"Concurrent edit in {name}")
    if not all(digest(folder/n) == h for n,h in recorded.items()):
        raise ValueError("Source changed during snapshot")
    INDEX.write_text("".join(f"{h}  {n}\n" for n,h in recorded.items()))
    verify()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", nargs="?", type=Path)
    args = p.parse_args()
    if args.source:
        import_paper(args.source.resolve())
    else:
        verify()
