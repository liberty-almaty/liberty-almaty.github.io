import bpy,bmesh,math,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
# Renders the LIBERTY keyboard header: python hero.py WIDTH SAMPLES OUT.png TEXT.ttf LETTERS.ttf
RES=int(sys.argv[1]);SMP=int(sys.argv[2]);OUT,TXT,BIG=sys.argv[3:6]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;col=sc.collection
def srgb(h):
    v=[int(h[i:i+2],16)/255 for i in(1,3,5)]
    return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in v)+(1,)
def mat(c,rough,metal=0,em=None,es=0,bump=0,bs=60,sss=0,coat=0):
    m=bpy.data.materials.new("m");m.use_nodes=True;t=m.node_tree;b=t.nodes["Principled BSDF"]
    def I(k,v):b.inputs[k].default_value=v
    I("Base Color",srgb(c));I("Roughness",rough);I("Metallic",metal);I("Coat Weight",coat);I("Coat Roughness",.15)
    if sss:I("Subsurface Weight",sss);I("Subsurface Radius",(.08,.1,.02))
    if em:I("Emission Color",srgb(em));I("Emission Strength",es)
    if bump:
        nz=t.nodes.new("ShaderNodeTexNoise");nz.inputs["Scale"].default_value=bs;nz.inputs["Detail"].default_value=3
        tc=t.nodes.new("ShaderNodeNewGeometry");t.links.new(tc.outputs["Position"],nz.inputs["Vector"])
        bp=t.nodes.new("ShaderNodeBump");bp.inputs["Strength"].default_value=bump;bp.inputs["Distance"].default_value=.01
        t.links.new(nz.outputs[0],bp.inputs["Height"]);t.links.new(bp.outputs["Normal"],b.inputs["Normal"])
    return m
DARK=mat("#23252b",.5,bump=.25);LIME=mat("#c6f51a",.34,bump=.10,sss=.10,coat=.3,em="#b4ee00",es=.10)
INK=mat("#0b0d08",.5);LEG=mat("#b9becb",.6,em="#b9becb",es=.05)
CASE=mat("#3a3c44",.38,metal=.85,bump=.12,bs=140);GLOW=mat("#000000",1,em="#6a30ff",es=1.5)
def rr(hw,hh,r,cy,z,n=10):
    P=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n+1):
            a=math.radians(a0+90*i/n);P.append((sx*(hw-r)+r*math.cos(a),cy+sy*(hh-r)+r*math.sin(a),z))
    Q=[]
    for i,p in enumerate(P):
        Q.append(p)
        if i%(n+1)==n:
            q=P[(i+1)%len(P)];Q+=[(p[0]+(q[0]-p[0])*t/12,p[1]+(q[1]-p[1])*t/12,z)for t in range(1,12)]
    return Q
def cap(w,cv):
    H=.50;bw=w/2-.035;bh=.465;tw=w/2-.155;th=.375;cy=.035
    R=[rr(bw,bh,.07,0,0),rr(bw,bh,.075,0,.06)]
    for q in(.3,.6,.88):R.append(rr(bw+(tw+.02-bw)*q,bh+(th+.02-bh)*q,.075+.05*q,cy*q,.06+(H-.10)*q))
    for a in(20,45,70,90):
        a=math.radians(a);e=.045;d=e*(1-math.cos(a));R.append(rr(tw+.02-d,th+.02-d,.125,cy,H-e+e*math.sin(a)))
    A,B=tw-.025,th-.025
    def z(x,y):
        v=max(0,1-((y-cy)/B)**2)
        return H+.02*v*min(1,max(0,(A-abs(x))/.3)) if cv else H-.055*max(0,1-(x/A)**2)*v
    for s in(.97,.93,.84,.72,.58,.42,.26,.12):
        g=[]
        for x,y,_ in rr(A,B,.10,cy,0):
            if not cv:x*=s
            elif abs(x)>(1-s)*B:x-=math.copysign((1-s)*B,x)
            y=cy+(y-cy)*s;g.append((x,y,z(x,y)))
        R.append(g)
    V=[p for r in R for p in r];n=len(R[0])
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)for i in range(len(R)-1)for j in range(n)]
    F.append(tuple((len(R)-1)*n+j for j in range(n)))
    me=bpy.data.meshes.new("cap");me.from_pydata(V,[],F);me.shade_smooth();me.materials.append(DARK)
    return me,BVHTree.FromPolygons([Vector(v)for v in V],F)
CAPS={};FONTS={}
def add(me,loc):
    o=bpy.data.objects.new("o",me);o.location=loc;col.objects.link(o);return o
def text(s,size,font,m,loc,bvh,rel):
    if font not in FONTS:FONTS[font]=bpy.data.fonts.load(font)
    cu=bpy.data.curves.new("t","FONT");cu.body=s;cu.size=size;cu.font=FONTS[font];cu.resolution_u=8
    o=add(cu,(0,0,0));bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o)
    ys=[v.co.y for v in me.vertices];xs=[v.co.x for v in me.vertices]
    ox=(max(xs)+min(xs))/2;oy=(max(ys)+min(ys))/2
    b=bmesh.new();b.from_mesh(me);bmesh.ops.triangulate(b,faces=b.faces[:])
    for _ in range(2):
        L=[e for e in b.edges if e.calc_length()>.07]
        if L:bmesh.ops.subdivide_edges(b,edges=L,cuts=2);bmesh.ops.triangulate(b,faces=b.faces[:])
    for v in b.verts:
        v.co.x+=rel[0]-ox;v.co.y+=rel[1]-oy
        h=bvh.ray_cast(Vector((v.co.x,v.co.y,2)),Vector((0,0,-1)));v.co.z=(h[0].z if h[0] else .5)+.004
    b.to_mesh(me);b.free();me.materials.clear();me.materials.append(m);add(me,loc)
def key(x,y,w=1,leg=None,small=None,big=None,cv=False):
    if(w,cv)not in CAPS:CAPS[w,cv]=cap(w,cv)
    me,bv=CAPS[w,cv];L=(x,y,0);o=add(me,L)
    if big:
        o.material_slots[0].link='OBJECT';o.material_slots[0].material=LIME;text(big,.66,BIG,INK,L,bv,(0,.035))
    if leg:
        one=len(leg)==1;text(leg,.215 if one else .15,TXT,LEG,L,bv,(-.14 if one else 0,.17 if one else .035))
    if small:text(small,.19,TXT,LEG,L,bv,(.13,-.10))
def row(y,x,items):
    for it in items:
        w=it.get("w",1);key(x+w/2,y,**it);x+=w
k=lambda a,b=None,w=1:dict(leg=a,small=b,w=w)
P=lambda a,b:[k(i,j)for i,j in zip(a,b)]
row(0,-6.25,[k(None),k("Caps",w=1.75)]+[dict(big=c)for c in"LIBERTY"]+P("KL;'","ЛДЖЭ"))
row(1,-6.5,[k("Tab",w=2.5)]+P("QWERTYUIOP[]","ЙЦУКЕНГШЩЗХЪ"))
row(2,-6.5,[k("Esc",w=1.5),k("~","Ё")]+P("1234567890-=",'!"№;%:?*()_+'))
row(-1,-6.75,[k("Shift",w=3)]+P("ZXCVBNM<>/","ЯЧСМИТЬБЮ."))
row(-2,-6.875,[k("Ctrl",w=2.5),k("Alt",w=1.25)]);key(0,-2,w=6.25,cv=True)
row(-2,3.125,[k("Alt",w=1.25),k("Fn",w=1.25),k("Ctrl",w=1.5)])
def box(x0,x1,y0,y1,z0,z1,m):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1)
    for v in b.verts:v.co=((x0+x1)/2+v.co.x*(x1-x0),(y0+y1)/2+v.co.y*(y1-y0),(z0+z1)/2+v.co.z*(z1-z0))
    me=bpy.data.meshes.new("b");b.to_mesh(me);b.free();me.materials.append(m);add(me,(0,0,0))
box(-9,9,-2.53,4.2,-.2,-.12,GLOW);box(-9,9,-3.98,-2.56,-.75,.24,CASE);box(-9,9,2.55,2.66,-.3,.16,CASE)
def look(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()
def area(loc,to,size,sy,e,c):
    l=bpy.data.lights.new("l","AREA");l.energy=e;l.color=srgb(c)[:3];l.shape="RECTANGLE";l.size=size;l.size_y=sy;look(add(l,loc),to)
area((-4,5,7),(0,0,0),5,3,620,"#fffaf0");area((6,3,4),(0,0,0),4,4,330,"#a98cff");area((0,-7,5),(0,-1,0),7,2,170,"#e6ecff")
sc.world=bpy.data.worlds.new("w");sc.world.use_nodes=True
sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.02,.02,.03,1)
c=bpy.data.cameras.new("c");tl=math.radians(17);D=26
co=add(c,(0,.05-math.sin(tl)*D,.35+math.cos(tl)*D));look(co,(0,.05,.35));sc.camera=co
c.sensor_width=36;c.lens=36*D/11.9;c.dof.use_dof=True;c.dof.focus_distance=D-.1;c.dof.aperture_fstop=.55
sc.render.engine="CYCLES";cy=sc.cycles;cy.samples=SMP;cy.use_denoising=True;cy.denoiser="OPENIMAGEDENOISE";cy.max_bounces=6;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.02
r=sc.render;r.resolution_x=RES;r.resolution_y=int(RES*.4);r.filepath=OUT;r.image_settings.file_format="PNG"
sc.view_settings.view_transform="Khronos PBR Neutral";sc.view_settings.exposure=.22
bpy.ops.render.render(write_still=True)
