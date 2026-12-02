"""Build a multi-object Bambu Studio 3MF from the original project as a template.

Keeps the original printer/filament/process settings (project_settings.config) and
plate metadata; replaces the objects with the parts listed in a layout json.
usage: build3mf.py template.3mf layout.json out.3mf "Plate name"
"""
import sys, re, json, uuid, zipfile, numpy as np, trimesh

tpl, layout_json, out, plate_name = sys.argv[1:5]
MESH = {'h1': ('bay/half1.stl', 'plate half 1 (tube) - bayonet'),
        'h2': ('bay/half2.stl', 'plate half 2 - bayonet'),
        'fn': ('bay/funnel_bayonet.stl', 'funnel - 1.6mm grate - bayonet'),
        'cap': ('bay/cap.stl', 'square tube cap')}
P = json.load(open(layout_json))
zin = zipfile.ZipFile(tpl)
ms_tpl = zin.read('Metadata/model_settings.config').decode()
plate_tpl = re.search(r'  <plate>.*?</plate>\n', ms_tpl, re.S).group(0)
plate_tpl = re.sub(r'\s*<model_instance>.*?</model_instance>', '', plate_tpl, flags=re.S)
plate_tpl = re.sub(r'(key="plater_name" value=")[^"]*', lambda m: m.group(1) + plate_name, plate_tpl)

HDR = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
       'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
       'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
       'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n')
objfiles, resources, build, ms_objs, insts, assm, rels, cuts = {}, [], [], [], [], [], [], []
for k, (label, key, rot, x, y) in enumerate(P, start=1):
    t = trimesh.load(MESH[key][0])
    V = t.vertices.copy()
    if rot:
        a = np.radians(rot); c, s = np.cos(a), np.sin(a)
        V[:, :2] = V[:, :2] @ np.array([[c, s], [-s, c]])
    zc = (V[:, 2].min() + V[:, 2].max()) / 2
    V[:, 2] -= zc
    if key == 'fn' or key.startswith('h'):
        assert abs(zc) < 1e-3, (label, zc)   # these were already centred
    tz = -V[:, 2].min()
    mid, oid = 2 * k - 1, 2 * k
    path = f'3D/Objects/object_{k}.model'
    vx = ''.join(f'     <vertex x="{a:.7g}" y="{b:.7g}" z="{c:.7g}"/>\n' for a, b, c in V)
    tr = ''.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in t.faces)
    objfiles[path] = (HDR + ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                      f'  <object id="{mid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n{vx}    </vertices>\n'
                      f'    <triangles>\n{tr}    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n')
    resources.append(f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                     f'    <component p:path="/{path}" objectid="{mid}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                     '   </components>\n  </object>\n')
    T = f'1 0 0 0 1 0 0 0 1 {x:.6f} {y:.6f} {tz:.6f}'
    build.append(f'  <item objectid="{oid}" p:UUID="{uuid.uuid4()}" transform="{T}" printable="1"/>\n')
    name = f'{label} - {MESH[key][1]}'
    nf = len(t.faces)
    ms_objs.append(f'  <object id="{oid}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>\n'
                   f'    <metadata face_count="{nf}"/>\n    <part id="{mid}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                   f'      <metadata key="name" value="{name}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                   f'      <metadata key="source_file" value="{name}.stl"/>\n      <metadata key="source_object_id" value="0"/>\n'
                   '      <metadata key="source_volume_id" value="0"/>\n      <metadata key="source_offset_x" value="0"/>\n'
                   f'      <metadata key="source_offset_y" value="0"/>\n      <metadata key="source_offset_z" value="{tz:.6f}"/>\n'
                   f'      <mesh_stat face_count="{nf}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                   '    </part>\n  </object>\n')
    insts.append(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n      <metadata key="instance_id" value="0"/>\n'
                 f'      <metadata key="identify_id" value="{600 + k}"/>\n    </model_instance>\n')
    assm.append(f'   <assemble_item object_id="{oid}" instance_id="0" transform="{T}" offset="0 0 0" />\n')
    rels.append(f' <Relationship Target="/{path}" Id="rel-{k}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n')
    cuts.append(f' <object id="{k}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>\n')

main = zin.read('3D/3dmodel.model').decode()
main = re.sub(r'<resources>.*?</resources>', lambda _: '<resources>\n' + ''.join(resources) + ' </resources>', main, flags=re.S)
main = re.sub(r'<build ([^>]*)>.*?</build>', lambda m: f'<build {m.group(1)}>\n' + ''.join(build) + ' </build>', main, flags=re.S)
main = re.sub(r'(<metadata name="Title">)[^<]*', lambda m: m.group(1) + plate_name, main)
plate = plate_tpl.replace('  </plate>', ''.join(insts) + '  </plate>')
ms = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + ''.join(ms_objs) + plate +
      '  <assemble>\n' + ''.join(assm) + '  </assemble>\n</config>\n')
SKIP = {'3D/3dmodel.model', 'Metadata/model_settings.config', '3D/_rels/3dmodel.model.rels',
        'Metadata/cut_information.xml', 'Metadata/slice_info.config', 'Metadata/plate_1.json'}
zout = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
for item in zin.infolist():
    if item.filename in SKIP or item.filename.startswith('3D/Objects/'):
        continue
    zout.writestr(item, zin.read(item.filename))
zout.writestr('3D/3dmodel.model', main)
for p, s in objfiles.items():
    zout.writestr(p, s)
zout.writestr('3D/_rels/3dmodel.model.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n' + ''.join(rels) + '</Relationships>')
zout.writestr('Metadata/model_settings.config', ms)
zout.writestr('Metadata/cut_information.xml', '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + ''.join(cuts) + '</objects>\n')
zout.close()
print('wrote', out, len(P), 'objects')
