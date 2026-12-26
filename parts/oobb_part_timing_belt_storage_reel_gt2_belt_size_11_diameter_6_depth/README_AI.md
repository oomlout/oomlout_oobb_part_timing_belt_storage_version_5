<!-- oobb-presentation:start -->
# Regenerating the GT2 reels

Edit the [source declaration](../../config/part_details/oobb_part_timing_belt_storage_reel_gt2_belt_size_11_diameter_6_depth/working.yaml). Run `python action_make_all.py --slice --filter oobb_part_timing_belt_storage_reel_gt2_belt_size_11_diameter_6_depth` at the root in the configured OOBB environment.
The unfiltered command also refreshes the six-plate catalogue. Use `python action_generate_readmes.py` to refresh documentation alone.

The native SolidCraft outputs use the working_scad recipe. Each part_N STL comes from its declared X station in the native print layout.
The standalone child SCAD embeds the same mesh. The original parent OpenSCAD file remains available for comparison.
Hardware models and exact hashes are recorded in [provenance](../../source_file/assembly/provenance.json).
The fit report checks both flanges and the screw and nut envelopes. It does not simulate threads, printer tolerances, belt winding or load.

[Build instructions](../../CATALOGUE_BUILD.md) · [Published files](README.md)
<!-- oobb-presentation:end -->
