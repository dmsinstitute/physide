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
    is_wren = entry["id"] == "wren-4"
    source = ROOT / "hardware" / (
        "small-drone-v0.1" if is_wren else f"{entry['id']}-v0.1"
    )
    with ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        manifest = json.loads(archive.read("device-manifest.json"))
        assert manifest["evidence"]["physical_validation"] is entry["physical_validation"]
        assert manifest["provenance"]["licenses"]["hardware"] == "Apache-2.0"
        for file in archive.infolist():
            member = PurePosixPath(file.filename)
            assert not member.is_absolute() and ".." not in member.parts
            assert (file.external_attr >> 16) & 0o170000 != 0o120000
            if is_wren:
                assert source.joinpath(*member.parts).read_bytes() == archive.read(file)
        assert set(archive.namelist()) - {"device-manifest.json"} == set(manifest["files"])
        for member, expected in manifest["files"].items():
            content = archive.read(member)
            assert len(content) == expected["bytes"]
            assert hashlib.sha256(content).hexdigest() == expected["sha256"]
        if not is_wren:
            assert not manifest["evidence"]["build_ready"]
            assert not manifest["evidence"]["fab_ready"]
            native = json.loads((source / "assembly.document.json").read_text())
            assembly = json.loads(archive.read("shop-package/assembly.json"))
            # Device export attaches its generated traveler to the assembly.
            assembly["parameter_records"].pop("assembly_traveler", None)
            assert assembly == native["assembly"]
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
    grid = (PUBLIC / "designs/index.html").read_text()
    for entry in catalog["designs"]:
        preview_name = entry["preview"]["url"]
        preview = (DESIGNS / preview_name).read_bytes()
        assert preview.startswith(b"RIFF") and preview[8:12] == b"WEBP"
        assert f'src="/static/designs/{preview_name}"' in grid
        if entry["id"] != "wren-4":
            assert preview_name in (DESIGNS / entry["page_url"]).read_text()
        data = verify_archive(DESIGNS, entry)
        assert (DESIGNS / entry["preview"]["url"]).is_file()
        assert (DESIGNS / entry["assembly_guide_url"]).is_file()
        if entry["id"] == "wren-4":
            with ZipFile(DESIGNS / "hwr-starter.zip") as starter:
                assert starter.testzip() is None
                assert starter.read(entry["package"]["url"]) == data
    budget = json.loads((DESIGNS / "robot-line-budget.json").read_text())
    assert sum(budget["stages_usd"].values()) == budget["parts_usd"]
    assert budget["parts_usd"] + budget["reserve_usd"] == budget["planned_total_usd"]
    assert budget["planned_total_usd"] < budget["cap_exclusive_usd"]
    print("Static routes, catalog, source files, budget, and download checksums passed.")


if __name__ == "__main__":
    main()
