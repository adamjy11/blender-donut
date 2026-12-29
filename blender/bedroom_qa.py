"""Verify the native project and then the GLB in a clean background scene."""
import bpy as b, bmesh,sys,json,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path.home()/'.agents/skills/blender-asset-qa/scripts'))
import qa_check
from mathutils import Vector as V
assert b.app.background
day=Path(b.data.filepath).stem=='sunroom'
target=root/'public/models'/('sunroom.glb' if day else 'bedroom.glb')
if day:
    assert b.data.images['forest_slope_4k.hdr'].packed_file
    assert all(i.packed_file for i in b.data.images if i.source=='FILE' and i.users)
    assert b.context.scene.camera.name=='CAM_SideLight'
    assert any(l.type=='SUN' and l.energy>0 for l in b.data.lights)
    assert b.context.scene.render.resolution_x==2400
    assert b.context.scene.render.resolution_y==1600

with target.open('rb') as f:
    assert f.read(4)==b'glTF'
    f.seek(12);size,kind=struct.unpack('<II',f.read(8));data=json.loads(f.read(size))
    print('GLB:',len(data['images']),'embedded textures',len(data['materials']),'materials')
    assert len(data['images'])>=3 and all('bufferView' in im for im in data['images'])
for web in (False,True):
    if web:
        b.ops.wm.read_factory_settings(use_empty=True)
        b.ops.import_scene.gltf(filepath=str(target),merge_vertices=True)
    else:
        assert b.context.scene.camera
        assert all(img.packed_file for img in b.data.images if img.name.startswith('T_'))
    b.context.view_layer.update()
    dg=b.context.evaluated_depsgraph_get()
    meshes=[o for o in b.context.scene.objects if o.type=='MESH']
    bad=[];count=0;z=100
    for o in meshes:
        ob=o.evaluated_get(dg);m=ob.to_mesh()
        bm=bmesh.new();bm.from_mesh(m)
        count+=len(m.loop_triangles)
        # glTF splits vertices where UVs or loop normals differ. Test the geometric
        # surface on a temporary copy without changing those shading seams.
        if web:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        nm=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        if nm or not m.uv_layers or not m.materials or not o.name.startswith('SM_'):bad.append((o.name,nm))
        z=min(z,min((ob.matrix_world@v.co).z for v in m.vertices))
        bm.free();ob.to_mesh_clear()
    print('WEB' if web else 'BLEND',len(meshes),'meshes',count,'tris','minZ',z,'invalid',bad[:20])
    assert len(meshes)>20 and not bad and (not web or abs(z)<.0001)
    if not web:
        # Check the central bed assembly independently. Other furnishings are intentionally separate.
        names=[o.name for o in b.data.collections['COL_Bed'].objects if o.name.startswith(('SM_Frame','SM_Plinth','SM_Mattress','SM_Upholstery','SM_Channel'))]
        rug=b.data.objects['SM_Wool']
        support=max((rug.matrix_world@V(p)).z for p in rug.bound_box)
        low=min((b.data.objects[n].matrix_world@V(p)).z for n in names for p in b.data.objects[n].bound_box)
        assert abs(low-support)<.0001
        # Translate this disposable QA scene to the rug surface.
        for n in names:b.data.objects[n].location.z-=support
        b.context.view_layer.update()
        result=qa_check.run(objects=names,profile='render',eps=.00005,tol=.001,uv=False)
        print('Bed QA',result['pass'],result['errors'][:4],result['warnings'][:6])
        assert result['pass']
