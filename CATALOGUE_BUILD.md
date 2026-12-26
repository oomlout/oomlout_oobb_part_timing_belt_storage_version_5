# Rebuilding the GT2 reel catalogue

Use Python 3.12 with [OOBB v5](https://github.com/oomlout/oomlout_oobb_version_5/tree/32c7b75ad43c186c4579453441df98ff9bb18fe9) and [OOMP v5](https://github.com/oomlout/oomlout_oomp_version_5/tree/8e5bd6867dc8c8b3b16f5bf0bb8a824fcc083704) on `PYTHONPATH`. The links identify the revisions used for this build. The normal build skips desktop automation.

Install OpenSCAD, Blender, Bambu Studio and the SolidCraft CLI with the project_base helper. Adjust the [SolidCraft configuration](solidcraft/config.json) or set `OOBB_SOLIDCRAFT_ROOT` and `OOBB_SOLIDCRAFT_PYTHON` for your installation. If needed, set `OPENSCAD_EXE`, `BLENDER_EXE` and `BAMBU_STUDIO_EXE`. Install the presentation and verification dependencies in the OOBB environment.

```powershell
python -m pip install -r requirements-catalogue.txt
python -m playwright install chromium
python action_make_all.py --slice
python -m pytest -q
python working_verify.py --browser --scad
```

## Choose an entry point

- Edit [one declaration per reel](config/part_details/). Each YAML file holds the dimensions in millimetres, flange roles, print stations, plate numbers, hardware, fit assumptions and illustrated steps.
- `python action_make_all.py --filter 7_diameter --slice` rebuilds the 104 mm reel in an existing catalogue. A filtered run preserves the combined project. The unfiltered command updates the whole catalogue.
- `python action_generate_readmes.py` refreshes the catalogue, taxonomy links and paired READMEs using existing assembly and print files. Keep manual text outside the generated markers.
- `python working_pieces.py`, `python working_3mf.py --slice` and `python working_assembly.py` refresh the physical pieces, print projects and guides from the current native STL files. Run them in that order after materialising changes.

## Build stages

1. `working_oomp_populate.py` checks taxonomy IDs and writes `parts_source/<id>/working.yaml`. `working_oomp.py` merges each record into its matching `parts/<id>/` folder. The four original diameters are 6, 7, 9 and 11 OOBB units.
2. `working_scad.py` supplies the shared recipe. SolidCraft exports printable and nominal CAD, STEP and STL files. The production mesh is `3dpr_solidcraft.stl`. Earlier OpenSCAD meshes are comparison files. Native construction can take several minutes per mode on the larger reels. See `build/solidcraft/runs/latest_run.json` for diagnostics.
3. `render_parts.py` makes the catalogue sheets. `working_pieces.py` selects each flange at its declared print station, translates it to bed height zero and exports a native STL and self-contained OpenSCAD polyhedron. The editable dimensional recipe stays with the parent design.
4. `working_3mf.py` preserves the native print orientations and black PLA in slot 1. The 89 and 104 mm reels each use one plate. The 134 and 164 mm reels each require both plates. Check the [plate records](output/main/plates.yaml) after slicing.
5. `working_fit.py` verifies the two flange faces, four fastener stations, clearances and nominal tip projection. `working_assembly.py` uses those placements for cumulative Blender renders and the OOBB booklet. It uses local [OOMP hardware models](source_file/assembly/provenance.json). Each HTML viewer embeds its own final PDF.
6. `catalogue.py` and `working_documentation.py` update the canonical and navigation pages. The release check compares physical counts, mesh sources, printer files, slicing results, links and PDF pages. Browser checks require the Playwright Chromium installation above.

The M3 screw length is a design choice based on the modelled seating depth and nut thickness. Allow approximately 1.5 mm of exposed tip on both sides. Trial-fit the hardware and actual belt. Winding, thread fit, print tolerances and usable capacity have not been physically tested.
