import bpy, math, random
from mathutils import Vector, noise
def obj(name,mesh):
 o=bpy.data.objects.new('ENV14 '+name,mesh);col.objects.link(o);return o
def mesh(name,verts,faces,material=None):
 me=bpy.data.meshes.new('ENV14 '+name);me.from_pydata(verts,[],faces);me.update();o=obj(name,me)
 if material:me.materials.append(material)
 return o
def mat(name):
 m=bpy.data.materials.new('ENV14 '+name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();return m,nt
def link(nt,v,inp):
 if isinstance(v,(float,int,tuple,list)):inp.default_value=v
 else:nt.links.new(v,inp)
def mathn(nt,op,a,b=0):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op;link(nt,a,n.inputs[0]);link(nt,b,n.inputs[1]);return n.outputs[0]
def mul(nt,a,b):return mathn(nt,'MULTIPLY',a,b)
def add(nt,a,b):return mathn(nt,'ADD',a,b)
def sub(nt,a,b):return mathn(nt,'SUBTRACT',a,b)
def vm(nt,op,a,b):
 n=nt.nodes.new('ShaderNodeVectorMath');n.operation=op;link(nt,a,n.inputs[0]);link(nt,b,n.inputs[1]);return n.outputs[0]
def mix(nt,f,a,b,op='MIX'):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type=op;link(nt,f,n.inputs[0]);link(nt,a,n.inputs[1]);link(nt,b,n.inputs[2]);return n.outputs[0]
def ramp(nt,x,stops):
 n=nt.nodes.new('ShaderNodeValToRGB');r=n.color_ramp;r.interpolation='EASE'
 r.elements[0].position=stops[0][0];r.elements[0].color=stops[0][1]
 r.elements[1].position=stops[-1][0];r.elements[1].color=stops[-1][1]
 for pos,c in stops[1:-1]:r.elements.new(pos).color=c
 link(nt,x,n.inputs[0]);return n.outputs[0]
def smooth(nt,x,a,b):
 n=nt.nodes.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHERSTEP';link(nt,x,n.inputs[0]);n.inputs['From Min'].default_value=a;n.inputs['From Max'].default_value=b;return n.outputs[0]
def geom(nt):
 g=nt.nodes.new('ShaderNodeNewGeometry');sp=nt.nodes.new('ShaderNodeSeparateXYZ');link(nt,g.outputs['Position'],sp.inputs[0]);return g.outputs['Position'],sp.outputs
def texnoise(nt,p,scale,detail=4,rough=.63):
 n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough;link(nt,p,n.inputs['Vector']);return n
def gauss(nt,coords,center,radii):
 terms=[]
 for i,a in enumerate('XYZ'):
  d=sub(nt,coords[a],center[i]);terms.append(mul(nt,mul(nt,d,d),1/(radii[i]**2)))
 return mathn(nt,'EXPONENT',mul(nt,add(nt,add(nt,terms[0],terms[1]),terms[2]),-1))
def simple(name,lo,hi,em=.18,scale=.7):
 m,nt=mat(name);g,_=geom(nt);n=texnoise(nt,g,scale,4).outputs['Fac']
 c=ramp(nt,n,[(.22,(*lo,1)),(.78,(*hi,1))]);p=nt.nodes.new('ShaderNodeBsdfPrincipled');link(nt,c,p.inputs['Base Color']);link(nt,c,p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=em;p.inputs['Roughness'].default_value=.92;p.inputs['Specular IOR Level'].default_value=.12
 bump=nt.nodes.new('ShaderNodeBump');link(nt,texnoise(nt,g,4,3).outputs['Fac'],bump.inputs['Height']);bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.06;link(nt,bump.outputs[0],p.inputs['Normal'])
 o=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,p.outputs[0],o.inputs['Surface']);return m
def area(name,loc,aim,energy,color,size,sy=None):
 l=bpy.data.lights.new('ENV14 '+name,'AREA');l.energy=energy;l.color=color;l.shape='RECTANGLE' if sy else 'DISK';l.size=size
 if sy:l.size_y=sy
 o=obj(name,l);o.location=loc;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler();return o
def sun(name,dir,energy,color,angle):
 l=bpy.data.lights.new('ENV14 '+name,'SUN');l.energy=energy;l.color=color;l.angle=angle;o=obj(name,l);o.rotation_euler=Vector(dir).to_track_quat('-Z','Y').to_euler();return o
