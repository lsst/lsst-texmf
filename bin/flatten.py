#!/usr/bin/env python3

r"""Flatten a LaTeX paper into a directory for journal or arXiv submission.

The result is one .tex file with all \input files expanded, a bibliography
(allcitations.bib) holding only the entries cited, plus the class, style and
figure files needed to build it. The flattened paper is built in place to
check that it works, and the build products are then removed.

Run from the paper directory after the paper itself has been built, e.g.

  python lsst-texmf/bin/flatten.py RTN-115 -d forAAS -s figures

Requires latexpand and latexmk on the path.
"""

import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_BIBS = ["lsst.bib", "lsst-dm.bib", "refs_ads.bib", "refs.bib", "books.bib", "ivoa.bib"]

# Files from the paper directory copied into the flat directory
COPY_PATTERNS = ["*.cls", "*.sty", "*.bst", "*.png", "*.jpg", "*.eps", "*.bib"]

# Build products removed from the flat directory after the test build
CLEAN_PATTERNS = [
    "*.gls",
    "*.glg",
    "*.glo",
    "*.ist",
    "*.xdv",
    "*.dvi",
    "*.bib",
    "nocomments.tex",
    "README.txt",
]


def run(cmd: list[str] | str, cwd: Path | None = None, shell: bool = False) -> None:
    """Run a command, echoing it first and stopping on failure."""
    print(cmd if shell else " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, shell=shell, check=True)


def default_build(docname: str) -> str:
    """Return the default shell command used to build the flattened paper."""
    latexmk = f"latexmk -bibtex -xelatex -f {docname}"
    return f"{latexmk} && makeglossaries {docname} && {latexmk}"


def flatten(
    docname: str,
    flatdir: Path,
    subdirs: list[str],
    texmfhome: Path,
    bibs: list[str],
    build: str,
) -> None:
    """Flatten ``docname``.tex into ``flatdir`` and test build it there."""
    flatdir.mkdir(parents=True, exist_ok=True)
    source = f"{docname}.tex"
    run(["latexpand", "--keep-comments", "-o", str(flatdir / source), source])
    # comment-free copy so commented-out \cite commands are not looked up
    run(["latexpand", "-o", str(flatdir / "nocomments.tex"), source])

    for subdir in subdirs:
        sdir = Path(subdir)
        files = [p for p in sdir.iterdir() if p.is_file()] if sdir.is_dir() else []
        for path in files:
            shutil.copy(path, flatdir)
        if files:
            print(f"  Copied {subdir}")

    for pattern in COPY_PATTERNS:
        for name in glob.glob(pattern):
            shutil.copy(name, flatdir)

    bibfiles = [str(texmfhome / "bibtex" / "bib" / b) for b in bibs]
    if Path("local.bib").exists():
        bibfiles.append("local.bib")
    extract = Path(__file__).resolve().parent / "extract_citations.py"
    run([sys.executable, str(extract), "nocomments.tex", "-b", *bibfiles], cwd=flatdir)

    flat_tex = flatdir / source
    text = flat_tex.read_text()
    text = re.sub(r"\\bibliography\{[^}]*\}", lambda _: r"\bibliography{allcitations}", text)
    flat_tex.write_text(text)

    run(build, cwd=flatdir, shell=True)
    run(["latexmk", "-c"], cwd=flatdir)
    for pattern in CLEAN_PATTERNS:
        for product in flatdir.glob(pattern):
            product.unlink()
    print(f"Flat files in {flatdir}.")


def main() -> None:
    """Parse the command line and flatten the paper."""
    parser = argparse.ArgumentParser(
        description="Flatten a LaTeX paper into a directory for journal or arXiv submission."
    )
    parser.add_argument("docname", help="Document name, e.g. RTN-115 (without .tex)")
    parser.add_argument(
        "-d", "--flatdir", default="flat", help="Directory for the flattened paper (default: flat)"
    )
    parser.add_argument(
        "-s",
        "--subdirs",
        nargs="*",
        default=["figures"],
        metavar="DIR",
        help="Directories whose files (e.g. figures) are copied flat (default: figures)",
    )
    parser.add_argument(
        "-t",
        "--texmfhome",
        default=os.environ.get("TEXMFHOME", "lsst-texmf/texmf"),
        help="lsst-texmf texmf directory (default: $TEXMFHOME or lsst-texmf/texmf)",
    )
    parser.add_argument(
        "-b",
        "--bibs",
        nargs="+",
        default=DEFAULT_BIBS,
        metavar="BIB",
        help="lsst-texmf bibliographies searched for citations; local.bib is always added if present",
    )
    parser.add_argument(
        "--build",
        help="Shell command to build the paper in the flat directory "
        "(default: latexmk, makeglossaries, latexmk)",
    )
    args = parser.parse_args()

    try:
        flatten(
            args.docname,
            Path(args.flatdir),
            args.subdirs,
            Path(args.texmfhome).resolve(),
            args.bibs,
            args.build or default_build(args.docname),
        )
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)


if __name__ == "__main__":
    main()
