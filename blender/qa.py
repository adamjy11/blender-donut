import bpy as b,sys,json,bmesh
from pathlib import Path
root=Path(__file__).resolve().parents[1]
(root/'_qa').mkdir(exist_ok=True)
sys.path.insert(0,str(Path.home()/'.agents/skills/blender-asset-qa/scripts'))
import qa_check
web=sys.argv[-1]=='web'
if web:
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.gltf(filepath=str(root/'public/models/donut.glb'),merge_vertices=True)
    obs=list(b.context.scene.objects)
else: obs=list(b.data.collections['COL_Donut'].objects)
obs=[o for o in obs if o.type=='MESH']
assert len(obs)==3
b.context.view_layer.update()
dg=b.context.evaluated_depsgraph_get()
count=0
for o in obs:
    ob=o.evaluated_get(dg)
    m=ob.to_mesh()
    bm=bmesh.new();bm.from_mesh(m)
    bad=sum(not e.is_manifold for e in bm.edges)
    count+=len(m.loop_triangles)
    print(o.name,len(m.loop_triangles),'tris',tuple(round(v*1000,2) for v in o.dimensions),'mm, nonmanifold',bad,'uv',len(m.uv_layers))
    assert not bad and len(m.uv_layers) and bm.calc_volume(signed=True)>0
    bm.free();ob.to_mesh_clear()
assert not web or count<100000
result=qa_check.run(objects=[o.name for o in obs],profile='game' if web else 'render',eps=.00001,tol=.00025,max_tris=650000)
(root/'_qa'/('web.json' if web else 'render.json')).write_text(json.dumps(result,indent=2,default=str))
print('Triangles',count,'pass',result.get('pass'),'errors',str(result['errors'])[:500],'warnings',str(result['warnings'])[:500])
assert result['pass']
