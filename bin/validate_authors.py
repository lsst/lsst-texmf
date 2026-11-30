#!/usr/bin/env python
"""Ensure that lsst-texmf authors file is ok in case an entry was added."""

import os
import subprocess
import sys

import yaml
from authordb import AuthorDbYaml, load_authordb


def make_all(authordb: AuthorDbYaml) -> None:
    """Go through all authors and put in one big file so we can test."""
    allauthors = []
    for a in authordb.authors:
        allauthors.append(a)
    with open("authors.yaml", "w") as file:
        yaml.dump(allauthors, file)


def check_builderlist(authordb: AuthorDbYaml, file_name: str | None = None) -> list[str]:
    """Return any author ids in the builder list not in the authordb."""
    if not file_name:
        exedir = os.path.abspath(os.path.dirname(__file__))
        file_name = os.path.normpath(os.path.join(exedir, os.path.pardir, "etc", "builderlist.yaml"))
    with open(file_name) as bfile:
        builders = yaml.safe_load(bfile) or []
    print(f"Checking {len(builders)} builder ids in {file_name}")
    return [str(b) for b in builders if b not in authordb.authors]


def main() -> None:
    """Run script."""
    adb = load_authordb()

    make_all(adb)
    subprocess.run([sys.executable, "bin/db2authors.py"], check=True)

    missing = check_builderlist(adb)
    if missing:
        print(f"ERROR: {len(missing)} builderlist ids not in authordb.yaml:")
        for m in missing:
            print(f"  {m}")
        sys.exit(1)
    print("All builderlist ids found in authordb.yaml")


if __name__ == "__main__":
    main()
