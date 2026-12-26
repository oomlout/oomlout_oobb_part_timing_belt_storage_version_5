"""Publish the reel catalogue, indexed bill of materials and illustrated instructions."""
import json
from pathlib import Path
import sys
import yaml

from catalogue import ROOT, NOTICE, ORIGIN, generated, relative

sys.path.insert(0,str(ROOT/'components/print_profiles'))
from print_project_readmes import render_part_print_summary

REPO = "oomlout_oobb_part_timing_belt_storage_version_5"
SITE = "https://oomlout.github.io/" + REPO + "/"


def viewer(folder):
    return SITE + "parts/" + folder.name + "/assembly/assembly_instructions.html"


def part_body(part, folder, page):
    root=folder.parent.parent
    book=folder/'assembly'
    data=json.loads((book/'assembly_manifest.json').read_bytes())
    fit=part['fit']
    items=data['parts']
    def link(label,target):
        return f"[{label}]({relative(folder/target,page)})"
    def picture(label,target,width):
        image=relative(folder/target,page)
        return f'[<img src="{image}" width="{width}" alt="{label}">]({image})'

    lines=[f"# {part['display_name']}",NOTICE,
           f"[Open assembly guide]({viewer(folder)}) · "+' · '.join(link(label,path) for label,path in (
               ("PDF","assembly/assembly_instructions.pdf"),("Offline HTML","assembly/assembly_instructions.html"),
               ("Print project","working.3mf"),("Parts CSV","assembly/parts.csv"))),
           picture("Assembled reel","assembly/assembled.png",480),
           "## Summary",
           f"The two printed flanges measure {fit['outside_diameter']} mm across and leave a {fit['belt_gap']} mm nominal gap for GT2 timing belt. "
           f"The hub is {part['oobb_details']['hub_diameter']} mm in diameter. Check the actual belt width before printing.",
           link("Catalogue",root/'README.md')+" · "+link("Build notes","README_AI.md")+" · "+link("Editable definition",root/'config/part_details'/folder.name/'working.yaml'),
           "## Details",f"Full OOMP ID   `{folder.name}`",
           picture("Print orientation and dimensions","3dpr_presentation.png",640),
           ' · '.join(link(title,name) for title,name in (("Native print STL","3dpr_solidcraft.stl"),
               ("STEP","3dpr.step"),("SolidCraft","3dpr.solidcraft"),("Nominal STL","true_solidcraft.stl"),
               ("OpenSCAD comparison","3dpr.scad"),("Metadata","working.yaml"),("Fit checks","fit_checks.json"))),
           "## Parts",render_part_print_summary(folder,page.parent,root),
           "Print each flange once with the flat outside face on the bed. Teal identifies the prints in the illustrations. The printer profile uses black PLA."]
    table=['| Preview | Flange | Plate | Short code | Downloads |','| --- | --- | --- | --- | --- |']
    for row in json.loads((folder/'pieces.json').read_bytes()):
        item=items[row['role']]
        leaf=Path(row['folder'])
        thumb=link(f'<img src="{relative(folder/leaf/"3dpr.png",page)}" width="110" alt="{row["name"]}">',leaf)
        table.append(f"| {thumb} | {link(row['name'],leaf)} | {row['plate']} | [{item['md5_6_alpha']}]({item['short_url']}) | "
                     f"{link('STL',leaf/'3dpr.stl')} · {link('OpenSCAD',leaf/'3dpr.scad')} · {link('Preview',leaf/'3dpr.png')} |")
    lines.append('\n'.join(table))
    for item in data['summary_inventory']['hardware']:
        lines.append(f"- {item['quantity']} × [{item['name']}]({item['identity_source']})")
    lines.extend(["Use part names for direct links if a short code is unavailable.",
                  "## Assembly",part['guide']['notes'][-1]])
    for i,step in enumerate(data['steps'],1):
        links=[]
        for key,qty in step['loose_parts'].items():
            item=items[key]
            name=link(item['name'],f"part_{item['index']}") if 'index' in item else f"[{item['name']}]({item['identity_source']})"
            links.append(f"{qty} × {name} ([{item['md5_6_alpha']}]({item['short_url']}))")
        lines.extend([f"### {i}. {step['title']}",step['action'],' · '.join(links),
                      picture(step['title'],f"assembly/cards/step_{i:02d}.png",520)])
    lines.extend(["The fastener selection is based on CAD clearance. Physical fit and winding have yet to be tested.",
                  link("Full assembly record","assembly/assembly_manifest.json")+" · "+link("All piece codes","pieces.json")])
    return '\n\n'.join(lines)


def catalogue_body(root, active, cfg, discovery):
    active=sorted(active,key=lambda pair:pair[1]['diameter'])
    folder,example=next((pair for pair in active if pair[1]['id']==cfg['example_id']),active[0])
    target=folder.relative_to(root).as_posix()
    hero=f"[<img src=\"{target}/assembly/thumbnail.png\" width=\"460\" alt=\"{example['display_name']}\">]({target}/)"
    lines=['# '+cfg['title'],cfg['summary'],NOTICE,
           f"[Choose a reel](#parts) · [Open the {example['fit']['outside_diameter']} mm guide]({viewer(folder)}) · "
           f"[Download PDF]({target}/assembly/assembly_instructions.pdf) · [All assembly guides](#assembly)",
           hero,'## Summary',
           "Choose the outside diameter for the amount of belt you need to store. Each reel has a 45 mm hub, a 6 mm nominal gap and two printed flanges. The belt is separate.",
           "Built with [OOBB version 5](https://github.com/oomlout/oomlout_oobb_version_5) and hardware models from the OOMP screw and bolt catalogues. "+ORIGIN,
           "## Details","The countersinks alternate between the two faces. Use four M3 × 10 mm countersunk screws and four M3 hex nuts per reel. "
           "This CAD-based selection leaves about 1.5 mm of screw tip beyond each face. Check side clearance and belt fit on a trial print.",
           f"[Browse by taxonomy]({discovery}/) · [Build and maintenance](CATALOGUE_BUILD.md) · [Regeneration notes](README_AI.md)",
           "## Parts"]
    table=['| Reel | Outside diameter | Plates to print | Downloads |','| --- | --- | --- | --- |']
    guides=['| Reel | Interactive guide | Downloads |','| --- | --- | --- |']
    for source,part in active:
        path=source.relative_to(root).as_posix()
        name=f"{part['fit']['outside_diameter']} mm"
        n=yaml.safe_load((source/'plates.yaml').read_bytes())['total_plates']
        plates='1' if n==1 else '1 and 2'
        image=f'[<img src="{path}/assembly/thumbnail.png" alt="{name} reel" width="155">]({path}/)'
        table.append(f"| {image} | [{name}]({path}/) | {plates} | [3MF]({path}/working.3mf) · [STL]({path}/3dpr_solidcraft.stl) · [STEP]({path}/3dpr.step) |")
        guides.append(f"| [{name}]({path}/) | [Open guide]({viewer(source)}) | [PDF]({path}/assembly/assembly_instructions.pdf) · [Offline HTML]({path}/assembly/assembly_instructions.html) · [Parts CSV]({path}/assembly/parts.csv) |")
    lines.extend(['\n'.join(table),'## 3D Print',
                  "[Combined printer projects](output/main/) · [Plate index](output/main/README.md). The four reels occupy six plates. Select just the plates for your size. "
                  "The 3MF files use the native SolidCraft geometry and retain the original black PLA profile for a Bambu Lab P1S with a 0.4 mm nozzle.",
                  '## Assembly',cfg['assembly'],'\n'.join(guides)])
    return '\n\n'.join(lines)


def maintenance(root, active):
    for folder,part in [(root,None),*active]:
        page=folder/'README_AI.md'
        definition=root/'config/part_details'
        if part:
            definition=definition/folder.name/'working.yaml'
        command='python action_make_all.py --slice'
        if part:
            command+=' --filter '+folder.name
        text=f"""# Regenerating the GT2 reels

Edit the [source declaration]({relative(definition,page)}). Run `{command}` at the root in the configured OOBB environment.
The unfiltered command also refreshes the six-plate catalogue. Use `python action_generate_readmes.py` to refresh documentation alone.

The native SolidCraft outputs use the working_scad recipe. Each part_N STL comes from its declared X station in the native print layout.
The standalone child SCAD embeds the same mesh. The original parent OpenSCAD file remains available for comparison.
Hardware models and exact hashes are recorded in [provenance]({relative(root/'source_file/assembly/provenance.json',page)}).
The fit report checks both flanges and the screw and nut envelopes. It does not simulate threads, printer tolerances, belt winding or load.

[Build instructions]({relative(root/'CATALOGUE_BUILD.md',page)}) · [Published files](README.md)
"""
        page.write_text(generated(page,text),encoding='utf8')
