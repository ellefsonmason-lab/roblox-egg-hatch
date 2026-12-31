import bpy, math, random, sys, os
from mathutils import Vector  # Run: pip install bpy; RES=640 SAMPLES=40 python3 render.py egg pebble mossback emberling stormwing voidling
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out')
RES=int(os.environ.get('RES','512')); SAMPLES=int(os.environ.get('SAMPLES','64'))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=SAMPLES
    s.cycles.use_denoising=True
    s.render.resolution_x=s.render.resolution_y=RES
    s.render.film_transparent=True
    s.view_settings.view_transform='Standard'; s.view_settings.exposure=-.38; s.view_settings.look='Medium High Contrast'
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value=(.55,.68,1,1); bg.inputs[1].default_value=.45
    def area(loc,power,size,col):
        d=bpy.data.lights.new('l','AREA'); d.energy=power; d.size=size; d.color=col
        o=bpy.data.objects.new('l',d); bpy.context.collection.objects.link(o); o.location=loc
        o.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    area((-3.5,-4.5,5),420,2.5,(1,.95,.86))
    area((4.5,-3,1.5),110,3,(.7,.82,1))
    area((3,4,4),600,2,(.75,.88,1)); area((-4,3.5,2),380,2,(1,.75,.9))

def camera(target=(0,0,0),dist=8,height=1.3,side=-1.6,lens=70):
    c=bpy.data.cameras.new('c'); c.lens=lens*1.2
    o=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(o)
    o.location=(side,-dist,height+target[2])
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=o

def render(name):
    bpy.context.scene.render.filepath=f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)

def mat(col,col2=None,rough=.45,sss=.12,bump=0,bscale=8,emit=0,metal=0,coat=0,z0=-1,z1=1,var=.0):
    m=bpy.data.materials.new('m'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=n['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Scale'].default_value=.12
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    c=(*col,1); b.inputs['Base Color'].default_value=c
    src=None
    if col2:
        g=n.new('ShaderNodeNewGeometry'); s=n.new('ShaderNodeSeparateXYZ'); r=n.new('ShaderNodeMapRange'); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'
        l.new(g.outputs['Position'],s.inputs[0]); l.new(s.outputs['Z'],r.inputs['Value'])
        r.inputs['From Min'].default_value=z0; r.inputs['From Max'].default_value=z1; r.interpolation_type='SMOOTHSTEP'
        l.new(r.outputs[0],mx.inputs[0]); mx.inputs[6].default_value=(*col2,1); mx.inputs[7].default_value=c
        src=mx.outputs[2]; l.new(src,b.inputs['Base Color'])
    if var:
        no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=5; h=n.new('ShaderNodeHueSaturation')
        r2=n.new('ShaderNodeMapRange'); r2.inputs['From Min'].default_value=.3; r2.inputs['From Max'].default_value=.7
        r2.inputs['To Min'].default_value=1-var; r2.inputs['To Max'].default_value=1+var
        l.new(no.outputs[0],r2.inputs[0]); l.new(r2.outputs[0],h.inputs['Value'])
        if src: l.new(src,h.inputs['Color'])
        else: h.inputs['Color'].default_value=c
        src=h.outputs[0]; l.new(src,b.inputs['Base Color'])
    if emit:
        b.inputs['Emission Strength'].default_value=emit; b.inputs['Emission Color'].default_value=c
        if src: l.new(src,b.inputs['Emission Color'])
    if bump:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=bscale; t.inputs['Detail'].default_value=6
        bu=n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=bump; bu.inputs['Distance'].default_value=.08
        l.new(t.outputs[0],bu.inputs['Height']); l.new(bu.outputs[0],b.inputs['Normal'])
    return m

def ball(loc,sc,m=None,rot=(0,0,0),seg=48):
    if isinstance(sc,(int,float)): sc=(sc,)*3
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=loc,rotation=rot)
    o=bpy.context.object; o.scale=sc; bpy.ops.object.shade_smooth()
    if m: o.data.materials.append(m)
    return o
def cone(loc,r,h,m,rot=(0,0,0),r2=0,verts=32,smooth=True):
    bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r,radius2=r2,depth=h,location=loc,rotation=rot)
    o=bpy.context.object; o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def blend(objs,m,voxel=.035,smooth=14):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.join(); o=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel; r.use_smooth_shade=True
    s=o.modifiers.new('s','SMOOTH'); s.factor=.5; s.iterations=smooth
    bpy.ops.object.convert(target='MESH'); o=bpy.context.object
    o.data.materials.clear(); o.data.materials.append(m); bpy.ops.object.shade_smooth()
    return o
def fur(o,m,length=.12,count=2500,child=18,radius=.012,clump=.35,rough=.02):
    if len(o.data.materials)<2:o.data.materials.append(m)
    bpy.context.view_layer.objects.active=o
    p=o.modifiers.new('f','PARTICLE_SYSTEM').particle_system.settings
    p.type='HAIR'; p.count=count; p.hair_length=length; p.hair_step=4
    p.child_type='INTERPOLATED'; p.rendered_child_count=child; p.child_percent=child
    p.clump_factor=clump; p.roughness_1=rough; p.roughness_endpoint=rough*1.5
    p.root_radius=radius*100; p.tip_radius=radius*12; p.radius_scale=.01; p.material=len(o.data.materials)
    p.normal_factor=.012; p.tangent_factor=0; p.object_align_factor=(0,.004,-.012)
    p.hair_length=length; p.use_advanced_hair=True
def tube(pts,r0,r1,m,res=12):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=1; c.bevel_resolution=6; c.use_fill_caps=True
    s=c.splines.new('NURBS'); s.points.add(len(pts)-1); s.use_endpoint_u=True; s.order_u=min(4,len(pts)); s.resolution_u=res
    for i,p in enumerate(pts): s.points[i].co=(*p,1); s.points[i].radius=r0+(r1-r0)*i/(len(pts)-1)
    o=bpy.data.objects.new('t',c); bpy.context.collection.objects.link(o); c.materials.append(m); return o
def eye(x,y,z,r,iris,look=(0,0),glow=.35):
    s=1 if x>0 else -1
    ball((x,y,z),(r*.92,r*.55,r*1.08),mat((.012,.01,.02),rough=.08,sss=0,coat=1),rot=(0,0,s*.22))
    ball((x+look[0]-s*.01,y-r*.34,z-r*.22),(r*.62,r*.28,r*.62),mat(iris,rough=.15,sss=0,emit=glow,coat=1),rot=(0,0,s*.22))
    ball((x+look[0]-s*.01,y-r*.5,z-r*.1),(r*.4,r*.2,r*.46),mat((.004,.003,.01),rough=.08,sss=0,coat=1),rot=(0,0,s*.22))
    w=mat((1,1,1),emit=2.2)
    ball((x-r*.26,y-r*.62,z+r*.36),(r*.22,r*.1,r*.24),w); ball((x+r*.28,y-r*.62,z-r*.3),(r*.1,r*.06,r*.1),w)
def flat(poly,depth,m,loc=(0,0,0),rot=(0,0,0),sc=1):
    v=[(x*sc,-depth/2,z*sc) for x,z in poly]; me=bpy.data.meshes.new('p'); me.from_pydata(v,[],[list(range(len(v)))])
    o=bpy.data.objects.new('p',me); bpy.context.collection.objects.link(o); me.materials.append(m)
    o.location=loc;o.rotation_euler=rot
    s=o.modifiers.new('s','SOLIDIFY'); s.thickness=depth; b=o.modifiers.new('b','BEVEL'); b.width=.025; b.segments=3
    return o

# ---------------- egg
def eggmat():
    m=mat((1,.80,.45),(.98,.42,.30),rough=.28,sss=.25,coat=.6,z0=-1.1,z1=.9)
    n=m.node_tree.nodes;l=m.node_tree.links;b=n['Principled BSDF']; base=b.inputs['Base Color'].links[0].from_socket
    tc=n.new('ShaderNodeTexCoord')
    def spots(scale,lo,hi,col,prev,seed):
        mp=n.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(seed,seed*2,seed*.7)
        v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=scale; v.inputs['Randomness'].default_value=.75
        l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],v.inputs['Vector'])
        r=n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=lo;r.inputs['From Max'].default_value=hi;r.inputs['To Min'].default_value=1;r.inputs['To Max'].default_value=0
        l.new(v.outputs['Distance'],r.inputs[0]); x=n.new('ShaderNodeMix');x.data_type='RGBA'
        l.new(r.outputs[0],x.inputs[0]);l.new(prev,x.inputs[6]);x.inputs[7].default_value=(*col,1); return x.outputs[2]
    c=spots(1.7,.33,.35,(.02,.38,.55),base,3.1); c=spots(1.7,.22,.24,(.10,.75,.78),c,3.1); c=spots(5.5,.17,.19,(.75,.18,.20),c,9.2)
    l.new(c,b.inputs['Base Color']); return m
def zig(t):
    k=9; f=(t/(2*math.pi)*k)%1; a=abs(f*2-1); return .06+(a-.5)*(.34+.12*math.sin(t*2+1))
def radius(z): # egg profile, z in [-1.2,1.45]
    if z<0: u=z/1.15; return 1.05*math.sqrt(max(0,1-u*u))
    u=z/1.5; return 1.05*math.sqrt(max(0,1-u*u))*(1-.10*u*u)
def shell(part,m,inner):
    T=288;R=110;vs=[];fs=[]
    for i in range(R+1):
        for j in range(T):
            t=2*math.pi*j/T; cut=zig(t)
            a0,a1=(-math.pi/2,None)
            u=i/R
            if part=='full': ang=-math.pi/2+math.pi*u; z=math.sin(ang)*(1.15 if ang<0 else 1.5)
            else:
                ca=math.asin(max(-1,min(1,cut/(1.5 if cut>0 else 1.15))))
                ang=(-math.pi/2+(ca+math.pi/2)*u) if part=='bottom' else (ca+(math.pi/2-ca)*u)
                z=math.sin(ang)*(1.15 if ang<0 else 1.5)
            r=radius(z); vs.append((r*math.cos(t),r*math.sin(t),z))
    for i in range(R):
        for j in range(T):
            k=(j+1)%T; fs.append((i*T+j,i*T+k,(i+1)*T+k,(i+1)*T+j))
    me=bpy.data.meshes.new('e');me.from_pydata(vs,[],fs);o=bpy.data.objects.new('e',me);bpy.context.collection.objects.link(o)
    me.materials.append(m);me.materials.append(inner)
    for p in me.polygons:p.use_smooth=True
    if part!='full':
        s=o.modifiers.new('s','SOLIDIFY');s.thickness=.07;s.offset=-1;s.material_offset=1;s.material_offset_rim=1
    return o
def egg():
    for part in ('full','top','bottom'):
        reset(); camera((0,0,.15),8.6,.9,-1.2,72); shell(part,eggmat(),mat((1,.80,.42),emit=.9,sss=0)); render('egg' if part=='full' else 'egg_'+part)

# ---------------- pets
def pebble():
    reset(); random.seed(4); camera((0,0,.05),8.6,1.2,-1.7,66)
    rock=mat((.50,.56,.68),(.27,.30,.42),rough=.75,sss=0,bump=.55,bscale=7,z0=-1.2,z1=1,var=.18)
    def stone(loc,sc,seed,strength=.22,rot=(0,0,0)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,location=loc,rotation=rot);o=bpy.context.object;o.scale=sc
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        rnd=random.Random(seed); planes=[Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1))).normalized() for _ in range(26)]
        for v in o.data.vertices:
            u=Vector((v.co.x/sc[0],v.co.y/sc[1],v.co.z/sc[2]))
            for p in planes:
                d=u.dot(p)-(1-strength*.55)
                if d>0:u-=p*d
            v.co=(u.x*sc[0],u.y*sc[1],u.z*sc[2])
        s=o.modifiers.new('s','SMOOTH');s.iterations=2
        o.data.materials.append(rock);bpy.ops.object.shade_smooth();return o
    stone((0,0,0),(1.18,1.02,1.08),3)
    stone((-.55,-.28,-1.05),(.38,.46,.27),8);stone((.55,-.28,-1.05),(.38,.46,.27),9)
    stone((-1.18,-.25,-.28),(.27,.3,.40),5,rot=(0,.45,0));stone((1.18,-.25,-.28),(.27,.3,.40),6,rot=(0,-.45,0))
    cry=mat((.18,.85,1),(.10,.35,.95),rough=.08,sss=.1,emit=.45,coat=1,z0=.7,z1=2)
    for x,y,h,r,a,b in [(.05,.1,.95,.23,.05,.05),(-.33,.18,.62,.17,-.38,.1),(.40,.16,.68,.17,.42,0),(.18,-.18,.42,.12,.2,.35),(-.16,-.16,.36,.10,-.15,.35)]:
        o=cone((x,y,1.0+h*.35),r,h*.62,cry,(b,a,0),r2=r*1.12,verts=6,smooth=False)
        d=Vector((0,0,1)); d.rotate(o.rotation_euler); cone(o.location+d*(h*.31+h*.19),r*1.12,h*.38,cry,(b,a,0),verts=6,smooth=False)
    eye(-.40,-.92,.10,.30,(.15,.75,.95));eye(.40,-.92,.10,.30,(.15,.75,.95))
    tube([(-.13,-1.06,-.27),(-.05,-1.09,-.36),(.05,-1.09,-.36),(.13,-1.06,-.27)],.028,.028,mat((.05,.05,.09),rough=.5,sss=0))
    bl=mat((.95,.45,.55),rough=.6); ball((-.70,-.80,-.20),(.13,.05,.08),bl,(0,0,-.7));ball((.70,-.80,-.20),(.13,.05,.08),bl,(0,0,.7))
    render('pebble')

def mossback():
    reset(); random.seed(2); camera((0,-.1,.0),8.9,1.6,-2.0,66)
    skin=mat((.62,.80,.38),(.36,.58,.30),rough=.5,bump=.12,bscale=14,z0=-1.1,z1=.6)
    legs=[ball((x,y,-.86),(.33,.36,.42)) for x in(-.74,.74) for y in(-.55,.65)]
    blend([ball((0,-.05,-.45),(1.02,1.1,.5)),ball((0,-1.0,.0),(.66,.60,.58)),ball((0,-1.22,-.16),(.50,.46,.34)),ball((0,1.2,-.5),(.2,.4,.18))]+legs,skin)
    ball((0,.18,-.12),(1.26,1.24,.30),mat((.50,.30,.15),(.32,.18,.10),rough=.6,bump=.4,z0=-.4,z1=.1))
    moss=mat((.42,.72,.12),(.10,.34,.08),rough=.8,z0=-.1,z1=1.05,var=.35)
    d=ball((0,.22,.05),(1.16,1.14,.98),moss); bpy.ops.object.transform_apply(location=False,scale=True)
    fur(d,moss,.20,5000,22,.014,.6,.05)
    stem=mat((.95,.88,.74),rough=.6);cap=mat((.95,.20,.16),(.75,.08,.10),rough=.25,coat=.7,z0=.8,z1=1.6);wh=mat((1,.97,.9),rough=.5)
    for x,y,z,s,a in [(.22,.05,1.05,1,.12),(-.36,.02,.92,.66,-.3),(.62,.0,.80,.5,.5)]:
        cone((x,y,z+.13*s),.12*s,.46*s,stem,(0,a,0),r2=.09*s); dx=math.sin(a)*.4*s
        c=ball((x+dx,y,z+.36*s),(.36*s,.36*s,.27*s),cap,(0,a,0))
        for t,p in [(-2.3,.6),(-1.2,.75),(-.3,.55),(-1.7,1.15),(1.2,.6),(-2.9,1.0)]:
            q=Vector((math.sin(p)*math.cos(t)*.35*s,math.sin(p)*math.sin(t)*.35*s,math.cos(p)*.265*s)); q.rotate(c.rotation_euler); ball(Vector(c.location)+q,.055*s,wh,seg=16)
    pet=mat((1,.96,1),rough=.5);yel=mat((1,.72,.08),rough=.5)
    for cx,cy,cz in [(-.72,-.52,.55),(.18,-.80,.62)]:
        nrm=Vector((cx,cy-.22,cz*1.2)).normalized();q=nrm.to_track_quat('Z','Y')
        for i in range(7):
            v=Vector((math.cos(i*math.tau/7)*.12,math.sin(i*math.tau/7)*.12,.10));v.rotate(q)
            o=ball(Vector((cx,cy,cz))+v,(.085,.045,.02),pet,seg=16);o.rotation_mode='QUATERNION';from mathutils import Quaternion;o.rotation_quaternion=q@Quaternion((0,0,1),i*math.tau/7)
        v=Vector((0,0,.12));v.rotate(q);ball(Vector((cx,cy,cz))+v,.06,yel,seg=16)
    eye(-.32,-1.48,.14,.235,(.55,.85,.15));eye(.32,-1.48,.14,.235,(.55,.85,.15))
    tube([(-.17,-1.65,-.18),(-.06,-1.70,-.27),(.06,-1.70,-.27),(.17,-1.65,-.18)],.022,.022,mat((.10,.18,.06),rough=.5,sss=0))
    bl=mat((1,.50,.42),rough=.6);ball((-.46,-1.42,-.13),(.10,.05,.06),bl,(0,0,-.6));ball((.46,-1.42,-.13),(.10,.05,.06),bl,(0,0,.6))
    render('mossback')

def flame(loc,s,m1,m2,m3):
    for k,(m,sc) in enumerate(((m1,1),(m2,.68),(m3,.40))):
        pts=[(0,0,0),(.05,0,.35),(-.10,0,.75),(.10,0,1.15),(.02,0,1.5)]
        c=bpy.data.curves.new('f','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=8
        sp=c.splines.new('NURBS');sp.points.add(4);sp.use_endpoint_u=True;sp.order_u=4
        for i,(p,r) in enumerate(zip(pts,(.12,.50,.42,.17,.0))): sp.points[i].co=(p[0]*sc,-.32*k,p[2]*sc,1);sp.points[i].radius=r*sc
        o=bpy.data.objects.new('f',c);bpy.context.collection.objects.link(o);c.materials.append(m);o.location=loc;o.scale=(s,s*.6,s)
def emberling():
    reset(); random.seed(1); camera((0,0,.0),9.2,1.2,-1.9,66)
    org=mat((1,.40,.06),(.85,.17,.03),rough=.7,z0=-1.1,z1=1,var=.2);cream=mat((1,.88,.66),rough=.7,var=.1);dark=mat((.16,.05,.05),rough=.7,var=.2)
    body=blend([ball((0,.15,-.62),(.58,.60,.62)),ball((0,-.10,.36),(.86,.74,.68)),ball((-.42,-.32,.18),(.42,.4,.36)),ball((.42,-.32,.18),(.42,.4,.36))],org,.04)
    fur(body,org,.16,4500,22,.012,.45,.025)
    mz=blend([ball((0,-.62,.10),(.40,.36,.26)),ball((-.27,-.55,.10),(.26,.28,.22)),ball((.27,-.55,.10),(.26,.28,.22))],cream,.03);fur(mz,cream,.07,1800,18,.01,.4,.02)
    ch=ball((0,-.30,-.52),(.36,.26,.42),cream);bpy.ops.object.transform_apply(location=False,scale=True);fur(ch,cream,.15,1500,18,.012,.55,.03)
    for s in(-1,1):
        e=cone((s*.56,.02,1.10),.33,.78,org,(-.08,s*.36,0),r2=.03);e.scale=(1,.55,1);bpy.ops.object.transform_apply(location=False,scale=True);fur(e,org,.07,900,16,.011,.4,.02)
        i=cone((s*.55,-.13,1.05),.20,.55,dark,(-.02,s*.36,0),r2=.02);i.scale=(1,.4,1)
        l=blend([ball((s*.32,-.34,-1.02),(.20,.22,.28)),ball((s*.32,-.46,-1.2),(.22,.27,.14))],dark,.03);fur(l,dark,.05,700,14,.01,.3,.02)
        h=blend([ball((s*.52,.22,-.92),(.28,.40,.36)),ball((s*.56,-.10,-1.2),(.20,.28,.13))],org,.03);fur(h,org,.07,900,16,.011,.4,.02)
    t=blend([ball((.62,.62,-.72),.2),ball((.95,.62,-.55),.26),ball((1.18,.60,-.20),.31),ball((1.24,.58,.12),.27)],org,.04);fur(t,org,.10,1400,18,.012,.5,.03)
    f1,f2,f3=mat((1,.20,.02),emit=1.3),mat((1,.52,.03),emit=1.7),mat((1,.88,.30),emit=1.8)
    flame((1.26,.52,.10),.88,f1,f2,f3); flame((0,-.08,.92),.52,f1,f2,f3)
    ball((0,-.97,.21),(.10,.07,.075),mat((.03,.015,.02),rough=.12,coat=1,sss=0))
    eye(-.37,-.77,.46,.235,(1,.50,.05),glow=.6);eye(.37,-.77,.46,.235,(1,.50,.05),glow=.6)
    tube([(-.15,-.96,.04),(-.07,-.99,-.03),(0,-.99,.04),(.07,-.99,-.03),(.15,-.96,.04)],.018,.018,mat((.2,.05,.05),sss=0))
    render('emberling')

BOLT=[(.10,1),(-.42,-.05),(-.05,-.05),(-.28,-1),(.45,.22),(.07,.22),(.42,1)]
def stormwing():
    reset(); random.seed(5); camera((0,0,.08),10.0,1.0,-1.5,66)
    blue=mat((.10,.30,.95),(.05,.08,.42),rough=.38,coat=.4,z0=-1.0,z1=1.1,bump=.08,bscale=20);belly=mat((.70,.90,1),(.40,.66,1),rough=.4,z0=-1,z1=.5)
    gold=mat((1,.72,.10),rough=.22,coat=1,emit=.55,sss=0)
    blend([ball((0,.05,-.42),(.62,.58,.66)),ball((0,-.08,.52),(.74,.68,.62)),ball((0,-.55,.34),(.36,.34,.26)),ball((-.3,-.1,-.98),(.22,.32,.2)),ball((.3,-.1,-.98),(.22,.32,.2)),ball((0,.6,-.75),(.24,.4,.22))],blue)
    ball((0,-.24,-.42),(.44,.40,.50),belly)
    for i in range(3): ball((0,.0-.0*i,1.05-.0*i),(.01,.01,.01),blue)
    fe=[mat(c,rough=.35,coat=.5,emit=e) for c,e in (((.06,.16,.70),0),((.08,.38,1),.05),((.20,.78,1),.35))]
    for s in(-1,1):
        for row,(n,L,w,m) in enumerate(((8,1.55,.20,fe[0]),(7,1.10,.18,fe[1]),(6,.68,.15,fe[2]))):
            for i in range(n):
                a=math.radians(78-i*(118/(n-1))); l=L*(1-.055*abs(i-1.5))
                x=.46+math.cos(a)*l*.55;z=.02+math.sin(a)*l*.55
                ball((s*x,.42-row*.12-i*.012,z),(l*.56,.06,w),m,(0,-s*a if s>0 else a,0),seg=32)
        ball((s*.52,.18,.0),(.26,.22,.30),fe[2])
        flat(BOLT,.10,gold,(s*.47,-.02,1.40),(0,s*.38,0),.42)
        for k in range(3): cone((s*(.2+k*.1),-.40,-1.10),.05,.16,gold,(1.5,0,0))
    cone((0,-.93,.34),.13,.26,gold,(1.75,0,0),r2=.02)
    flat(BOLT,.06,gold,(0,-.66,-.40),(.12,0,0),.25)
    eye(-.33,-.68,.60,.235,(.20,.85,1),glow=.9);eye(.33,-.68,.60,.235,(.20,.85,1),glow=.9)
    cl=mat((.93,.96,1),(.52,.62,.88),rough=.9,sss=.35,z0=-1.7,z1=-1.0)
    blend([ball((x,y,z),r) for x,y,z,r in [(-.95,0,-1.34,.32),(-.5,-.2,-1.36,.40),(0,-.28,-1.40,.42),(.5,-.2,-1.36,.40),(.95,0,-1.34,.32),(0,.3,-1.32,.45),(-.62,.3,-1.26,.38),(.62,.3,-1.26,.38)]],cl,.04,6)
    for s in(-1,1): flat(BOLT,.07,gold,(s*.62,-.62,-1.60),(0,s*.15,0),.24)
    render('stormwing')

def voidling():
    reset(); random.seed(8); camera((0,0,.0),9.4,1.5,-1.4,66)
    v=mat((.055,.02,.16),(.16,.02,.34),rough=.22,coat=.9,sss=0,z0=-1.3,z1=.6)
    n=v.node_tree.nodes;l=v.node_tree.links;b=n['Principled BSDF'];tc=n.new('ShaderNodeTexCoord')
    vo=n.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=7;r=n.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.05;r.inputs['From Max'].default_value=.10;r.inputs['To Min'].default_value=1;r.inputs['To Max'].default_value=0
    l.new(tc.outputs['Object'],vo.inputs['Vector']);l.new(vo.outputs['Distance'],r.inputs[0])
    no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.5;no.inputs['Detail'].default_value=5;l.new(tc.outputs['Object'],no.inputs['Vector'])
    cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.46;cr.color_ramp.elements[0].color=(0,0,0,1);cr.color_ramp.elements[1].position=.72;cr.color_ramp.elements[1].color=(.85,.06,.75,1);x=cr.color_ramp.elements.new(.57);x.color=(.13,.04,.55,1)
    l.new(no.outputs[0],cr.inputs[0]);mx=n.new('ShaderNodeMix');mx.data_type='RGBA';l.new(r.outputs[0],mx.inputs[0]);l.new(cr.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(1,.92,1,1)
    l.new(mx.outputs[2],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=1.0
    blend([ball((0,0,.22),(.98,.88,.86)),ball((0,.05,-.45),(.66,.60,.55)),ball((.10,.05,-.95),(.38,.36,.36)),ball((.28,.05,-1.28),(.22,.2,.24)),ball((.50,.05,-1.48),(.12,.12,.13)),ball((-.92,-.2,-.38),(.22,.2,.34),rot=(0,.6,0)),ball((.92,-.2,-.38),(.22,.2,.34),rot=(0,-.6,0))],v,.035,10)
    hr=mat((1,.10,.55),(.10,.02,.22),rough=.2,coat=1,emit=.5,sss=0,z0=.85,z1=1.75)
    for s in(-1,1): tube([(s*.48,.0,.82),(s*.90,.02,1.08),(s*1.08,-.02,1.48),(s*.74,-.08,1.86)],.21,.012,hr)
    pk=mat((1,.10,.62),emit=2.2,sss=0);hot=mat((1,.62,.92),emit=2.2,sss=0)
    for s in(-1,1):
        ball((s*.40,-.80,.26),(.25,.12,.29),pk,(0,s*.28,s*.35)); ball((s*.40,-.87,.25),(.17,.10,.20),hot,(0,s*.28,s*.35)); ball((s*.385,-.955,.25),(.055,.04,.16),mat((.02,0,.05),sss=0),(0,s*.1,s*.3))
    tube([(-.25,-.86,-.17),(-.10,-.93,-.27),(.10,-.93,-.27),(.25,-.86,-.17)],.03,.03,pk)
    for s in(-1,1): cone((s*.13,-.91,-.29),.04,.12,hot,(math.pi,0,0))
    ring=[(1.52,.035,(1,.25,.70),2),(1.68,.055,(.65,.12,1),1.6),(1.84,.02,(.25,.65,1),2)]
    for R,rr,c,e in ring:
        bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=rr,major_segments=128,location=(0,0,-.32),rotation=(.20,-.24,0));bpy.context.object.data.materials.append(mat(c,emit=e,sss=0));bpy.ops.object.shade_smooth()
    from mathutils import Euler
    for i in range(16):
        a=random.random()*math.tau;R=random.uniform(1.45,1.95);p=Vector((R*math.cos(a),R*math.sin(a),random.uniform(-.06,.06)));p.rotate(Euler((.20,-.24,0)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.03,.09),location=p+Vector((0,0,-.32)));bpy.context.object.data.materials.append(hr if i%2 else pk)
    render('voidling')

for name in sys.argv[1:]: globals()[name]()
