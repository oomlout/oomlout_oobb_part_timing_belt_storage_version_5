"""Measure printed faces and check fitted OOMP hardware against both native flanges."""
import json
import numpy as np
import trimesh

from working_printed_pieces import digest


def hardware_mesh(path):
    # glTF has Y up in metres. Blender imports that axis as Z up.
    model = trimesh.load_scene(path).to_geometry()
    model.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
    model.apply_scale(1000)
    return model


def fitted(part):
    fit=part['fit']
    d=part['oobb_details']
    half=fit['stack']/2
    p=d['fastener_pitch']/2
    if abs(half - d['depth']/2 - d['depth_side'])>.001 or d['depth']!=fit['belt_gap']:
        raise ValueError('The flange and hub thicknesses disagree')
    result={'lower':('lower',[0,0,-half],[0,0,0]),'upper':('upper',[0,0,half],[180,0,0])}
    for i,(x,y,sign) in enumerate(((p,p,1),(-p,-p,1),(p,-p,-1),(-p,p,-1)),1):
        tip=sign*(half-fit['head_recess']-fit['screw_length'])
        nut=-sign*(half-fit['nut_depth']+fit['nut_thickness'])
        result[f'screw_{i}']=('screw',[x,y,tip],[0 if sign==1 else 180,0,0])
        result[f'nut_{i}']=('nut',[x,y,nut],[0 if sign==1 else 180,0,0])
    return result


def verify(folder,part,assets,**kwargs):
    tolerance=kwargs.get('fit_tolerance',.015)
    fit=part['fit']
    poses=fitted(part)
    originals={}
    for key,(path,_) in assets.items():
        originals[key]=hardware_mesh(path) if path.suffix=='.glb' else trimesh.load_mesh(path)
    screw=originals['screw']
    nut=originals['nut']
    if not np.allclose(screw.extents,[2*fit['head_radius'],2*fit['head_radius'],fit['screw_length']],atol=tolerance):
        raise ValueError('Wrong screw model')
    if not np.allclose(nut.extents[1:],[fit['nut_across_flats'],fit['nut_thickness']],atol=tolerance):
        raise ValueError('Wrong nut model')
    if fit['nut_corner_radius']*np.sqrt(3) <= fit['nut_across_flats']:
        raise ValueError('Nut does not fit the hex pocket')
    meshes={}
    for key,(role,pos,rot) in poses.items():
        mesh=originals[role].copy()
        mesh.apply_transform(trimesh.transformations.euler_matrix(*np.radians(rot)))
        mesh.apply_translation(pos)
        if not mesh.is_volume:
            raise ValueError(f'Unclosed assembly item {key}')
        meshes[key]=mesh
    half=fit['stack']/2
    for side,sign in (('lower',-1),('upper',1)):
        vertices=meshes[side].vertices
        # The outer perforation at the witness grid point is blind on the lower half.
        xy=fit['grid_probe_xy']
        witness=vertices[np.linalg.norm(vertices[:,:2]-xy,axis=1)<4]
        web=fit['lower_web'] if side=='lower' else 0
        if not len(witness) or abs(half-max(sign*witness[:,2])-web)>tolerance:
            raise ValueError(f'Check the flange orientation and grid recess at {side}')
        for i in range(1,5):
            x,y,_=poses[f'screw_{i}'][1]
            r=np.linalg.norm(vertices[:,:2]-[x,y],axis=1)
            depth=half-sign*vertices[:,2]
            top=r[(r<4)&(np.abs(depth)<.001)]
            bore=r[(r<4)&(np.abs(depth-half)<.001)]
            head=(i<=2)==(sign==1)
            radius=fit['countersink_radius'] if head else fit['nut_corner_radius']
            if not len(top) or not np.allclose(top,radius,atol=tolerance) or not len(bore) or not np.allclose(bore,fit['printed_bore']/2,atol=tolerance):
                raise ValueError(f'Wrong seat or through bore at {side} {i}')
            shoulder=fit['countersink_depth'] if head else fit['nut_depth']
            if not np.any((r<4)&(np.abs(depth-shoulder)<.001)):
                raise ValueError(f'Pocket depth mismatch at {side} {i}')
    # Four screw/nut pairs share threaded volumes intentionally. Compare each
    # hardware family only with the printed plastic.
    collisions={}
    for role in ('screw','nut'):
        group=trimesh.util.concatenate([meshes[f'{role}_{i}'] for i in range(1,5)])
        for side in ('lower','upper'):
            overlap=trimesh.boolean.intersection([meshes[side],group],engine='manifold')
            collisions[f'{side}_{role}']=abs(float(overlap.volume)) if len(overlap.faces) else 0.0
            if collisions[f'{side}_{role}']>.0001:
                raise ValueError(f'Hardware intersects printed parts {collisions}')
    projection=fit['screw_length']+fit['head_recess']-fit['stack']
    engagement=projection+fit['nut_depth']-fit['nut_thickness']
    if engagement<.5 or projection>2:
        raise ValueError('Check exposed threads and side clearance')
    result=dict(status='PASS',source_sha256={k:digest(v[0]) for k,v in assets.items()},
                station_count=4,faces_checked=2,overlap_mm3=collisions,tip_past_nut_mm=round(engagement,3),
                tip_past_flange_mm=round(projection,3),scope='CAD clearance only. Thread engagement and fit need a physical trial.')
    (folder/'fit_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    return result
