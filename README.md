# PhysIDE

This repository contains the public PhysIDE website, its browser-based Drones
configurator, the Hardware Repository catalog, and the published robot roadmap designs,
including Small Drone v0.1. The other roadmap packages are concept drafts. [Franklin Studio](https://github.com/dmsinstitute/franklin) is the
separate local editor and verification system.

## Run a local copy

From this checkout:

```sh
python3 scripts/check-site.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory public
```

Open http://localhost:8080. The Drones workspace uses browser storage for designs
and creates STL and ZIP downloads in the browser. Use HTTPS for a public copy
so browser cryptography can hash exports.

## Host your own site

Publish `public/` at the root of a static HTTPS site. The bundled `_headers`
file applies to hosts that support that convention. For a Caddy deployment,
run from the checkout and set your own DNS record to the machine running Caddy.

```sh
PHYSIDE_SITE_ADDRESS=hardware.example.org caddy run --config ./Caddyfile
```

The site includes no accounts, server-side AI, uploads, or member data. To
enable email quote drafts for your own operation, set `data-contact-email`
on the form in `public/build-quote/index.html`. The browser prepares an email
for the user to review and send.

The [Hardware Repository format](public/static/designs/hwr-spec.md) describes
how to add packages. A portable catalog starter is linked on the hardware
catalog page. Use `scripts/check-site.py` to recheck paths and archive integrity
after changing the catalog.

## Hardware release

[Small Drone v0.1](hardware/small-drone-v0.1/) includes a Franklin assembly,
editable STEP, DXF, STL, harness, and manufacturing files. The site serves the
original, SHA-256-addressed Franklin Device Package. The manifest records
`physical_validation: false`. CAD and software estimates describe a prototype
whose assembly, structural behavior, and flight characteristics require
physical validation.

## License

The site code and the included project-authored hardware release use
[Apache-2.0](LICENSE). Third-party fonts and model-viewer keep their own licenses
alongside the corresponding assets.

## Refresh the hardware catalog renders

The catalog uses lit renders of the published Franklin assemblies. Cosmetic
presentation details and posed joints are illustrative. The archived
assemblies, performance claims and validation statuses are independent.

Use a Python environment with Franklin and Pillow installed, and Blender on
the PATH. Run from this checkout:

```sh
render_work=$(mktemp -d)
python scripts/export-hwr-scenes.py "$render_work/scenes"
blender -b --python-exit-code 1 -P scripts/render-hwr.py -- "$render_work/scenes" "$render_work/renders"
python scripts/update-hwr-renders.py "$render_work/renders"
python scripts/check-site.py
```
