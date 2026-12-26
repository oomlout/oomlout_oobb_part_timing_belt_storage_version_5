"""Short regression tests for GT2 reel identity, mating faces and hardware."""
from copy import deepcopy
import json

import pytest
import trimesh

from working_assembly import inventory
from working_fit import fitted, verify
from working_oomp_populate import definitions
from working_pieces import flanges, selected
from working_printed_pieces import describe


@pytest.fixture
def reel():
    return next(selected(filter="6_diameter"))


def test_all_original_sizes_have_matching_placements():
    records = definitions()
    assert sorted(p["diameter"] for p in records) == [6, 7, 9, 11]
    for record in records:
        fit = record["fit"]
        poses = fitted(record)
        assert fit["outside_diameter"] == 15 * record["diameter"] - 1
        assert len(poses) == 10
        assert poses["upper"][2] == [180, 0, 0]
        assert [poses[f"screw_{n}"][2][0] for n in range(1, 5)] == [0, 0, 180, 180]
        assert all(poses[f"screw_{n}"][1][:2] == poses[f"nut_{n}"][1][:2] for n in range(1, 5))


def test_shell_order_does_not_change_flange_identity(reel, monkeypatch):
    folder, part = reel
    original = list(flanges(folder, part))
    load = trimesh.Trimesh.split
    monkeypatch.setattr(trimesh.Trimesh, "split", lambda mesh, **kw: load(mesh, **kw)[::-1])
    for (spec, mesh), (same, rebuilt) in zip(original, flanges(folder, part), strict=True):
        assert spec == same
        assert mesh.export(file_type="stl") == rebuilt.export(file_type="stl")


def test_station_and_index_cannot_be_silently_reassigned(reel):
    folder, part = reel
    specs = part["oobb_details"]["printed_pieces"]
    expected = json.loads((folder / "pieces.json").read_bytes())
    assert describe(folder, specs[::-1]) == expected[::-1]
    for row in expected:
        assert row["links"]["a"].endswith(f"/{part['printed_alpha']}_{row['index']}")
        assert row["links"]["bip"].endswith(f"/{part['printed_bip39']}_{row['index']}")
    changed = deepcopy(specs)
    changed[0]["index"] = 2
    with pytest.raises(ValueError, match="reassign"):
        describe(folder, changed)
    specs[0]["centre_x_mm"] += 1
    with pytest.raises(ValueError, match="station"):
        list(flanges(folder, part))


def test_web_and_seat_are_measured_against_prints(reel, tmp_path):
    folder, part = reel
    _, assets = inventory(folder, part["guide"])
    for field, reason in [("lower_web", "grid recess"), ("printed_bore", "through bore")]:
        changed = deepcopy(part)
        changed["fit"][field] += .5
        with pytest.raises(ValueError, match=reason):
            verify(tmp_path, changed, assets)
    assert not (tmp_path / "fit_checks.json").exists()
