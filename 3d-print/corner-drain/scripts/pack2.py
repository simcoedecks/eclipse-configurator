"""Replace object meshes in a Bambu 3MF, keeping all print settings and placement."""
import sys, re, zipfile, trimesh
src3mf, out = sys.argv[1], sys.argv[2]
# object model file -> (stl, old name, new name, object id, part id)
REPL = {
    '3D/Objects/object_1.model': ('bay/half1.stl', '1 tube half (in first)', '1 tube half (in first) - bayonet', '2', '1'),
    '3D/Objects/object_2.model': ('bay/half2.stl', '2 other half (on top)', '2 other half (on top) - bayonet', '4', '3'),
    '3D/Objects/object_3.model': ('bay/funnel_bayonet.stl', 'Funnel (3in flange, fits MB8 too)', 'Funnel - 1.6mm grate - bayonet lugs', '6', '5'),
}
meshes = {k: trimesh.load(v[0]) for k, v in REPL.items()}
zin = zipfile.ZipFile(src3mf)
zout = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
for item in zin.infolist():
    data = zin.read(item.filename)
    if item.filename in REPL:
        t = meshes[item.filename]
        s = data.decode()
        v = ''.join(f'     <vertex x="{x:.7g}" y="{y:.7g}" z="{z:.7g}"/>\n' for x, y, z in t.vertices)
        f = ''.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in t.faces)
        s = re.sub(r'<vertices>.*?</vertices>', lambda _: '<vertices>\n' + v + '    </vertices>', s, flags=re.S)
        s = re.sub(r'<triangles>.*?</triangles>', lambda _: '<triangles>\n' + f + '    </triangles>', s, flags=re.S)
        data = s.encode()
    elif item.filename == 'Metadata/model_settings.config':
        s = data.decode()
        for k, (stl, old, new, oid, pid) in REPL.items():
            n = len(meshes[k].faces)
            s = s.replace(f'value="{old}"', f'value="{new}"')
            s = re.sub(rf'(<object id="{oid}">.*?)<metadata face_count="\d+"/>', lambda m: m.group(1) + f'<metadata face_count="{n}"/>', s, count=1, flags=re.S)
            s = re.sub(rf'(<part id="{pid}".*?)mesh_stat face_count="\d+"', lambda m: m.group(1) + f'mesh_stat face_count="{n}"', s, count=1, flags=re.S)
        data = s.encode()
    elif item.filename == 'Metadata/slice_info.config':
        s = data.decode()
        for stl, old, new, oid, pid in REPL.values():
            s = s.replace(f'name="{old}"', f'name="{new}"')
        data = s.encode()
    zout.writestr(item, data)
zout.close()
