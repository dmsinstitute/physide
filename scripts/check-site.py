#!/usr/bin/env python3
"""Check the static routes and content-addressed hardware downloads."""

import hashlib
import io
import json
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
DESIGNS = PUBLIC / "static" / "designs"


class LocalLinks(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.missing = []

    def handle_starttag(self, _tag, attributes):
        for key, value in attributes:
            if key not in {"href", "src"} or not value:
                continue
            target = urlsplit(value)
            if target.scheme or target.netloc or not target.path:
                continue
            path = unquote(target.path)
            base = PUBLIC if path.startswith("/") else self.path.parent
            candidate = (base / path.lstrip("/")).resolve()
            if candidate.is_dir():
                candidate /= "index.html"
            if not candidate.is_relative_to(PUBLIC) or not candidate.is_file():
                self.missing.append((self.path.relative_to(PUBLIC), value))


def verify_archive(directory, entry):
    name = entry["package"]["url"]
    path = directory / name
    assert path.parent == directory and name == f"{entry['package']['sha256']}.fdev.zip"
    data = path.read_bytes()
    assert len(data) == entry["package"]["bytes"]
    assert hashlib.sha256(data).hexdigest() == entry["package"]["sha256"]
    cached = ROOT / "hardware" / "small-drone-v0.1"
    with ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        manifest = json.loads(archive.read("device-manifest.json"))
        assert manifest["evidence"]["physical_validation"] is entry["physical_validation"]
        assert manifest["provenance"]["licenses"]["hardware"] == "Apache-2.0"
        for file in archive.infolist():
            member = PurePosixPath(file.filename)
            assert not member.is_absolute() and ".." not in member.parts
            assert (file.external_attr >> 16) & 0o170000 != 0o120000
            assert (cached.joinpath(*member.parts)).read_bytes() == archive.read(file)
    return data


def main():
    missing = []
    for path in PUBLIC.rglob("*.html"):
        parser = LocalLinks(path)
        parser.feed(path.read_text())
        missing.extend(parser.missing)
    assert not missing, missing
    catalog = json.loads((DESIGNS / "index.json").read_text())
    assert catalog["schema"] == "physide.hwr.v0.1"
    assert catalog["designs"]
    for entry in catalog["designs"]:
        data = verify_archive(DESIGNS, entry)
        assert (DESIGNS / entry["preview"]["url"]).is_file()
        assert (DESIGNS / entry["assembly_guide_url"]).is_file()
        with ZipFile(DESIGNS / "hwr-starter.zip") as starter:
            assert starter.testzip() is None
            assert starter.read(entry["package"]["url"]) == data
    print("Static routes, catalog, source files, and download checksums passed.")


if __name__ == "__main__":
    main()
