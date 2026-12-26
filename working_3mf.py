"""Build editable P1S projects for a materialized OOBB catalogue."""
import argparse
from pathlib import Path
import sys

import trimesh
from working_pieces import flanges

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "components/print_profiles"))
from print_projects import publish_print_projects, slice_print_projects
from project_summary import SummaryPlate

from catalogue import config, records


def main(**kwargs):
    kwargs.setdefault("filter", "")
    kwargs.setdefault("slice_profiles", False)
    settings = config(ROOT)
    plates = []
    for folder, record in records(ROOT):
        identity = record["id"]
        if not record.get("oobb_details") or kwargs["filter"] not in identity:
            continue
        stations = list(flanges(folder,record))
        groups = {}
        for spec,mesh in stations:
            source = folder / f"part_{spec['index']}" / "3dpr.stl"
            if not source.exists() or source.read_bytes() != mesh.export(file_type="stl"):
                raise ValueError(f"Run working_pieces.py to refresh {source}")
            mesh=trimesh.load_mesh(source)
            mesh.apply_translation([spec["centre_x_mm"],0,0])
            groups.setdefault(spec["plate"],[]).append((spec,mesh))
        if sorted(groups)!=list(range(1,len(groups)+1)):
            raise ValueError(f'Non-contiguous plate numbers for {identity}')
        label = record["display_name"]
        for number, group in groups.items():
            extent = trimesh.util.concatenate([mesh for _,mesh in group]).extents
            if max(extent[:2])>250:
                raise ValueError(f"Plate {number} exceeds the 250 mm working envelope")
            suffix = f" — plate {number} of {len(groups)}" if len(groups)>1 else ""
            notes = "Print both flanges flat. Use the supplied orientations."
            if len(groups)>1:
                notes = "Print both plates for one complete reel."
            sources=[]
            for spec,mesh in group:
                path=folder/f"part_{spec['index']}"/"3dpr.stl"
                sources.append(path.relative_to(ROOT).as_posix())
            plates.append(SummaryPlate(
                part_id=identity, name=label+suffix, pieces=[(spec["name"],mesh) for spec,mesh in group],
                source_stls=sources, notes=notes, filaments=[spec['slot'] for spec,_ in group],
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
