"""Cross-check generated GT2 reel files. Add --scad and --browser for release tests."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

import numpy as np
from PIL import Image
import pymupdf
import trimesh
import yaml

import catalogue
from working_oomp_populate import definitions
from working_assembly import inventory
from working_fit import fitted
from working_pieces import ROOT, flanges, selected
from working_printed_pieces import describe, digest


def require(condition, context):
    if not condition:
        raise ValueError(f"Verification failed for {context}")


def load(path):
    return yaml.safe_load(path.read_bytes())


def native_exports(folder):
    for mode in ("3dpr", "true"):
        record = json.loads((folder / f"{mode}_solidcraft_manifest.json").read_bytes())
        require(record["status"] == "success" and record["part_id"] == folder.name
                and record["mode"] == mode, folder)
        expected = {"solidcraft": mode + ".solidcraft", "step": mode + ".step",
                    "stl": mode + "_solidcraft.stl"}
        require({a["format"]: a["sha256"] for a in record["artifacts"]} ==
                {kind: digest(folder / path) for kind, path in expected.items()}, folder)


def standalone(leaf, mesh):
    with TemporaryDirectory() as td:
        source = Path(td) / "print.scad"
        target = source.with_suffix(".stl")
        shutil.copyfile(leaf / "3dpr.scad", source)
        subprocess.run([catalogue.openscad(), "--hardwarnings", "--export-format", "binstl",
                        "-o", target, source], cwd=td, check=True, timeout=180)
        rebuilt = trimesh.load_mesh(target)
        require(rebuilt.is_volume and rebuilt.body_count == 1, leaf)
        require(np.allclose(rebuilt.bounds, mesh.bounds, atol=.001), leaf)
        require(np.isclose(rebuilt.volume, mesh.volume, rtol=1e-5), leaf)


def pieces(folder, part, scad):
    specs = part["oobb_details"]["printed_pieces"]
    rows = describe(folder, specs)
    require(rows == json.loads((folder / "pieces.json").read_bytes()), folder)
    plates = {}
    for (spec, mesh), row in zip(flanges(folder, part), rows, strict=True):
        leaf = folder / row["folder"]
        require(load(leaf / "piece.yaml") == row, leaf)
        for ext in ("scad", "stl"):
            require(digest(folder / f"3dpr_{row['role']}.{ext}") == digest(leaf / f"3dpr.{ext}"), leaf)
        source = leaf / "3dpr.stl"
        require(mesh.export(file_type="stl") == source.read_bytes(), source)
        require(abs(mesh.bounds[0, 2]) < .001, source)
        with Image.open(leaf / "3dpr.png") as png:
            require(png.getbbox() and min(png.size) >= 200, leaf)
        if scad:
            standalone(leaf, mesh)
        plates.setdefault(row["plate"], []).append((source.relative_to(ROOT).as_posix(), spec["name"]))
    return {(folder.name, n): rows for n, rows in plates.items()}


def check_project(folder, expected):
    index = load(folder / "plates.yaml")
    require(index["total_plates"] == len(expected), folder)
    require(digest(ROOT / index["template"]) == index["template_sha256"], folder)
    require(len(index["files"]) == len(index.get("slice_validation", [])) == 1,
            f"{folder} (regenerate with --slice)")
    record = index["files"][0]
    proof = index["slice_validation"][0]
    archive = folder / record["file"]
    require(proof["file"] == archive.name and digest(archive) == proof["sha256"] == record["sha256"], archive)
    counts = Counter()
    with zipfile.ZipFile(archive) as project:
        require(project.testzip() is None, archive)
    for n, (plate, sliced) in enumerate(zip(record["plates"], proof["plates"], strict=True), 1):
        identity = plate["part_id"]
        counts[identity] += 1
        rows = expected[identity, counts[identity]]
        require(plate["plate"] == sliced["plate"] == n, archive)
        require(plate["printed_pieces"] == sliced["objects"] == len(rows), archive)
        require(plate["source_stls"] == [key for key, _ in rows], archive)
        require(plate["source_sha256"] == [digest(ROOT / key) for key, _ in rows], archive)
        require([(item["name"], item["filament"]) for item in plate["objects"]] ==
                [(name, 1) for _, name in rows], archive)
        require(sliced["filament_slots"] == [1] and sliced["gcode_bytes"] > 0
                and not sliced["warnings"] and not sliced["filament_changes"], archive)
    require(counts == Counter(identity for identity, _ in expected), archive)


def guide(folder, part, browser):
    output = folder / "assembly"
    items, assets = inventory(folder, part["guide"])
    fit = json.loads((folder / "fit_checks.json").read_bytes())
    require(fit["status"] == "PASS" and max(fit["overlap_mm3"].values()) <= .0001, folder)
    require(fit["source_sha256"] == {k: digest(v[0]) for k, v in assets.items()}, folder)
    report = json.loads((output / "validation.json").read_bytes())
    book = json.loads((output / "assembly_manifest.json").read_bytes())
    require(report["status"] == "passed" and report["physical_items"] == book["physical_item_count"] == 10, output)
    require(book["print_layout_sha256"] == digest(folder / "3dpr_solidcraft.stl"), output)
    require(book["parts"] == items and book["placements"] == json.loads(json.dumps(fitted(part))), output)
    with (output / "parts.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == len(items) == len({row["key"] for row in rows}) == 4, output)
    for row in rows:
        item = items[row["key"]]
        for field in ("id", "name", "short_url", "identity_source", "quantity"):
            require(row[field] == str(item[field]), row)
    introduced = []
    require(len(book["steps"]) == 4, output)
    for step, config in zip(book["steps"], part["guide"]["steps"], strict=True):
        require(all(step[k] == v for k, v in config.items()), config["title"])
        introduced.extend(step["add"])
        require(introduced == step["cumulative"], output)
    require(Counter(introduced) == Counter(book["placements"].keys()), output)
    pdf = output / "assembly_instructions.pdf"
    with pymupdf.open(pdf) as doc:
        require(len(doc) == 8, pdf)
        for page in doc:
            require(np.allclose([page.rect.width, page.rect.height], np.array([297, 210])*72/25.4, atol=.05), pdf)
            for block in page.get_text("blocks"):
                require(page.rect.contains(pymupdf.Rect(block[:4])), (pdf, page.number, block[:4]))
        for page in (doc[2], doc[3]):
            links = {link.get("uri") for link in page.get_links()}
            for item in items.values():
                require({item["identity_source"], item["short_url"]} <= links, (pdf, item))
    if browser:
        from presentation.scripts.lib.verify_offline import verify
        verify(pdf.with_suffix(".html"), pdf)


def readme_images(folders):
    import markdown
    from playwright.sync_api import sync_playwright
    with TemporaryDirectory() as td, sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        for n, folder in enumerate(folders):
            source = (folder / "README.md").read_text(encoding="utf8")
            preview = Path(td) / f"preview{n}.html"
            body = markdown.markdown(source, extensions=["tables"])
            preview.write_text(f'<meta charset="utf-8"><base href="{folder.as_uri()}/">{body}', encoding="utf8")
            page.goto(preview.as_uri())
            require(page.locator("img").count() > 0, folder)
            page.evaluate("Promise.all([...document.images].map(image => image.decode()))")
        browser.close()


def main(**kwargs):
    scad = kwargs.get("scad", False)
    browser = kwargs.get("browser", False)
    root = ROOT / "source_file/assembly"
    for asset in json.loads((root / "provenance.json").read_bytes()):
        require(digest(root / asset["file"]) == asset["sha256"], asset["id"])
    catalogue.verify()
    folders = [ROOT]
    combined = {}
    for folder, part in selected():
        folders.append(folder)
        print("Checking", folder.name, flush=True)
        definition, = definitions(filter=folder.name)
        materialized = load(ROOT / "parts_source" / folder.name / "working.yaml")
        require(all(materialized[key] == part[key] == val for key, val in definition.items()), folder)
        native_exports(folder)
        local = pieces(folder, part, scad)
        check_project(folder, local)
        combined.update(local)
        guide(folder, part, browser)
    require({p.parent.name for p in ROOT.glob("config/part_details/*/working.yaml")}
            == {p.name for p in folders[1:]}, "declaration coverage")
    check_project(ROOT / "output/main", combined)
    if browser:
        readme_images(folders)
    print(f"Verified {len(folders)-1} reels, {sum(map(len, combined.values()))} printed pieces, "
          f"{len(combined)} plates and all guide inventories.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--scad", action="store_true")
    main(**vars(parser.parse_args()))
