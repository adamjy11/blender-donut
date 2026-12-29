"""Runs in the isolated web build from donut.py, preserving the studio file."""
s.cycles.samples=2
s.render.bake.margin=8
s.render.bake.use_selected_to_active=False
for o in [body,icing]:
    b.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    b.context.view_layer.objects.active=o
    m=o.data.materials[0];nt=m.node_tree
    p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    color=p.inputs['Base Color'].links[0].from_socket
    emi=node(nt,'Emission',270,-700)
    link(nt,color,emi.inputs['Color'])
    size=1024 if o==body else 512
    imgs={}
    for kind in ['EMIT','NORMAL','ROUGHNESS']:
        link(nt,(emi if kind=='EMIT' else p).outputs[0],out.inputs[0])
        tex=node(nt,'TexImage',-300,-800)
        im=b.data.images.new('T_'+o.name+'_'+kind,size,size,alpha=False,is_data=kind!='EMIT')
        tex.image=im;nt.nodes.active=tex
        assert 'FINISHED' in b.ops.object.bake(type=kind)
        im.filepath_raw=str(QA/(im.name+'.png'));im.file_format='PNG';im.save();im.pack()
        imgs[kind]=im
    nt.nodes.clear()
    p=node(nt,'BsdfPrincipled',300,0)
    link(nt,p.outputs[0],node(nt,'OutputMaterial',640,0).inputs[0])
    for i,(kind,im) in enumerate(imgs.items()):
        tex=node(nt,'TexImage',-360,320-320*i);tex.image=im
        if kind=='NORMAL':
            n=node(nt,'NormalMap',0,-55)
            link(nt,tex.outputs[0],n.inputs['Color']);link(nt,n.outputs[0],p.inputs['Normal'])
        else:link(nt,tex.outputs[0],p.inputs['Base Color' if kind=='EMIT' else 'Roughness'])
b.ops.object.select_all(action='DESELECT')
for o in food.objects:o.select_set(True)
assert 'FINISHED' in b.ops.export_scene.gltf(filepath=str(ROOT/'public/models/donut.glb'),export_format='GLB',use_selection=True,export_animations=False,export_yup=True,export_tangents=True)
