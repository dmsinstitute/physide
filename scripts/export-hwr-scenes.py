"""Export Franklin scene meshes and optional render-only envelope dimensions."""

import argparse
import json
from pathlib import Path

from physical_agent.hardware.assembly import Assembly
from physical_agent.harness_gate import acknowledge_harness, harness_instructions_payload

ROOT = Path(__file__).resolve().parents[1]
# Catalog poses within draft travel limits, for presentation only.
PRODUCT_POSES = {
    "shared-arm": {"arm_shoulder_pitch": .12, "arm_elbow_pitch": -.85},
    "humanoid": {
        "arm_1_shoulder_pitch": 1.04, "arm_2_shoulder_pitch": 1.16,
        "arm_1_elbow_pitch": -.14, "arm_2_elbow_pitch": -.18,
    }
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    gate = harness_instructions_payload()
    acknowledge_harness(version=gate["version"], content_sha256=gate["content_sha256"])
    for doc in sorted((ROOT / "hardware").glob("*/assembly.document.json")):
        assembly = Assembly.model_validate(json.loads(doc.read_text())["assembly"])
        for mate in assembly.mates:
            pose = PRODUCT_POSES.get(assembly.id, {}).get(mate.child)
            if pose is not None:
                assert mate.limits[0] <= pose <= mate.limits[1]
                mate.pose = pose
        scene = assembly.scene()
        poses = assembly.solve()
        parts = {item.instance_id: item.part for item in assembly.instances}
        for obj in scene["objects"]:
            ident = obj["instance_id"]
            solid = parts[ident].solids[obj["solid_index"]]
            obj["envelope_shape"] = solid.shape
            obj["envelope_size_m"] = solid.size_m
            obj["envelope_transform"] = (
                poses[ident].compose(solid.transform).model_dump(mode="json")
            )
        (args.output / f"{assembly.id}.json").write_text(json.dumps(scene))
    (args.output / "wren-4.json").write_bytes(
        (ROOT / "public/static/designs/wren-4-scene.json").read_bytes()
    )
