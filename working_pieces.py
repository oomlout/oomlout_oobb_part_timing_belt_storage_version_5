"""Extract stable physical flanges from their declared native print stations."""
from pathlib import Path
import json

import numpy as np
import trimesh

import working_printed_pieces as printed
from catalogue import ROOT, records


def selected(**kwargs):
    root = Path(kwargs.get('root', ROOT))
    token = kwargs.get('filter', '')
    for folder, part in records(root):
        if token in part['id'] and part.get('oobb_type') == 'storage_reel':
            yield folder, part


def flanges(folder, part):
    """Identify each half by its specified X coordinate, independent of shell order."""
    source = folder / '3dpr_solidcraft.stl'
    bodies = list(trimesh.load_mesh(source).split(only_watertight=False))
    layout = part['oobb_details']
    specs = layout['printed_pieces']
    if len(bodies) != 2 or [row['role'] for row in specs] != ['lower', 'upper']:
        raise ValueError(f"Expected a lower and upper flange for {folder}")
    for spec in specs:
        x = spec['centre_x_mm']
        matches = [i for i,m in enumerate(bodies) if abs(m.bounds[:,0].mean()-x) < .01]
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous print station {x} mm")
        mesh = bodies.pop(matches[0])
        height = part['fit']['stack']/2
        if (not mesh.is_volume or mesh.body_count != 1
                or not np.allclose(mesh.bounds[:,2],[-height,0],atol=.001)
                or abs(mesh.extents[0]-part['fit']['outside_diameter']) > .01):
            raise ValueError(f"Unexpected flange geometry at {x} mm")
        mesh.apply_translation([-x, 0, height])
        yield spec, mesh


def export(folder, part, **kwargs):
    # Embed the actual native facets so the downloaded SCAD also works on its own.
    specs = part['oobb_details']['printed_pieces']
    printed.describe(folder,specs)
    for spec, mesh in flanges(folder,part):
        path = folder / ('3dpr_' + spec['role'])
        mesh.export(path.with_suffix('.stl'))
        vertices = json.dumps(mesh.vertices.tolist(),separators=(',',':')).replace('],[','],\n[')
        faces = json.dumps(mesh.faces[:,::-1].tolist(),separators=(',',':')).replace('],[','],\n[')
        code = (f"// {part['id']} / {spec['role']} in mm. Regenerate from config/part_details.\n"
                f"polyhedron(points=[\n{vertices[1:-1]}\n], faces=[\n{faces[1:-1]}\n], convexity=24);\n")
        path.with_suffix('.scad').write_text(code,encoding='utf8')
    return printed.publish(folder,specs,**kwargs)


def main(**kwargs):
    token = kwargs.get('filter', '')
    found = False
    for folder,part in selected(**kwargs):
        export(folder,part,**kwargs)
        found = True
    if not found:
        raise ValueError(f'No printable reel matches {token!r}')


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--filter',default='')
    main(**vars(parser.parse_args()))
