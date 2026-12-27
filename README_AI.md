<!-- oobb-presentation:start -->
# Regenerating the GT2 reels

<!-- workshop:start -->
## Recreate the featured design

[Design](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/README.md) · [Part notes](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/README_AI.md) · [Edit inputs](config/part_details/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/working.yaml) · [Resolved record](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/working.yaml) · [Populated record](parts_source/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/working.yaml)

Full ID `oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth`

Input | Value
---|---
`assembly_required` | `True`
`cut_stock` | `False`
`oobb_details.belt_size` | `gt2`
`oobb_details.depth` | `6`
`oobb_details.diameter` | `7`
`oobb_details.height` | `1`
`oobb_details.oobb_name` | `storage_reel`
`oobb_details.width` | `1`
`oobb_details.depth_side` | `1.5`
`oobb_details.hub_diameter` | `45`
`oobb_details.fastener_pitch` | `15`
`fit.outside_diameter` | `104`
`fit.belt_gap` | `6`
`fit.stack` | `9`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = ['3dpr.scad', 'part_1/3dpr.scad', 'part_2/3dpr.scad']
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Check both flanges against fit_checks.json. The screw and nut faces alternate diagonally. Verify the belt gap with your stock. The hub is 45 mm across and the nominal gap is 6 mm. Leave clearance for the ends of the four countersunk screws.

[Layout SCAD](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/3dpr.scad) · [Layout STL](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/3dpr.stl) · [Native print mesh](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/3dpr_solidcraft.stl) · [Printer project](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/working.3mf) · [Plate assignments](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/plates.yaml) · [Assembly PDF](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/assembly/assembly_instructions.pdf) · [First of 2 indexed pieces](parts/oobb_part_timing_belt_storage_reel_gt2_belt_size_7_diameter_6_depth/part_1/)

## Rebuild the documentation

Edit the full-ID YAML in `config/part_details/` and preserve its taxonomy.

Edit [working_ai.yaml](working_ai.yaml) for descriptions, links and individual design notes. The [templates](showcase/templates/) control the layout. Install the documentation dependencies with `python -m pip install -r showcase/requirements.txt`.

Each design has its own `parts/<full-id>/README_AI.md`. Run `python working_showcase.py` to refresh the workshop sections and `python working_showcase.py --check` to detect drift. Run `python working_showcase.py --render` to rebuild the [Blender scene](showcase/workshop.blend).
<!-- workshop:end -->

Edit the [source declaration](config/part_details). Run `python action_make_all.py --slice` at the root in the configured OOBB environment.
The unfiltered command also refreshes the six-plate catalogue. Use `python action_generate_readmes.py` to refresh documentation alone.

The native SolidCraft outputs use the working_scad recipe. Each part_N STL comes from its declared X station in the native print layout.
The standalone child SCAD embeds the same mesh. The original parent OpenSCAD file remains available for comparison.
Hardware models and exact hashes are recorded in [provenance](source_file/assembly/provenance.json).
The fit report checks both flanges and the screw and nut envelopes. It does not simulate threads, printer tolerances, belt winding or load.

[Build instructions](CATALOGUE_BUILD.md) · [Published files](README.md)
<!-- oobb-presentation:end -->
