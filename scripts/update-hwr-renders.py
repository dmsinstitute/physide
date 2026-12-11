"""Install WebP renders, refresh the catalog and build the seven draft pages."""

import argparse
from html import escape
import json
from pathlib import Path
import re

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
ASSETS = PUBLIC / "static/designs"
ALT = {
    "wren-4": "Wren-4 quadcopter with four propellers and a camera mount",
    "pinion-mini": "Compact quadcopter concept with four rotors and a graphite chassis",
    "actuator-bench": "Bench fixture concept with three actuator mounts and test levers",
    "shared-arm": "Six-axis arm concept with a shoulder dock and captured-load tool",
    "wheeled-dog": "Four-legged robot concept with independent wheel pods",
    "dog-with-arm": "Wheeled quadruped concept with a front-mounted arm",
    "centaur": "Wheeled robot concept with two arms mounted on a fixed torso",
    "humanoid": "Biped concept with a fixed sensor head and two interchangeable arms",
}


def hero(filename, alt, caption):
    return (
        f'  <figure class="hwr-product-shot">\n'
        f'    <img src="/static/designs/{filename}" width="1200" height="750" alt="{alt}">\n'
        f'    <figcaption>{caption}</figcaption>\n'
        f'  </figure>\n'
    )


def draft_page(item):
    title = escape(item["title"])
    summary = escape(item["summary"])
    img = escape(item["preview"]["url"])
    alt = escape(item["preview"]["alt"])
    archive = escape(item["package"]["url"])
    guide = escape(item["assembly_guide_url"])
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} · PhysIDE</title>
  <link rel="stylesheet" href="/static/site/physide.css">
</head>
<body class="public-site">
<header class="site-head">
  <a class="wordmark" href="/">PhysIDE</a>
  <nav class="site-nav" aria-label="Main"><a href="/designs/">Designs</a><a href="/roadmap/">Roadmap</a></nav>
</header>
<main class="site-main hwr-product">
  <div class="section-head hwr-product-head">
    <p class="breadcrumb"><a href="/designs/">Hardware Repository</a></p>
    <h1>{title}</h1>
    <p class="lede">{summary}</p>
    <p>Hardware layout draft · Fabrication and physical testing pending</p>
    <div class="hwr-product-actions">
      <a class="button button-primary" href="/static/designs/{archive}" download>Download Franklin package</a>
      <a href="/static/designs/{guide}">Design notes</a>
      <a href="/static/designs/robot-line-budget.json">Shared parts budget</a>
    </div>
  </div>
{hero(img, alt, "Render of the hardware layout draft. Housings and cable runs show proposed packaging.")}
</main>
</body>
</html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renders", type=Path)
    parser.add_argument("--suffix", default="studio-v01")
    parser.add_argument("--skip-wren", action="store_true")
    args = parser.parse_args()
    index = ASSETS / "index.json"
    data = json.loads(index.read_text())
    grid = PUBLIC / "designs/index.html"
    grid_text = grid.read_text()
    for item in data["designs"]:
        slug = item["id"]
        if args.skip_wren and slug == "wren-4":
            continue
        new = f"{slug}-{args.suffix}.webp"
        with Image.open(args.renders / f"{slug}.png") as im:
            assert im.size == (1200, 750), slug
            im.convert("RGB").save(ASSETS / new, "WEBP", quality=91, method=6)
        old = item["preview"]["url"]
        img = f'<img loading="lazy" decoding="async" src="/static/designs/{new}" width="1200" height="750" alt="{ALT[slug]}">'
        pattern = rf'<img[^>]*src="/static/designs/(?:{re.escape(old)}|{re.escape(new)})"[^>]*>'
        grid_text, count = re.subn(pattern, img, grid_text)
        assert count == 1, slug
        item["preview"] = {"url": new, "alt": ALT[slug]}
        if slug != "wren-4":
            (ASSETS / item["page_url"]).write_text(draft_page(item))
        else:
            page = PUBLIC / "package/wren-4/index.html"
            html = page.read_text()
            marker = '  <section class="card package-overview">'
            if new not in html:
                html = html.replace(marker, hero(new, ALT[slug], "Studio render of the CAD assembly. Physical testing is pending.") + marker)
            page.write_text(html)
    grid.write_text(grid_text)
    index.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
