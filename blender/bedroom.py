"""Amber dusk. Run with Blender in background mode from this project."""
import bpy as b,bmesh,sys,random,numpy as np
from math import *
from mathutils import Vector as V, Matrix
from pathlib import Path
root=Path(__file__).resolve().parents[1]
tmp=root/'_qa'/'room'; tmp.mkdir(parents=True,exist_ok=True)
mode=sys.argv[-1]
web=mode in ('web','sun-web')
assert b.app.background
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC'
s.render.engine='CYCLES'
R=random.Random(1031);rand=R.uniform
def group(name):
    global cl
    cl=b.data.collections.new('COL_'+name);s.collection.children.link(cl)
def create(name,data):
    ob=b.data.objects.new(name,data);cl.objects.link(ob);return ob
def col(h):
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4])+(1.,)
def mat(name,hex,rough=.65,metal=0,emit=0,pattern=None):
    m=b.data.materials.new('M_'+name)
    if not m.node_tree:m.use_nodes=True
    nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=m.diffuse_color=col(hex)
    bs.inputs['Roughness'].default_value=m.roughness=rough
    bs.inputs['Metallic'].default_value=metal
    if emit:
        bs.inputs['Emission Color'].default_value=col(hex)
        bs.inputs['Emission Strength'].default_value=emit
    if pattern:
        m['pat']=pattern
        n=nt.nodes.new('ShaderNodeTexImage');n.location=(-730,270)
        n.image=tiles[pattern]
        if not web:
            bump=nt.nodes.new('ShaderNodeBump');bump.location=(-305,-110)
            bump.inputs['Strength'].default_value=.46
            bump.inputs['Distance'].default_value=.003 if pattern!='wood' else .001
            height=nt.nodes.new('ShaderNodeTexImage');height.location=(-730,-100)
            height.image=heights[pattern]
            nt.links.new(height.outputs[0],bump.inputs['Height'])
            nt.links.new(bump.outputs[0],bs.inputs['Normal'])
            if pattern=='linen':bs.inputs['Sheen Weight'].default_value=.23
        mix=nt.nodes.new('ShaderNodeMixRGB');mix.location=(-350,250);mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1
        mix.inputs[1].default_value=col(hex)
        nt.links.new(n.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        if web:
            # glTF reads image and baseColorFactor via the multiply node.
            mix.inputs[2].default_value=col(hex)
    return m
def tile(kind,height=False):
    n=512
    u,v=np.meshgrid(np.arange(n)/n,np.arange(n)/n)
    gen=np.random.default_rng(53)
    def soft(ax,ay):
        x=np.fft.fftfreq(n)*n; y=x[:,None]
        a=np.fft.ifft2(np.fft.fft2(gen.standard_normal((n,n)))*np.exp(-((x/ax)**2+(y/ay)**2))).real
        return a/(a.std()+1e-8)
    if kind=='wood':
        w=v+.009*soft(2,4)+.002*soft(4,12)
        f=.68+.082*soft(3,27)+.063*soft(5,127)+.054*np.sin(2*pi*(29*w+soft(1,5)))+.022*soft(25,192)
        f-=.14*np.maximum(0,np.sin(2*pi*(46*w+.28*soft(3,11))))**10
    elif kind=='linen':
        f=.79+.04*soft(7,9)+.061*soft(190,180)+.075*np.sin(u*tau*126)*np.sin(v*tau*126)+.05*np.cos(v*tau*157)
    else:f=.87+.033*soft(3,4)+.02*soft(19,19)+.032*soft(200,200)
    im=b.data.images.new('T_'+kind+('_height' if height else ''),n,n,alpha=False,is_data=height)
    im.colorspace_settings.name='Non-Color' if height else 'sRGB'
    px=np.ones((n,n,4),np.float32);px[:,:,:3]=np.clip(f[...,None],.14,1)**(1 if height else 1/2.2)
    im.pixels.foreach_set(px.ravel());im.update()
    im.filepath_raw=str(tmp/(im.name+'.png'));im.file_format='PNG';im.save();im.pack()
    return im
tiles={k:tile(k) for k in ['wood','linen','plaster']}
heights={} if web else {k:tile(k,True) for k in tiles}
def fabric(n,c):return mat(n,c,.83,pattern='linen')
def wood(n,c):return mat(n,c,.41,pattern='wood')
oak=wood('HoneyOak','C99160'); walnut=wood('Chestnut','854829');dark=wood('SmokedOak','583624')
brass=mat('BrushedBrass','DAA762',.31,.82);iron=mat('Bronze','433125',.34,.68)
cream=fabric('Buttermilk','FFF1D7'); ivory=fabric('Milk','FFF9E9')
sage=fabric('Eucalyptus','84937A');rust=fabric('Paprika','BC6039'); gold=fabric('Cinnamon','E39D52')
plaster=mat('Limewash','EBCFB5',pattern='plaster')
celadon=mat('Celadon','87AAA0',.21);bisque=mat('Ceramic','FBE6CD',.24)
amber=mat('LitSilk','FFCF8F',.65,0,2.16)
led=mat('WarmLED','FFB05E',.6,0,5)
def add(name,vs,fs,m,bevel=0,smooth=False,uv=None):
    data=b.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    o=create('SM_'+name,data);data.materials.append(m)
    if smooth or bevel>.04:data.shade_smooth()
    if bevel:
        mod=o.modifiers.new('Roundover','BEVEL');mod.width=bevel;mod.segments=2 if web else (10 if bevel>.04 else 5)
        mod.harden_normals=True
        norm=o.modifiers.new('Face normals','WEIGHTED_NORMAL');norm.keep_sharp=True
    layer=data.uv_layers.new()
    if uv is None:
        a=np.array(vs)
        sz=np.ptp(a,axis=0)
        uv=[]
        for p in data.polygons:
            xy=[i for i in range(3) if i!=np.argmax(np.abs(p.normal))]
            xy.sort(key=lambda k: -sz[k])
            for i in p.vertices:uv.append((a[i,xy[0]]/.95,a[i,xy[1]]/.56))
    layer.data.foreach_set('uv',np.asarray(uv,dtype=np.float32).ravel())
    return o
def box(name,c,d,m,r=.003,turn=0):
    vs=[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for z in (-1,1) for y in (-1,1) for x in (-1,1)]
    o=add(name,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],m,r)
    o.location=c;o.rotation_euler[2]=turn;return o
def lathe(name,c,prof,m,n=48,flute=0):
    if web and n>32 and not flute:n//=2
    vs=[(0,0,prof[0][1])];fs=[];uv=[]
    for rad,z in prof:
        for i in range(n):
            a=i*tau/n;r=rad*(1+flute*cos(a*n/2))
            vs.append((r*cos(a),r*sin(a),z))
    vs.append((0,0,prof[-1][1]))
    for j in range(len(prof)+1):
        for i in range(n):
            a=1+(j-1)*n+i;k=1+(j-1)*n+(i+1)%n
            q=[(a,i,j),(k,i+1,j),(k+n,i+1,j+1),(a+n,i,j+1)]
            if not j:q=[(0,i+.5,0)]+q[2:]
            if j==len(prof):q=q[:2]+[(len(vs)-1,i+.5,j+1)]
            fs.append(tuple(x[0] for x in q))
            uv.extend((u/n,v/(len(prof)+1)) for _,u,v in q)
    ob=add(name,vs,fs,m,smooth=not flute,uv=uv);ob.location=c;return ob
def cyl(n,c,r,h,m,sides=36):
    v=min(.0025,h*.19,r*.16)
    return lathe(n,c,[(r-v,-h/2),(r,-h/2+v),(r,h/2-v),(r-v,h/2)],m,sides)
def rod(n,a,d,r,m,k=12):
    a=V(a);d=V(d);o=cyl(n,(a+d)*.5,r,(d-a).length,m,k)
    o.rotation_euler=(d-a).to_track_quat('Z','Y').to_euler()
    return o
def orb(n,c,d,m,seg=28):
    ob=lathe(n,c,[(d[0]*cos(t*pi/18),d[2]*sin(t*pi/18)) for t in range(-8,9)],m,seg)
    for v in ob.data.vertices:v.co.y*=d[1]/d[0]
    return ob
def light(name,c,target,power,color,size,sy=0,point=False):
    l=b.data.lights.new(name,'POINT' if point else 'AREA');l.energy=power;l.color=color
    if point:l.shadow_soft_size=size
    else:l.shape='RECTANGLE';l.size=size;l.size_y=sy or size
    o=create('LGT_'+name,l);o.location=c
    if not point:o.rotation_euler=(V(target)-V(c)).to_track_quat('-Z','Y').to_euler()
    return o
def patch(name,fn,n,k,m,th,repeat=(1,1),bevel=0):
    vs=[fn(i/n,j/k) for j in range(k+1) for i in range(n+1)]
    fs=[];uv=[]
    for j in range(k):
        for i in range(n):
            corners=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            fs.append(tuple(y*(n+1)+x for x,y in corners))
            uv.extend((x/n*repeat[0],y/k*repeat[1]) for x,y in corners)
    o=add(name,vs,fs,m,smooth=True,uv=uv)
    mod=o.modifiers.new('Fabric thickness','SOLIDIFY');mod.thickness=th;mod.offset=0
    if bevel:
        md=o.modifiers.new('Piping','BEVEL');md.width=bevel;md.segments=3;md.limit_method='ANGLE';md.angle_limit=1.05
    return o
group('Architecture')
X=.17
box('Plaster',(0,2.11,1.56),(5.4,.12,3.12),plaster)
box('Right',(2.76,-1.25,1.56),(.12,6.8,3.12),plaster)
box('Ceiling',(0,-1.25,3.18),(5.4,6.8,.12),plaster)
floor=[wood('OakFloor'+str(i),h) for i,h in enumerate(['BC8458','D19B6C','BA8056','C99061'])]
for j in range(32):
    seam=-1.91+((j*7)%11)/11*1.35
    cuts=[-2.7,seam,seam+2.16,2.7]
    for a0,a1 in zip(cuts,cuts[1:]):
        box('Floor',((a0+a1)/2,1.945-.21*j,-.021),(a1-a0-.001,.209,.042),R.choice(floor),.001)
for name,y,z,w,h in [('Sill',-1.26,.30,6.62,.6),('Lintel',-1.26,2.956,6.62,.328),('Pier',1.825,1.696,.45,2.192),('Wall',-3.02,1.696,3.1,2.192)]:
    box(name,(-2.66,y,z),(.12,w,h),plaster)
for y in (-1.47,-.47,.58,1.59):box('Mullion',(-2.65,y,1.7),(.105,.055,2.21),oak,.007)
for z in (.60,2.15,2.79):box('Rail',(-2.65,.055,z),(.12,3.13,.056),oak,.006)
box('SillCap',(-2.588,.055,.606),(.30,3.18,.051),oak,.009)
box('Skirting',(2.678,-1.24,.07),(.044,6.52,.14),oak)
box('Skirting',(-2.58,-1.24,.07),(.044,6.52,.14),oak)
box('Wainscot',(0,2,.558),(5.39,.097,1.116),dark,.005)
for i in range(92):
    box('FlutedOak',(-2.667+i*.0586,1.942,.557),(.051,.036,1.114),oak if i%6 else floor[0],.008)
box('Ledge',(0,1.933,1.136),(5.4,.135,.04),walnut,.008)
box('Strip',(0,1.964,1.158),(5.3,.018,.006),led,.001)
box('Cove',(0,1.918,1.176),(5.4,.022,.064),oak,.006)
box('Cornice',(0,2.006,3.038),(5.42,.1,.155),oak,.009)
box('CorniceTrim',(0,1.954,2.971),(5.42,.03,.031),walnut,.005)
# Exposure and level camera. The wall opposite the headboard is open to the lens.
group('Studio')
cam=create('CAM_Amber',b.data.cameras.new('Interior'));s.camera=cam
cam.location=(1.91,-4.27,1.47)
cam.rotation_euler=(V((-.025,.69,1.47))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=35;cam.data.shift_y=-.055;cam.data.clip_start=.02
s.world=b.data.worlds.new('Twilight');s.world.color=(.28,.34,.53)
light('BlueHour',(-2.88,-.21,1.68),(.64,.95,.57),195,(.62,.79,1),2.72,1.87)
light('WindowBounce',(-1.6,-2.55,2.68),(0,.8,.52),76,(1,.78,.56),2.8,2.3)
light('Bounce',(2.1,-2.15,2.2),(0,1,.8),26,(1,.69,.51),2.2)
light('WallWash',(0,1.964,1.18),(0,2.055,1.48),24,(1,.39,.11),5.18,.027)
s.render.resolution_x=1920;s.render.resolution_y=1440;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.exposure=-.29
s.cycles.samples=192;s.cycles.use_denoising=True;s.cycles.adaptive_threshold=.017
s.cycles.max_bounces=8;s.cycles.diffuse_bounces=5;s.cycles.sample_clamp_indirect=6
try:
    gpu=b.context.preferences.addons['cycles'].preferences
    gpu.compute_device_type='METAL';gpu.refresh_devices()
    for dev in gpu.devices:dev.use=dev.type=='METAL'
    if any(d.use for d in gpu.devices):s.cycles.device='GPU'
except (RuntimeError,TypeError):pass
group('Bed')
box('Plinth',(X,.69,.168),(1.87,2.22,.28),dark,.053)
box('Frame',(X,.69,.31),(2.02,2.27,.205),oak,.06)
box('Mattress',(X,.71,.497),(1.87,2.15,.305),ivory,.122)
box('Upholstery',(X,1.788,.825),(2.15,.207,1.30),cream,.103)
for i in range(9):
    box('Channel',(X+.231*(i-4),1.731,.885),(.23,.197,1.156),cream,.095)
for side in [-1,1]:
    x=X+side*1.443
    for i in [-1,1]:
        for j in [-1,1]:cyl('Foot',(x+.188*i,1.529+.139*j,.095),.027,.19,walnut)
    box('Bedside',(x,1.529,.353),(.567,.477,.404),oak,.035)
    box('Top',(x,1.529,.557),(.591,.506,.044),oak,.016)
    for j in [0,1]:
        z=.268+.172*j
        box('Drawer',(x,1.279,z),(.518,.032,.161),walnut,.011)
        rod('Pull',(x,1.256,z),(x,1.219,z),.014,brass)
        orb('Knob',(x,1.213,z),(.024,.017,.024),brass)
group('Rugs')
box('Wool',(X,.016,.014),(3.35,3.02,.028),cream,.013)
if mode=='layout':
    box('Cover',(X,.458,.668),(2.09,1.89,.172),cream,.083)
    box('Art',(X,2.003,2.153),(1.71,.05,.918),walnut)
    s.render.resolution_percentage=32;s.cycles.samples=5;s.render.filepath=str(tmp/'layout.png')
    b.ops.render.render(write_still=True)
    sys.exit(0)
# Hand-tufted border and tassels
edge=fabric('Border','956444')
for j in (0,.039,.107):
    for d in (-1,1):
        box('WovenLine',(X+d*(1.62-j),.016,.0284),(.009,2.91-j*2,.0015),edge,.0005)
        box('WovenLine',(X,.016+d*(1.455-j),.0284),(3.24-j*2,.009,.0015),edge,.0005)
for i in range(87):
    x=X-1.638+i*.038
    rod('Fringe',(x,-1.482,.017),(x+rand(-.018,.018),-1.57+rand(-.014,.014),.008),.007,cream,8)
# soft, folded duvet and runner with radiused transitions from horizontal to vertical
group('Bedding')
def drape(t,start,r):
    a=max(0,t-start);w=min(pi/2,a/r)
    return min(t,start)+r*sin(w), r*(1-cos(w))+max(0,a-pi*r/2)
def sheet(u,v,layer=0):
    t=(2*u-1)*[1.35,1.515,1.27][layer]
    y0=[-.881,-.335,.786][layer]+v*[2.23,.664,.47][layer]
    if layer==1:y0+=.075*sin(t*2.1+2)+.044*t
    if layer==2:y0+=.028*sin(5*t)+.042*t
    x,dx=drape(abs(t),.829,.194+.047*layer)
    y,dy=drape(-y0,.226,.23)
    y=-y
    a=sin(13*y0+2*t)+.43*sin(29*y0+4*t)+.13*sin(44*y0-t)
    q=sin(9*t+1.7*sin(4*y0))+.48*sin(22*t+4*y0)+.18*cos(47*t+6*y0)
    z=.744+[0,.067,.063][layer]-sqrt(dx**2+dy**2)
    z+=.011*q+.009*a+.01*cos(5*t+9*y0)+.005*sin(37*t-8*y0)
    if layer==1:z+=.012*cos(v*22+sin(t*7))+.006*cos(v*55+t*9)
    z+=.017*sin(12*t+y0)*exp(-((y0-.875)/.29)**2)
    if layer==0:z-=.055*exp(-((y0-1.33)/.15)**2)
    x+=min(1,dx*4)*(.031*a+.012*sin(30*y0+6*t))
    y+=min(1,dy*4)*(.021*q+.009*sin(42*t+3*y0))
    if layer==0:
        # Sweep the extra fabric around each corner, keeping the two hems apart.
        overlap=min(dx,dy)
        if overlap>0:
            x+=.31*overlap
            y-=.35*overlap
            z+=.23*overlap
        z=max(.094,z)
    if layer==1:y+=.009*q
    return (X+copysign(x,t),y,z)
for j,m in enumerate([ivory,rust,cream]):
    patch(['Down','Throw','Fold'][j],lambda u,v:sheet(u,v,j),72 if web else 156,40 if web else 94,m,[.081,.034,.052][j],(5,3),.012)
def border(u,v,offset,width):
    x,y,z=sheet(u,v*width+offset,1)
    return (x+copysign(.0185*min(1,max(0,(abs(u-.5)-.275)*15)),u-.5),y,z+.0185*max(0,min(1,(.382-abs(u-.5))*12)))
for off,w in [(.052,.018),(.098,.009),(.736,.009),(.773,.041),(.85,.011),(.885,.011)]:
    patch('Stripe',lambda u,v:border(u,v,off,w),72 if web else 156,2,gold,.002,(5,.1))
for i in range(63):
    a=V(sheet((i+.5)/63,0,1))
    rod('Tassel',a,a+V((rand(-.012,.012),-.045,-rand(.069,.116))),.0058,rust,8)
def pillow(name,x,y,z,w,h,d,m,lean,angle):
    # Closed, inflated fabric envelope with a seam and shallow gathering.
    n=20 if web else 36
    vs=[];fs=[];uv=[]
    for side in [-1,1]:
        for j in range(n+1):
            for i in range(n+1):
                u=i*2/n-1;v=j*2/n-1
                g=max(.0,(1-u*u)*(1-v*v))
                xx=w*.5*u*(1-.079*v**6+.025*sin(4*v+angle))
                zz=h*.5*v*(1-.053*u**6+.022*sin(6*u+3*x))
                folds=(.016*sin(21*u+3*v+7*x)+.008*cos(36*u+6*v))*abs(v)**4+.013*sin(18*v+u)*abs(u)**5
                yy=side*(.005+d*.5*g**.43+folds*g**.24)
                vs.append((xx,yy,zz))
    k=(n+1)**2
    def f(q):
        fs.append(q)
        uv.extend(((i%k%(n+1))/n,(i%k//(n+1))/n) for i in q)
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i
            q=(a,a+1,a+n+2,a+n+1);f(q);f(tuple(i+k for i in reversed(q)))
    for i in range(n):
        for a,l in [(i,1),(n+i*(n+1),n+1),(k-i-1,-1),((n-i)*(n+1),-n-1)]:
            fs.append((a,a+k,a+k+l,a+l));uv.extend([(i/n,0),(i/n,.02),((i+1)/n,.02),((i+1)/n,0)])
    p=add(name,vs,fs,m,smooth=True,uv=uv);p.location=(X+x,y,z);p.rotation_euler=(-lean,0,angle)
    if not web:p.modifiers.new('Soft seam','SUBSURF').render_levels=1
for side in [-1,1]:
    pillow('Euro',.454*side,1.422,1.042,.932,.684,.276,ivory,.26,.067*side)
    pillow('Sage',.423*side,1.166,.982,.815,.542,.259,sage,.32,-.08*side)
pillow('Lumbar',-.03,.907,.933,.765,.34,.194,rust,.24,-.061)
group('Art')
# framed, layered landscape in relief
sky=mat('Apricot','F0C99D',pattern='plaster')
box('PictureBack',(X,2.012,2.144),(1.758,.058,.959),walnut,.009)
box('Matboard',(X,1.977,2.144),(1.695,.016,.897),ivory)
box('Dusk',(X,1.962,2.144),(1.546,.012,.751),sky,.001)
for i in [-1,1]:
    box('Moulding',(X+i*.861,1.963,2.144),(.034,.063,.965),dark,.004)
    box('Moulding',(X,1.963,2.144+i*.465),(1.707,.063,.034),dark,.004)
sun=cyl('Sun',(X+.298,1.95,2.333),.121,.008,mat('Ochre','DC7339'),80)
sun.rotation_euler[0]=pi/2
for j,color in enumerate(['DFA276','BD7660','916457','576958','304E48']):
    m=mat('Hill'+str(j),color,pattern='plaster')
    def hill(u,v):
        t=u*1.54
        top=2.214-j*.075+.071*sin(t*5.35+j*1.76)+.031*cos(t*11+j*2.41)+.009*sin(t*27+j*.23)
        return (X+t-.77,1.942-j*.008,1.77+v*(top-1.77))
    patch('Landscape',hill,96,1,m,.005,(2,1))
group('Window')
linen=fabric('Oatmeal','E8CDA9')
rod('Rod',(-2.386,-1.81,2.925),(-2.386,1.917,2.925),.018,brass,24)
for j,sign in enumerate([-1,1]):
    def curtain(u,v):
        y=(-1.862 if sign<0 else 1.89)-sign*(.863-.133*v)*u
        a=tau*(u*7+.05*sin(u*12+v*4))
        return (-2.376+(.054+.028*(1-v))*sin(a)+.01*cos(2*a),y,.025+v*2.86+.012*cos(a)*(1-v))
    patch('Curtain',curtain,98,30,linen,.009,(3,7))
    for i in range(14):
        x,y,z=curtain((i+.5)/14,1)
        rod('Tab',(x,y,z-.015),(-2.386,y,2.932),.011,linen)
# blue distant sky and hillside silhouettes seen through the glazing
if not web:
    backdrop=mat('Afterglow','8CB4DA',.8,0,.88)
    o=box('Sky',(-6,2,2),(.05,20,10),backdrop,0);o.visible_shadow=False
    for j,color in enumerate(['7A91AE','475C77']):
        m=mat('FarRidge'+str(j),color,.9,0,.42)
        def ridge(u,v):return (-5+j*.48,u*16-4,-1+v*(2.62-.4*j+.2*sin(32*u+j*4)+.09*cos(86*u)+.026*sin(376*u)))
        patch('Ridge',ridge,380,1,m,.02).visible_shadow=False
group('Lighting')
# ribbed paper lantern beside the bed
lx=X+1.45
cyl('Canopy',(lx,1.52,3.095),.089,.05,brass)
cyl('Flex',(lx,1.52,2.504),.006,1.147,iron)
cyl('Finial',(lx,1.52,1.94),.046,.102,brass)
prof=[(.252*sqrt(1-(i/24)**2)*(1+.017*cos(i*pi)),i*.0115) for i in range(-23,24)]
o=lathe('Akari',(lx,1.52,1.662),prof,amber,64);o.visible_shadow=False
cyl('Cap',(lx,1.52,1.389),.071,.012,brass)
light('Pendant',(lx,1.52,1.662),None,29,(1,.51,.223),.138,point=True)
lx=X-1.46
lathe('GlazedLamp',(lx,1.52,.58),[(.081,0),(.09,.006),(.097,.034),(.108,.096),(.107,.141),(.09,.183),(.046,.207),(.04,.24)],celadon)
cyl('Stem',(lx,1.52,.877),.021,.153,brass)
o=lathe('PleatedShade',(lx,1.52,.867),[(.212,0),(.211,.007),(.128,.254),(.124,.257)],amber,128,.043);o.visible_shadow=False
for r,z in [(.211,.866),(.125,1.126)]:cyl('Binding',(lx,1.52,z),r,.006,brass,64)
light('TableLamp',(lx,1.52,.946),None,19,(1,.49,.16),.103,point=True)
# Ivory ribs and metal edge finish on the pendant
rib=mat('RicePaper','EDAF68',.67,0,1.27)
for i in range(-20,21,2):
    rad=.252*sqrt(1-(i/24)**2)*1.018
    cyl('LanternRib',(X+1.45,1.52,1.662+.0115*i),rad,.0024,rib,56)
group('Reading')
velvet=fabric('Boucle','D29953')
cx,cy=-1.874,.038
a=.68
def seat(u,v,z):return (cx+u*cos(a)-v*sin(a),cy+u*sin(a)+v*cos(a),z)
for i in [-1,1]:
    for j in [-1,1]:
        rod('SplayedLeg',seat(.32*i,.303*j,.003),seat(.273*i,.23*j,.372),.029,walnut,20)
    rod('Stanchion',seat(.335*i,-.243,.335),seat(.35*i,-.239,.618),.024,walnut,20)
    rod('Arm',seat(.35*i,-.316,.609),seat(.35*i,.28,.644),.034,walnut,24)
    rod('ChairBack',seat(.29*i,.255,.29),seat(.29*i,.425,.936),.028,walnut,24)
box('ChairBase',seat(0,0,.336),(.743,.692,.087),walnut,.042,a)
box('Seat',seat(0,-.019,.442),(.67,.635,.174),velvet,.083,a)
o=box('Back',seat(0,.263,.748),(.728,.189,.628),velvet,.092,a)
o.rotation_euler[0]=-.225
p=seat(.04,.086,.683)
pillow('Cushion',p[0]-X,p[1],p[2],.473,.406,.165,cream,.29,a-.06)
# Side table with books and a cup
tx,ty=-1.28,-.625
cyl('Foot',(tx,ty,.053),.167,.051,dark)
cyl('Pedestal',(tx,ty,.286),.036,.428,walnut)
cyl('Tray',(tx,ty,.499),.267,.042,walnut,64)
cyl('Inlay',(tx,ty,.52),.235,.006,oak,64)
paper=mat('Paper','F6DEAD')
def book(x,y,z,w,l,h,m,a):
    for i in [0,h-.005]:box('Cover',(x,y,z+i+.0025),(w,l,.005),m,.002,a)
    box('Pages',(x,y,z+h/2),(w-.006,l-.008,h-.01),paper,.003,a)
    box('Spine',(x+sin(a)*(l/2-.004),y-cos(a)*(l/2-.004),z+h/2),(w,.009,h),m,.003,a)
    for i in [-1,1]:box('Gilt',(x+i*w*.347*cos(a)+sin(a)*l*.504,y+i*w*.347*sin(a)-cos(a)*l*.504,z+h/2),(.005,.003,h*.89),brass,.0008,a)
book(tx-.038,ty+.05,.523,.237,.151,.038,sage,-.274)
book(tx-.046,ty+.038,.561,.205,.136,.031,rust,-.141)
def cup(x,y,z):
    cyl('Saucer',(x,y,z+.006),.079,.012,bisque)
    lathe('Cup',(x,y,z+.012),[(.031,0),(.041,.012),(.046,.072),(.043,.075),(.04,.071),(.038,.057)],bisque)
    cyl('Tea',(x,y,z+.07),.039,.004,walnut)
    pts=[(x+.041+.031*cos(t*pi/12),y,z+.052+.026*sin(t*pi/12)) for t in range(-6,7)]
    for p,q in zip(pts,pts[1:]):rod('Handle',p,q,.005,bisque,8)
cup(tx+.065,ty-.131,.523)
group('Botanicals')
leaves=[mat('Leaves'+str(i),c,.47) for i,c in enumerate(['546437','779354','3B5637','354C37','91A457'])]
def plant(x,y,z,scale,count,container):
    def p(u,v,w):return V((x+scale*u,y+scale*v,z+scale*w))
    lathe('Terracotta',(x,y,z),[(r*scale,t*scale) for r,t in [(0.133,0),(.151,.025),(.176,.16),(.168,.209),(.095,.267),(.063,.284),(.066,.309),(.052,.31),(.05,.293)]],container)
    for i in range(count):
        angle=i*2.4
        h=rand(.79,1.27)
        radius=rand(.24,.49)
        base=p(.018*cos(angle),.027*sin(angle),.302)
        end=p(radius*cos(angle),radius*sin(angle),h)
        mid=base+(end-base)*.43+V((0,0,.081*scale))
        rod('Stem',base,mid,.007*scale,dark,8);rod('Twig',mid,end,.005*scale,dark,8)
        for j in range(6):
            q=(j+1)/6
            pt=mid.lerp(end,q*2-1) if q>.5 else base.lerp(mid,q*2)
            theta=angle+(-1)**j*rand(.43,1.35)
            tip=pt+V((cos(theta),sin(theta),rand(.07,.87)))*scale*rand(.157,.292)
            def leaf(u,v):
                t=2*v-1
                broad=(.014+.065*sin(pi*u)**.7)*scale
                return pt.lerp(tip,u)+V((-sin(theta)*t*broad,cos(theta)*t*broad,(.061*sin(pi*u)-.036*u*u)*scale-abs(t)*broad*.37))
            patch('Leaf',leaf,7,4,R.choice(leaves),.002*scale)
plant(-2.013,.947,0,1.29,10,walnut)
bx=X+1.446
book(bx-.103,1.464,.579,.254,.178,.042,cream,.14)
book(bx-.106,1.463,.621,.216,.157,.036,sage,-.074)
plant(bx+.123,1.593,.579,.427,5,bisque)
cyl('CandleBase',(bx+.123,1.366,.59),.058,.022,brass)
cyl('Candle',(bx+.123,1.366,.649),.046,.099,cream)
orb('Wick',(bx+.123,1.366,.717),(.007,.007,.02),led,14)
light('Flame',(bx+.123,1.366,.735),None,.4,(1,.34,.09),.025,point=True)
# A continuous warm pool of light down the wood.
for side in [-1,1]:
    light('Reading',(X+side*1.44,1.51,1.31 if side==1 else .835),(X+side*1.44,1.5,.48),5,(1,.56,.23),.31)
s.render.filepath='//../bedroom.png'
for screen in b.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA'
            sp.shading.color_type='MATERIAL';sp.overlay.show_overlays=False
if mode=='preview':
    s.cycles.samples=14;s.render.resolution_percentage=50
    s.render.filepath=str(tmp/'dusk.png')
    b.ops.render.render(write_still=True)
elif mode=='final':
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(root/'blender/bedroom.blend'),compress=True)
    s.render.filepath=str(root/'bedroom.png')
    b.ops.render.render(write_still=True)

def export_room(filename):
    # Apply modifiers on this independent lower-resolution build. Keep one mesh per finish.
    b.context.view_layer.update()
    dg=b.context.evaluated_depsgraph_get()
    batches={}
    for o in list(s.objects):
        if o.type!='MESH':continue
        src=o.evaluated_get(dg)
        me=b.data.meshes.new_from_object(src,depsgraph=dg)
        me.transform(o.matrix_world)
        m=me.materials[0]
        # Retain independent shells where cup parts and architectural panels touch.
        key=(m,o.name if m in (bisque,plaster) else '')
        batches.setdefault(key,[]).append(create('SM_'+m.name[2:],me))
    b.ops.object.select_all(action='DESELECT')
    done=[]
    for (m,part),obs in batches.items():
        for o in obs:o.select_set(True)
        b.context.view_layer.objects.active=obs[0]
        if len(obs)>1:b.ops.object.join()
        new=b.context.view_layer.objects.active
        new.location.z=.042
        done.append(new)
        b.ops.object.select_all(action='DESELECT')
    for o in done:o.select_set(True)
    assert 'FINISHED' in b.ops.export_scene.gltf(filepath=str(root/'public/models'/filename),export_format='GLB',use_selection=True,export_animations=False,export_yup=True,export_cameras=False,export_lights=False)

if mode=='web':export_room('bedroom.glb')
