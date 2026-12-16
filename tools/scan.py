"""Scan the tracked release, including decompressed receipts. Never print matched secrets."""
import argparse
import ast
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlparse

ROOT=Path(__file__).resolve().parents[1]
PATTERNS={
    "AWS access key":r"(?<![A-Z0-9])(?:AKIA|ASIA|AIDA|AROA|AIPA|ANPA|ANVA|ASCA)[A-Z0-9]{16}(?![A-Z0-9])",
    "GitHub credential":r"(?:gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[A-Za-z0-9_]{32,})",
    "private key":r"-{5}BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-{5}",
    "secret assignment":r"""(?i)\b(?:aws_secret_access_key|access_token|password|token)\s*[:=]\s*["']?[\w+/=.-]{8,}""",
    "URL authentication":r"https?://[^/\s:@]+:[^/\s@]+@",
    "machine path":r"/(?:home|media|mnt|sessions)/",
}
LABEL=re.compile(r"(?i)(?<![a-z0-9])(?:old|new|optimized|v2|final)(?![a-z0-9])")
EXCLUDED={".aws",".codex",".agents",".claude",".build",".venv","local","__pycache__",".ssh",".git",".cache",".idea",".vscode"}
EXCEPTIONS={"paper/source/data/"+p for p in ("final-values.tex","topic-reads-final.tex")}
KEYWORDS=re.compile(r"(?i)\b(?:passw" + r"ord|tok" + r"en)\b|\.env\b")
LINKS=re.compile(r"!?\[[^\]\n]*\]\((?:<([^>]+)>|([^)\s]+))(?:\s+[^)]*)?\)")
def main(owner):
    raw=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT)
    paths=[Path(s.decode()) for s in raw.split(b"\0") if s]
    all_paths=set(paths)|{p for path in paths for p in path.parents}
    known={p.as_posix():h for h,p in ((h,Path("paper/source")/name)
           for h,name in (x.split("  ") for x in (ROOT/"paper/author.sha256").read_text().splitlines()))}
    issues=[]
    info=Counter()
    if owner:
        PATTERNS["owner"]=re.escape(owner)
    for key in PATTERNS:info[key]=0
    largest=(0,"")
    for rel in paths:
        name=rel.as_posix()
        p=ROOT/rel
        if p.is_symlink() or EXCLUDED.intersection(rel.parts) or rel.suffix.lower() in {
              ".bag",".mcap",".db3",".so",".o",".tar",".zip",".xz",".zst",".pyc",".pem",".key"}:
            issues.append(("excluded file",name))
            continue
        blob=p.read_bytes()
        info["bytes"]+=len(blob)
        largest=max(largest,(len(blob),name))
        if len(blob)>95_000_000:issues.append(("over 95 MB",name))
        if any(s.startswith(".env") for s in rel.parts):issues.append(("environment file",name))
        if LABEL.search(name):
            if name in EXCEPTIONS and sha256(blob).hexdigest()==known[name]:
                print("Author filename required by the integrated source",name)
                info["required author filenames"]+=1
            else:issues.append(("label",name))
        if rel.suffix==".gz":
            blob=gzip.decompress(blob)
            info["gzip contents"]+=1
        text=blob.decode("utf-8","replace")
        for category,pattern in PATTERNS.items():
            if re.search(pattern,text):
                info[category]+=1
                issues.append((category,name))
        for hit in KEYWORDS.finditer(text):
            line=text.count("\n",0,hit.start())+1
            if name=="paper/source/ACM-Reference-Format.bst" and "% discard top token if empty" in text.splitlines()[line-1]:
                info["BibTeX stack comments"]+=1
            elif name=="tools/scan.py":
                info["scanner pattern words"]+=1
            else:issues.append(("credential keyword",name,line))
        if rel.suffix==".py":
            for node in ast.walk(ast.parse(text)):
                if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and LABEL.search(node.name):
                    issues.append(("definition label",name,node.lineno))
        elif rel.suffix in {".cc",".cpp",".h",".hpp",".sh"}:
            for match in re.finditer(r"(?m)^(?:\w+[ *&]+)+(\w+)\s*\([^;\n]*\)\s*\{",text):
                if LABEL.search(match[1]):issues.append(("definition label",name))
        if rel.suffix.lower()!=".md":continue
        info["Markdown files"]+=1
        for link in LINKS.finditer(text):
            dest=link[1] or link[2]
            u=urlparse(dest)
            if u.scheme in {"http","https"} and u.netloc:
                info["external links (syntax)"]+=1
                continue
            info["repository links"]+=1
            path=(p.parent/unquote(u.path)).resolve() if u.path else p
            if not path.is_relative_to(ROOT) or path.relative_to(ROOT) not in all_paths:
                issues.append(("broken repository link",name,dest))
            elif u.fragment:
                if re.fullmatch(r"L\d+(?:-L\d+)?",u.fragment):
                    m=int(re.findall(r"\d+",u.fragment)[-1])
                    valid=path.is_file() and m<=len(path.read_bytes().splitlines())
                else:
                    doc=path if path.is_file() else path/"README.md"
                    valid=doc.exists() and unquote(u.fragment) in [
                        re.sub(r"[^\w -]","",s.lower()).replace(" ","-")
                        for s in re.findall(r"(?m)^#+\s+(.+)$",doc.read_text())]
                if not valid:issues.append(("missing anchor",name,dest))
    print(len(paths),"tracked files. Largest",*largest)
    for key,n in sorted(info.items()):print(key,n)
    for issue in issues:print("CHECK",*issue)
    print(len(issues),"unresolved findings")
    if issues:raise SystemExit(1)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner",help="additional local account name to find")
    main(parser.parse_args().owner)
