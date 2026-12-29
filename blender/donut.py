"""Run from the project root in a clean background Blender instance."""
import bpy as b, bmesh, sys, random, os
from mathutils import Vector as V, noise
from math import *
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'_qa'
QA.mkdir(exist_ok=True)
mode=sys.argv[-1]
web=mode=='web'
assert b.app.background
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
s.render.engine='CYCLES'
rng=random.Random(73)
def collection(name):
    cl=b.data.collections.new(name)
    s.collection.children.link(cl)
    return cl
food=collection('COL_Donut')
stage=collection('COL_Ceramics')
lights=collection('COL_Lights')
def obj(cl,name,data):
    o=b.data.objects.new(name,data)
    cl.objects.link(o)
    return o
def mesh(name,verts,faces,uv,cl=food):
    m=b.data.meshes.new(name)
    m.from_pydata([V(v)*.001 for v in verts],[],faces)
    m.update()
    m.shade_smooth()
    if uv:
        layer=m.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv',[k for point in uv for k in point])
    return obj(cl,'SM_'+name,m)
def grid(name,n,k,fn):
    verts=[fn(tau*i/n,j/k) for i in range(n) for j in range(k)]
    faces=[]; uv=[]
    for i in range(n):
        for j in range(k):
            corners=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            faces.append(tuple((x%n)*k+y%k for x,y in corners))
            uv.extend((.01+.98*x/n,.01+.98*y/k) for x,y in corners)
    return mesh(name,verts,faces,uv)
def N(p,f):
    return noise.noise(p*f,noise_basis='PERLIN_ORIGINAL')
def polar(a,r,z):
    return V((cos(a)*r,sin(a)*r,z))
def surface(a,t,h=0,rough=False):
    R=34+.52*sin(3*a+.5)+.4*cos(5*a)+.28*cos(2*a)
    r=21+.72*cos(4*a+.8)+.38*sin(7*a)+.24*cos(11*a+1)
    z=16.7+.55*cos(3*a+1)+.42*sin(6*a)+.15*sin(12*a)
    p=polar(a,R+r*cos(t),17+z*sin(t))
    h+=.64*N(p,.076)+.21*N(p,.18)
    if rough: h+=.20*N(p,.45)+.11*N(p,1.2)
    w=cos(t)
    x=R+(r+h)*w*(1+.08*sin(t)**2)-.36*w*exp(-((sin(t)-.01)/.12)**2)
    y=16.55+(z+h)*sin(t)*(1+.14*w*w)+.24*sin(5*a)
    return polar(a,x,max(0,y-.8))
drops=[]
for i in range(21):
    a=-pi/2+(i-.20)*tau/21+rng.uniform(-.055,.055)
    drops.append((a,rng.uniform(.045,.106),rng.uniform(.21,.9)))
drops[0]=(-1.67,.071,.99)
drops[2]=(-.96,.098,.71)
drops[-2]=(-2.25,.093,.62)
drops[1]=(-1.41,.055,.12)
drops[-1]=(-1.99,.112,.32)
drops[-3]=(-2.55,.047,.17)
drops[3]=(-.62,.053,.93)
drops[5]=(-.11,.145,.28)
inner=[(i*tau/10,.09+rng.random()*.10,rng.uniform(.22,.75)) for i in range(10)]
def runs(a,ds):
    return sum(h*exp(-.5*((((a-u+pi)%tau)-pi)/w)**2) for u,w,h in ds)
def limits(a):
    return (.50+.078*sin(6*a)+.068*sin(11*a+.9)+.037*cos(18*a)-runs(a,drops),
            pi-.46+.11*sin(7*a)+runs(a,inner))
def sugar(a,t):
    p=surface(a,t)
    return 1.52+.19*N(p,.14)+.22*sin(5*a+2*t)+.13*cos(9*a-3*t)+.11*N(p,.32)
def shell(a,v):
    lo,hi=limits(a)
    # Top skin, rolled lips and inset underside form a closed shell.
    c=round(v*steps); k=steps//2-5
    if c<=k: t=lo+(hi-lo)*c/k; f=1
    elif c<=k+5:
        u=pi*(c-k)/5
        t=hi+.055*sin(u); f=(1+cos(u))/2
    elif c<=2*k+5: t=hi-(hi-lo)*(c-k-5)/k; f=0
    else:
        u=pi*(c-2*k-5)/5
        t=lo-.055*sin(u); f=(1-cos(u))/2
    h=sugar(a,t)+.40*exp(-((t-lo)/.153)**2)+.25*exp(-((t-hi)/.16)**2)
    return surface(a,t,-.42+(h+.42)*f)
steps=42 if web else 90
body=grid('Brioche',128 if web else 448,64 if web else 180,lambda a,v:surface(a,tau*(v-.25),rough=True))
icing=grid('Glaze',224 if web else 448,steps,shell)
if not web:
    sub=icing.modifiers.new('Soft rolled lip','SUBSURF')
    sub.levels=sub.render_levels=1
def save(dest):
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
if mode=='shape':
    save(QA/'shape.blend')
    sys.exit(0)
def rgb(hexcode):
    return tuple(((int(hexcode[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def mat(name,tint,rough,coat=0,sss=0):
    m=b.data.materials.new('M_'+name)
    if not m.node_tree: m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=m.diffuse_color=rgb(tint)
    p.inputs['Roughness'].default_value=m.roughness=rough
    p.inputs['Coat Weight'].default_value=coat
    p.inputs['Coat Roughness'].default_value=.18
    p.inputs['Subsurface Weight'].default_value=sss
    p.inputs['Subsurface Scale'].default_value=.0013
    return m,p
def node(nt,ty,x,y,**props):
    n=nt.nodes.new('ShaderNode'+ty);n.location=x,y
    for k,v in props.items(): n.inputs[k].default_value=v
    return n
def link(nt,src,tgt):
    nt.links.new(src,tgt)
def ramp(nt,x,y,source,keys):
    r=node(nt,'ValToRGB',x,y)
    el=r.color_ramp.elements; el.remove(el[1])
    for i,(v,c) in enumerate(keys):
        e=el.new(v) if i else el[0];e.position=v
        e.color=rgb(c) if isinstance(c,str) else (c,c,c,1)
    link(nt,source,r.inputs[0])
    return r.outputs[0]
def texture(m,p,dough):
    nt=m.node_tree
    co=node(nt,'TexCoord',-1600,40)
    def tex(y,scale,detail):
        t=node(nt,'TexNoise',-1300,y,Scale=scale,Detail=detail,Roughness=.69)
        link(nt,co.outputs['Object'],t.inputs[0])
        return t.outputs[0]
    def calc(x,y,op,a,d):
        q=node(nt,'Math',x,y);q.operation=op
        for j,v in enumerate((a,d)):
            if isinstance(v,(float,int)): q.inputs[j].default_value=v
            else: link(nt,v,q.inputs[j])
        return q.outputs[0]
    broad=tex(620,159 if dough else 86,4)
    fine=tex(-120,1420 if dough else 790,3)
    if dough:
        sep=node(nt,'SeparateXYZ',-1320,960)
        link(nt,co.outputs['Generated'],sep.inputs[0])
        h=calc(-1060,870,'ADD',sep.outputs['Z'],calc(-1060,600,'MULTIPLY',broad,.21))
        waist=ramp(nt,-848,900,h,[(.41,0),(.524,.12),(.598,.91),(.647,.72),(.717,0)])
        val=calc(-568,621,'ADD',calc(-846,490,'MULTIPLY',broad,.74),calc(-563,921,'MULTIPLY',waist,.49))
        col=ramp(nt,-344,605,val,[(.08,'63200c'),(.255,'a84010'),(.405,'d8701c'),(.57,'ed9c43'),(.79,'ffce80'),(.95,'ffdfaa')])
        pore=node(nt,'TexVoronoi',-1280,-590,Scale=815)
        link(nt,co.outputs['Object'],pore.inputs['Vector'])
        pit=ramp(nt,-990,-512,pore.outputs['Distance'],[(.065,.05),(.235,.87),(.32,1)])
        height=calc(-681,-320,'MULTIPLY',fine,pit)
        mixed=node(nt,'MixRGB',-62,632);mixed.blend_type='MULTIPLY'
        mixed.inputs[0].default_value=.62
        link(nt,col,mixed.inputs[1]);link(nt,pit,mixed.inputs[2]);col=mixed.outputs[0]
    else:
        col=ramp(nt,-608,554,broad,[(.15,'d83767'),(.54,'f66591'),(.85,'fd92af')])
        height=calc(-600,-340,'ADD',broad,calc(-970,-190,'MULTIPLY',fine,.10))
    rough=ramp(nt,-573,165,fine,[(.25,.44 if dough else .19),(.73,.79 if dough else .35)])
    bump=node(nt,'Bump',-241,-183,Strength=.61 if dough else .23,Distance=.00049 if dough else .00018)
    link(nt,height,bump.inputs['Height'])
    link(nt,bump.outputs[0],p.inputs['Normal']);link(nt,col,p.inputs['Base Color']);link(nt,rough,p.inputs['Roughness'])
    p.location=(214,340);next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').location=(580,340)
for o,is_bread in ((body,True),(icing,False)):
    m,p=mat('FriedDough','df843d',.64,0,.065) if is_bread else mat('Strawberry','ed5985',.25,.29,.105)
    texture(m,p,is_bread)
    o.data.materials.append(m)

palette=['fff1cf','ffbd16','e61e46','12d5c4','793bd9','583023','48bceb']
candy,bs=mat('Confetti','fff0cb',.31,.13,.04)
nt=candy.node_tree
attr=node(nt,'VertexColor',-350,140);attr.layer_name='Color'
link(nt,attr.outputs[0],bs.inputs['Base Color'])
# Capsules follow tangent planes. Use a spatial clearance test before accepting each piece.
def candy_mesh(name,items,cl):
    vs=[]; fs=[]; colors=[]; uv=[]
    sides=7 if web else 12
    for index,(pos,axis,norm,L,r,tint) in enumerate(items):
        x=axis.normalized(); y=norm.cross(x).normalized(); z=x.cross(y)
        base=len(vs)
        ring_count=2 if web else 4
        arcs=[(-pi/2+pi/2*j/ring_count,-1) for j in range(1,ring_count+1)]
        arcs+=[(pi/2*j/ring_count,1) for j in range(0,ring_count)]
        vs.append(pos-x*(L+r))
        for theta,sign in arcs:
            for i in range(sides):
                a=tau*i/sides
                vs.append(pos+x*(L*sign+r*sin(theta))+(y*cos(a)+z*sin(a))*r*cos(theta))
        end=len(vs);vs.append(pos+x*(L+r))
        colors.extend([rgb(tint)]*(len(vs)-base))
        for i in range(sides):
            ni=(i+1)%sides
            for j in range(len(arcs)+1):
                a=base+1+(j-1)*sides
                q=[(a+i,i,j),(a+ni,i+1,j),(a+ni+sides,i+1,j+1),(a+i+sides,i,j+1)]
                if j==0:q=[(base,i+.5,0)]+q[2:]
                if j==len(arcs):q=q[:2]+[(end,i+.5,j+1)]
                fs.append(tuple(f[0] for f in q))
                uv.extend(((index%20+.03+.94*u/sides)/20,(index//20+.03+.94*v/(len(arcs)+1))/20) for _,u,v in q)
    o=mesh(name,vs,fs,uv,cl)
    a=o.data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
    a.data.foreach_set('color',[v for c in colors for v in c])
    o.data.materials.append(candy)
    return o
def cover(a,t):
    return surface(a,t,sugar(a,t))
def scatter(count,plate=False):
    items=[]; samples=[]
    for trial in range(count*60):
        if len(items)==count:break
        a=rng.random()*tau
        phi=rng.random()*tau
        if plate:
            pos=polar(a,rng.uniform(57.7,68.7),0);norm=V((0,0,1));x=V((1,0,0))
        else:
            lo,hi=limits(a)
            t=rng.uniform(max(lo+.23,.24),min(hi-.19,2.74))
            if rng.random()>(34+21*cos(t))/55: continue
            pos=cover(a,t)
            x=(cover(a+.001,t)-cover(a-.001,t)).normalized()
            norm=x.cross(cover(a,t+.001)-cover(a,t-.001)).normalized()
        axis=x*cos(phi)+norm.cross(x)*sin(phi)
        pearl=rng.random()<.26
        r=rng.uniform(.55,.89) if pearl else rng.uniform(.43,.62)
        L=.025 if pearl else rng.uniform(1.01,2.26)
        tint=rng.choice(palette[:3] if pearl else palette)
        center=pos+norm*r*(1 if plate else (.76 if web else .70))
        points=[center+axis*L*k/2 for k in range(-2,3)]
        if any((pt-sp).length<r+radius+.10 for sp,radius in samples for pt in points):continue
        samples.extend((pt,r) for pt in points)
        items.append((center,axis,norm,L,r,tint))
    print('Sweets',len(items))
    return items
toppings=candy_mesh('Sprinkles',scatter(255),food)
def metal():
    gpu=b.context.preferences.addons['cycles'].preferences
    try:
        gpu.compute_device_type='METAL';gpu.refresh_devices()
        for dev in gpu.devices:dev.use=(dev.type=='METAL')
        if any(d.use for d in gpu.devices):s.cycles.device='GPU'
    except (TypeError,RuntimeError): pass
metal()
if web:
    exec((ROOT/'blender'/'web.py').read_text())
    sys.exit(0)
candy_mesh('LooseSugar',scatter(18,True),stage)
def dish():
    profile=[(0,-3.3),(48,-3.3),(50,-4.4),(51,-4.8),(54,-4.8),(55,-4),(56,-3),(69,-2.8),
      (74,-2),(79,-.6),(86,2.5),(90,4.2),(91,5),(91,5.8),(90.7,6.3),(90,6.55),(89.3,6.45),
      (88.9,6.31),(88.5,6.12),(87.5,5.89),(87,5.66),(84,4.18),(77,1.21),(74,.38),(71,.05),(69,0),(60,0),(0,0)]
    sides=256; vs=[V((0,0,profile[0][1]))];fs=[];inds=[]
    for r,z in profile[1:-1]:
        vs.extend(polar(tau*i/sides,r,z) for i in range(sides))
    end=len(vs);vs.append(V((0,0,0)))
    for j in range(len(profile)-1):
        for i in range(sides):
            a=1+(j-1)*sides+i; k=1+(j-1)*sides+(i+1)%sides
            fs.append((0,k+sides,a+sides) if j==0 else ((a,k,end) if j==len(profile)-2 else (a,k,k+sides,a+sides)))
            inds.append(int(j in (15,16,19)))
    plate=mesh('Celadon',vs,fs,None,stage)
    plate.data.materials.append(mat('Seafoam','83c4c1',.31,.3)[0])
    g,p=mat('HoneyRim','d49953',.28);p.inputs['Metallic'].default_value=1
    plate.data.materials.append(g)
    plate.data.polygons.foreach_set('material_index',inds)
    plate.modifiers.new('Potters wheel','SUBSURF').render_levels=2
dish()
desk=mesh('PorcelainTable',[(-600,-600,-4.8),(600,-600,-4.8),(600,600,-4.8),(-600,600,-4.8)],[(0,1,2,3)],None,stage)
desk.data.materials.append(mat('Lagoon','457781',.67)[0])
s.world=b.data.worlds.new('Studio')
s.world.color=(.085,.10,.125)
def aim(o,loc,at=(0,0,.014)):
    o.location=loc
    o.rotation_euler=(V(at)-V(loc)).to_track_quat('-Z','Y').to_euler()
def light(name,loc,energy,w,h,color):
    l=b.data.lights.new(name,'AREA')
    l.energy=energy;l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=color
    aim(obj(lights,'LGT_'+name,l),loc)
light('Window',(-.165,-.085,.211),1.65,.134,.196,(1,.875,.755))
light('Bounce',(.164,-.153,.11),.30,.185,.165,(.82,.93,1))
light('Rim',(.027,.148,.145),.92,.152,.054,(1,.93,.84))
cam=obj(lights,'CAM_Hero',b.data.cameras.new('Macro 85'));s.camera=cam
c=cam.data;c.lens=85;c.clip_start=.001;c.clip_end=3
d=.351;el=radians(39)
aim(cam,(0,-d*cos(el),.015+d*sin(el)),(0,0,.015))
c.dof.use_dof=True;c.dof.focus_distance=d-.021;c.dof.aperture_fstop=24
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.62
s.cycles.samples=256;s.cycles.use_denoising=True;s.cycles.adaptive_threshold=.01
s.cycles.max_bounces=8;s.cycles.sample_clamp_indirect=6
s.render.resolution_x=1800;s.render.resolution_y=1500;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//../donut.png'
for screen in b.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.clip_start=.001;sp.region_3d.view_distance=.18
            sp.region_3d.view_perspective='CAMERA';sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'
if mode=='preview':
    save(QA/'test.blend')
    s.render.resolution_percentage=40;s.cycles.samples=12;s.cycles.adaptive_threshold=.07
    s.render.filepath=str(QA/'preview.png')
else:
    save(ROOT/'blender'/'donut.blend')
    s.render.filepath=str(ROOT/'donut.png')
b.ops.render.render(write_still=True)
