"""Build editable P1S projects for a materialized OOBB catalogue."""
import argparse
from pathlib import Path
import sys

import trimesh

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "components/print_profiles"))
from print_projects import publish_print_projects, slice_print_projects
from project_summary import SummaryPlate

from catalogue import config, records


def main(**kwargs):
    kwargs.setdefault("filter", "")
    kwargs.setdefault("slice_profiles", False)
    settings = config(ROOT)
    filename = "3dpr_solidcraft.stl" if settings.get("native_primary") else "3dpr.stl"
    plates = []
    for folder, record in records(ROOT):
        identity = record["id"]
        if not record.get("oobb_details") or kwargs["filter"] not in identity:
            continue
        source = folder / filename
        pieces = list(trimesh.load_mesh(source).split(only_watertight=False))
        if len(pieces) != 2 or any(not mesh.is_watertight or not mesh.is_volume for mesh in pieces):
            raise ValueError(f"Expected two closed reel halves for {identity}")
        for mesh in pieces:
            # The native production layout has its bed at Z=-4.5 mm.
            # Translate vertically without changing either print orientation.
            mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
        named = [(f"Reel half {number}", mesh) for number, mesh in enumerate(pieces, 1)]
        label = record.get("name_proper") or identity.replace("_", " ")
        extent = trimesh.util.concatenate(pieces).extents
        groups = [named] if extent[0] <= 250 and extent[1] <= 250 else [[piece] for piece in named]
        for number, group in enumerate(groups, 1):
            suffix = f" — plate {number} of {len(groups)}" if len(groups) > 1 else ""
            notes = "Print both reel halves in the supplied orientation."
            if len(groups) > 1:
                notes += " Print every plate for one complete reel."
            plates.append(SummaryPlate(
                part_id=identity, name=label + suffix, pieces=group,
                source_stls=[source.relative_to(ROOT).as_posix()], notes=notes,
                keep_layout=True,
            ))
    indexes = publish_print_projects(
        plates=plates, template=ROOT / "source_file/print_profiles/default.3mf",
        repo_root=ROOT, title=settings["title"], description=settings["summary"],
        full_catalogue=not kwargs["filter"],
    )
    if kwargs["slice_profiles"]:
        slice_print_projects(indexes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filter", default="")
    parser.add_argument("--slice", action="store_true", dest="slice_profiles")
    main(**vars(parser.parse_args()))
