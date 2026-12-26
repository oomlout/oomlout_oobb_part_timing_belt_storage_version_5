"""Resolve each GT2 reel from its full-ID project_base declaration."""
from pathlib import Path
import yaml

from oomp_populate_helper import build_oomp_id, write_extras

ROOT = Path(__file__).resolve().parent


def definitions(**kwargs):
    source = Path(kwargs.get("root", ROOT)) / "config/part_details"
    selection = kwargs.get("filter", "")
    parts = []
    for path in sorted(source.glob("*/working.yaml")):
        record = yaml.safe_load(path.read_bytes())
        identity = "_".join(record[f"taxonomy_{i}"] for i in range(1, 16) if record.get(f"taxonomy_{i}"))
        if path.parent.name != identity:
            raise ValueError(f"Expected folder {identity} for {path}")
        if selection and selection not in identity:
            continue
        details = record["oobb_details"]
        if (record["taxonomy_6"] != f"{details['diameter']}_diameter"
                or record["taxonomy_7"] != f"{details['depth']}_depth"
                or record["oobb_type"] != details["oobb_type"]):
            raise ValueError(f"Conflicting dimensions or type for {identity}")
        for key in ("belt_size", "diameter", "depth"):
            record[key] = details[key]
        details.update({k:v for k,v in record.items() if k.startswith("taxonomy_")})
        parts.append(record)
    if not parts:
        raise ValueError(f"No reel definitions match {selection!r}")
    return parts


def main(**kwargs):
    selection = kwargs.get("filter", "")
    root = kwargs.get("root", ROOT)
    parts = definitions(root=root, filter=selection)
    import working_oomp_populate_extra_detail
    working_oomp_populate_extra_detail.main(extras=parts)
    write_extras(parts)
    return parts


if __name__ == "__main__":
    main()
