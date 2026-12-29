"""A separate daylight study of the Amber Dusk set. Run from a fresh Blender CLI."""
import bpy as b,runpy,sys,random,math,subprocess
from pathlib import Path
from mathutils import Vector as V,noise
from math import sin,cos,pi,tau,exp,radians
assert b.app.background
root=Path(__file__).resolve().parents[1]
work=root/'_qa'/'sun'
work.mkdir(exist_ok=True,parents=True)
task=sys.argv[-1]
web=task=='sun-web'
assert task in ['sun-test','sun-final','sun-web']
base=runpy.run_path(str(root/'blender/bedroom.py'))
s=base['s'];cam=s.camera;C=base['col'];box=base['box'];mat=base['mat']
R=random.Random(8509)
def rm(o):b.data.objects.remove(o,do_unlink=True)
def node(nt,kind,x,y):
    n=nt.nodes.new('ShaderNode'+kind);n.location=x,y;return n
def image(asset,isdata=False):
    path=work/asset
    if not path.exists():
        suffix=('HDRIs/hdr/4k/' if asset.endswith('.hdr') else 'Textures/jpg/1k/'+('wood_table_001/' if asset.startswith('wood') else 'fabric_pattern_07/'))
        subprocess.run(['curl','-fLsS','--retry','2','https://dl.polyhaven.org/file/ph-assets/'+suffix+asset,'-o',str(path)],check=True)
    im=b.data.images.load(str(path),check_existing=True)
    if isdata:im.colorspace_settings.name='Non-Color'
    im.pack();return im

# Lower the saturation of the set to let the colour of the incident light read.
palette={'Limewash':'DFDBCF','Milk':'F6F6EF','Buttermilk':'E1D8C6','Paprika':'A06042','Boucle':'B99E7F',
         'Eucalyptus':'728272','Oatmeal':'D9CDBA','Border':'8F8270','Apricot':'D9D1BF','Cinnamon':'CBAD86',
         'Hill0':'C9AF94','Hill1':'B39B84','Hill2':'8C887A','Hill3':'646F65','Hill4':'3D4D4B','Ochre':'BD875A'}
woodmaps=[image('wood_table_001_'+key+'_1k.jpg',key!='diff') for key in ('diff','nor_gl','rough')]
woven=image('fabric_pattern_07_nor_gl_1k.jpg',True)
for m in list(b.data.materials):
    if not m.node_tree or not m.name.startswith('M_'):continue
    nt=m.node_tree;link=nt.links.new
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    key=m.name[2:];pat=m.get('pat')
    color=C(palette[key]) if key in palette else tuple(m.diffuse_color)
    m.diffuse_color=color
    mix=next((n for n in nt.nodes if n.type=='MIX_RGB'),None)
    if mix:mix.inputs[1].default_value=color
    else:bs.inputs['Base Color'].default_value=color
    if key in ['LitSilk','RicePaper','WarmLED']:bs.inputs['Emission Strength'].default_value={'LitSilk':.62,'RicePaper':.46,'WarmLED':.7}[key]
    if pat=='wood':
        uv=node(nt,'TexCoord',-1460,190);mapping=node(nt,'Mapping',-1230,190)
        mapping.inputs['Rotation'].default_value[2]=pi*.5
        mapping.inputs['Scale'].default_value=(.56,.89,1)
        link(uv.outputs['UV'],mapping.inputs['Vector'])
        for k,im in enumerate(woodmaps):
            tex=node(nt,'TexImage',-965,550-k*410);tex.image=im;link(mapping.outputs[0],tex.inputs[0])
            if k==0:
                # Retain the variation between oak and walnut finishes.
                if not web:
                    lift=node(nt,'Gamma',-640,570);lift.inputs[1].default_value=.43
                    link(tex.outputs[0],lift.inputs[0]);link(lift.outputs[0],mix.inputs[2])
                    mix.inputs[0].default_value=.63
                    mix.inputs[1].default_value=tuple(min(1,x*1.22) for x in color[:3])+(1,)
                else:
                    mix.inputs[0].default_value=1
            if k==1:
                norm=node(nt,'NormalMap',-325,-250)
                norm.inputs['Strength'].default_value=.48
                link(tex.outputs[0],norm.inputs['Color']);link(norm.outputs[0],bs.inputs['Normal'])
            if k==2:
                link(tex.outputs[0],bs.inputs['Roughness'])
    if pat=='linen':
        tex=node(nt,'TexImage',-960,-535);tex.image=woven
        norm=node(nt,'NormalMap',-589,-528);norm.inputs['Strength'].default_value=.48 if key in ('Paprika','Boucle') else .25
        link(tex.outputs[0],norm.inputs['Color'])
        bump=next((n for n in nt.nodes if n.type=='BUMP'),None)
        if bump:
            bump.inputs['Distance'].default_value=.00125
            link(norm.outputs[0],bump.inputs['Normal'])
        else:link(norm.outputs[0],bs.inputs['Normal'])
        bs.inputs['Sheen Weight'].default_value=.19
    if pat=='plaster':
        for n in nt.nodes:
            if n.type=='BUMP':n.inputs['Distance'].default_value=.00065
for ob in list(s.objects):
    if ob.name.startswith(('SM_Sky','SM_Ridge','SM_Tassel','SM_Stripe')):rm(ob);continue
    if ob.name.startswith('SM_Throw'):
        rm(ob);continue
    if ob.type=='LIGHT':
        ob.data.energy*=dict(LGT_BlueHour=.56,LGT_Bounce=.32,LGT_WindowBounce=.117,LGT_WallWash=.035,LGT_TableLamp=.19,LGT_Pendant=.12).get(ob.name,.14)
    if ob.type!='MESH':continue
    if ob.data.materials[0].get('pat')=='wood':
        delta=(R.random(),R.random())
        for p in ob.data.uv_layers.active.data:p.uv+=V(delta)
    if ob.name.startswith(('SM_Euro','SM_Sage','SM_Lumbar','SM_Cushion')):
        side=-1 if ob.location.x<.16 else 1
        ob.rotation_euler[1]=R.uniform(-.115,.12)
        ob.rotation_euler[0]+=R.uniform(-.088,.087)
        ob.location.z-=.015
        if ob.name.startswith('SM_Lumbar'):ob.location.x-=.115
        for pt in ob.data.vertices:
            x,y,z=pt.co
            pt.co.y+=.006*noise.noise(V((x*24,y*9,z*6)))+.004*sin(76*x+3*sin(z*9))*cos(z*17)
    if ob.name.startswith(('SM_Curtain','SM_Tab')) and (ob.location.y<-.8 or ob.name.startswith('SM_Curtain') and ob.data.vertices[0].co.y<-.8):
        ob.location.y-=.388
    if ob.name.startswith(('SM_Down','SM_Throw','SM_Fold','SM_Curtain')):
        # Add localized bias wrinkles instead of uniformly rippling every surface.
        ob.data.update()
        for pt in ob.data.vertices:
            p=pt.co.copy()
            x,y,z=p
            a=noise.noise(V((x*4.1,y*5,z*7)))
            q=noise.noise(V((x*14+2*a,y*7,z*5)))
            detail=.008*a+.007*q+.0027*noise.noise(p*38)
            if not ob.name.startswith('SM_Curtain'):
                f=abs(sin((x-.45*y)*21+1.7*a+.6*q))
                detail-=.009*exp(-19*f*f)
                if ob.name.startswith('SM_Down'):
                    # Irregular gathered folds with varied falloff at the hanging hem.
                    detail+=.014*noise.noise(V((x*11+z*2,y*9,z*3.5)))
                    detail+=.006*noise.noise(V((x*43+z*3,y*12,z*6)))
            pt.co+=pt.normal*detail
        if not web:
            mod=ob.modifiers.new('Smoothed linen','SUBSURF');mod.levels=1;mod.render_levels=1
            ob.modifiers.move(len(ob.modifiers)-1,0)

# A loose, diagonally folded woven throw. Start on top of the duvet and
# follow the side with enough ease for the batting underneath.
base['group']('Daylight')
from mathutils.bvhtree import BVHTree
b.context.view_layer.update()
dg=b.context.evaluated_depsgraph_get()
under=BVHTree.FromObject(b.data.objects['SM_Down'],dg)
def draped_z(x,y):
    # The duvet is modeled in room coordinates with an identity transform.
    pt=under.ray_cast(V((.17+x,y,1.8)),V((0,0,-1)),2.0)[0]
    return pt.z if pt else .708
def blanket(u,v):
    t=-.958+2.411*u+.031*sin(8*v+1.3)
    y=-.095+.72*v+.096*t+.062*cos(4*t-.7)+.021*sin(12*t+v*3)
    x,drop=base['drape'](t,.838,.256)
    down=min(1,drop*4.12)
    a=noise.noise(V((t*3,y*5,2.1)))
    h=.026*sin(v*16+sin(6*t)+1.8*a)+.016*sin(v*31+2.3*a+t*3)+.006*sin(65*v+3*a)
    h+=.006*noise.noise(V((t*7,v*38,1.1)))
    edge=max(0,min(1,(x-.848)/.153))
    contact=draped_z(min(x,.972),y)+.012
    z=(1-edge)*contact+edge*(.817-drop)
    z+=(.006+.62*abs(h))*(1-down)
    z+=.018*exp(-((v-.96)*21)**2)
    return (.17+x+down*h,y,z)
base['patch']('WovenThrow',blanket,90 if web else 185,44 if web else 100,base['rust'],.021,(4,2),.006)
# Fine slub yarn edging at the two short ends.
if not web:
    for j in range(57):
        v=(j+.5)/57
        pt=V(blanket(1,v))
        base['rod']('Yarn',pt,pt+V((R.uniform(-.011,.011),R.uniform(-.008,.008),R.uniform(-.062,-.025))),.0018,base['rust'],8)
    R=random.Random(8509)
# Refined frame rebates cast a second, slightly narrower shadow at each jamb.
frame=mat('OakTrim','76543D',.42)
for y in (-1.47,-.47,.58,1.59):
    box('Jamb',(-2.594,y,1.70),(.045,.076,2.178),frame,.004)
for z in (.643,1.563,2.154,2.774):
    box('Crossbar',(-2.599,.055,z),(.067,3.138,.064 if z!=1.563 else .045),frame,.004)

if not web:
    # Photograph the room through a 36 mm lens. Keep the sensor vertical.
    cam.location=(1.77,-4.31,1.36)
    cam.rotation_euler=(V((-.052,.67,1.36))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=36;cam.data.shift_y=-.030;cam.data.dof.use_dof=True
    cam.data.dof.focus_distance=(V((.23,.475,.9))-cam.location).length
    cam.data.dof.aperture_fstop=2.8;cam.data.dof.aperture_blades=9
    cam.name='CAM_SideLight'
    world=b.data.worlds.new('Forest reflected light');s.world=world
    if not world.node_tree:world.use_nodes=True
    nt=world.node_tree;nt.nodes.clear();link=nt.links.new
    out=node(nt,'OutputWorld',560,100);bg=node(nt,'Background',315,100)
    env=node(nt,'TexEnvironment',-480,200);env.image=image('forest_slope_4k.hdr')
    uv=node(nt,'TexCoord',-1100,180);rotate=node(nt,'Mapping',-850,180)
    rotate.inputs['Rotation'].default_value=(.03,-.084,3.88)
    link(uv.outputs['Generated'],rotate.inputs[0]);link(rotate.outputs[0],env.inputs[0])
    path=node(nt,'LightPath',-415,-230);mix=node(nt,'MixRGB',0,160)
    mix.inputs[1].default_value=(.215,.285,.395,1)
    link(path.outputs['Is Camera Ray'],mix.inputs[0]);link(env.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=2.38
    link(bg.outputs[0],out.inputs[0])
    # Actual direct light enters only through the opening.
    sun=b.data.lights.new('Low afternoon sun','SUN');sun.energy=12.3
    sun.angle=radians(.64);sun.color=(1,.79,.56)
    lamp=base['create']('LGT_Afternoon',sun)
    ray=V((1,.375,-.307));lamp.rotation_euler=ray.to_track_quat('-Z','Y').to_euler()
    box('RearBounce',(0,-4.74,1.57),(5.5,.12,3.14),base['plaster'])
    # A sparse canopy just outside the window creates changing penumbra sizes.
    leaf=mat('Canopy','496037')
    branch=base['rod']
    verts=[];faces=[];uvs=[]
    def blade(center,direction,size):
        tangent=direction.normalized()*size
        cross=tangent.cross(V((1,0,0))).normalized()*size*R.uniform(.28,.48)
        up=tangent.cross(cross).normalized()*.0028
        i=len(verts)
        verts.extend([center+tangent,center+cross,center-tangent,center-cross,center+up,center-up])
        for k in range(4):
            faces.extend([(i+4,i+k,i+(k+1)%4),(i+5,i+(k+1)%4,i+k)])
            uvs.extend([(0,0),(1,0),(0,1)]*2)
    for n,(yy,zz,drift) in enumerate([(-1.21,2.33,.68),(-.96,1.03,.71),(.91,2.59,-.95),(.98,1.7,-.38)]):
        start=V((-3.93,yy-drift-.63,zz-.19))
        for k in range(6):
            end=start+V((R.uniform(-.14,.08),drift/4,R.uniform(.049,.19)))
            branch('Bough',start,end,.026-.003*k,frame,10)
            bough=end+V((R.uniform(-.23,.32),R.uniform(-.27,.33),R.uniform(.08,.43)))
            branch('Sprig',end,bough,.008,frame,8)
            for j in range(40):
                p=bough+V((R.gauss(0,.136),R.gauss(0,.154),R.gauss(0,.134)))
                blade(p,V((R.uniform(-.68,.68),R.uniform(-1,1),R.uniform(-1,1))),R.uniform(.041,.107))
            start=end
    base['add']('Foliage',verts,faces,leaf,uv=uvs)
    s.render.resolution_x=2400;s.render.resolution_y=1600
    s.view_settings.exposure=.105
    s.cycles.samples=320;s.cycles.adaptive_threshold=.011;s.cycles.diffuse_bounces=6
    s.render.filepath='//../sunroom.png'
    if task=='sun-test':
        s.render.resolution_percentage=40;s.cycles.samples=18;s.cycles.adaptive_threshold=.044
        s.render.filepath=str(work/'test.png')
    else:
        b.context.preferences.filepaths.save_version=0
        b.ops.wm.save_as_mainfile(filepath=str(root/'blender/sunroom.blend'),compress=True)
        s.render.filepath=str(root/'sunroom.png')
    b.ops.render.render(write_still=True)
else:
    base['export_room']('sunroom.glb')
