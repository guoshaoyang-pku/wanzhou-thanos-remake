from pathlib import Path
p=Path('src/apply_env.py');s=p.read_text()
# Non-cellular soil: independently varying elongated soot patches + fractured granules.
a=s.index('# Ground with multi-scale')
b=s.index("ground.data.materials.clear()",a)
s=s[:a]+'''# Irregular ash, fine gravel and soot patches; no Voronoi/cellular boundary network.
gm,nt=mat('windblown charcoal and rubble');p,xyz=geom(nt)
warp=texnoise(nt,vm(nt,'MULTIPLY',p,(.38,.47,1)),1.0,3,.62)
q=vm(nt,'ADD',p,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(2.6,2.6,.18)))
broad=texnoise(nt,vm(nt,'MULTIPLY',q,(.38,.65,1)),.91,4,.68).outputs['Fac']
mid=texnoise(nt,q,3.5,4,.66).outputs['Fac']
fine=texnoise(nt,p,26,3,.70).outputs['Fac']
stone=texnoise(nt,vm(nt,'MULTIPLY',q,(1.0,.82,1)),12.4,2,.67).outputs['Fac']
base=ramp(nt,broad,[(.12,(.007,.007,.009,1)),(.32,(.015,.016,.018,1)),(.50,(.036,.033,.030,1)),(.66,(.085,.070,.056,1)),(.85,(.145,.124,.10,1))])
mottle=ramp(nt,mid,[(.12,(.45,.45,.48,1)),(.47,(.83,.80,.77,1)),(.72,(1.25,1.18,1.09,1)),(.90,(1.40,1.32,1.22,1))])
soil=mix(nt,1,base,mottle,'MULTIPLY')
chips=mul(nt,smooth(nt,stone,.62,.76),smooth(nt,mid,.30,.57))
soil=mix(nt,mul(nt,chips,.63),soil,(.12,.108,.093,1))
bank=smooth(nt,xyz['Y'],1.0,7.0);gain=add(nt,.37,mul(nt,bank,.93))
soil=mix(nt,1,soil,gain,'MULTIPLY')
bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(nt,soil,bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.96;bs.inputs['Specular IOR Level'].default_value=.095
ash_glow=ramp(nt,broad,[(.10,(.095,.082,.071,1)),(.48,(.15,.132,.119,1)),(.85,(.27,.235,.202,1))])
link(nt,ash_glow,bs.inputs['Emission Color']);link(nt,add(nt,.009,mul(nt,smooth(nt,xyz['Y'],2.0,9.0),.65)),bs.inputs['Emission Strength'])
b1=nt.nodes.new('ShaderNodeBump');link(nt,fine,b1.inputs['Height']);b1.inputs['Strength'].default_value=.45;b1.inputs['Distance'].default_value=.025
b2=nt.nodes.new('ShaderNodeBump');link(nt,add(nt,mul(nt,mid,.24),mul(nt,chips,.76)),b2.inputs['Height']);b2.inputs['Strength'].default_value=.61;b2.inputs['Distance'].default_value=.074;link(nt,b1.outputs[0],b2.inputs['Normal']);link(nt,b2.outputs[0],bs.inputs['Normal'])
o=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,bs.outputs[0],o.inputs['Surface'])
'''+s[b:]
# Eliminate shell geometry; implement analytic sky on World, with distinct camera
# radiance and neutral lighting branch. No solar mesh, no opaque circular mask.
a=s.index('# 360-degree procedural storm dome')
b=s.index('# Feathered, spatial haze',a)
s=s[:a]+'''# Geometry-free sky, evaluated from normalized world ray.  Warm white sky bank
# remains bright even beyond the solar aperture; clouds are soft grey shapes.
nt=world.node_tree;nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord')
# World Generated/Normal is the outgoing direction for World shaders; use Normal.
n0=nt.nodes.new('ShaderNodeVectorMath');n0.operation='NORMALIZE';link(nt,tc.outputs['Normal'],n0.inputs[0]);direction=n0.outputs[0]
def ray(f,u,v):
 s.frame_set(f);bpy.context.view_layer.update();cam=s.camera;fr=cam.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr]
 return (cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),fr[0].z))).normalized()
keys=[994,1006,1013,1052,1095,1108,1135,1160,1175,1203,1229,1249,1275,1312,1360]
# B00/B07/B14 broad overhead bank; B03/B06 halo left; B05 sky on right.
uvs=[(.23,.75),(.13,.77),(.23,.77),(.16,.77),(.72,.8),(.80,.76),(.16,.77),(.43,.82),(.25,.87),(.16,.72),(.8,.82),(.18,.78),(.22,.85),(.77,.78),(.29,.76)]
fixed=Vector((-.43,.85,.48)).normalized()
dirs=[]
for f,(u,v0) in zip(keys,uvs):
 d=ray(f,u,v0);dirs.append(d if d.z>.12 else fixed.copy())
s.frame_set(990);bpy.context.view_layer.update()
def shot_value(label,values):
 n=nt.nodes.new('ShaderNodeValue');n.label=label;n.outputs[0].default_value=float(values[0])
 for f,v in zip(cuts,values):
  n.outputs[0].default_value=float(v);n.outputs[0].keyframe_insert('default_value',frame=f)
 action=nt.animation_data.action;action.name='ENV14 sky aperture shot constants'
 for la in action.layers:
  for st in la.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='CONSTANT'
 return n.outputs[0]
combine=nt.nodes.new('ShaderNodeCombineXYZ')
for i,k in enumerate('XYZ'):link(nt,shot_value('Slit direction '+k,[d[i] for d in dirs]),combine.inputs[i])
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';link(nt,direction,dot.inputs[0]);link(nt,combine.outputs[0],dot.inputs[1])
dist=mul(nt,sub(nt,1,dot.outputs['Value']),2)
# Very broad, low contrast storm clouds: layered billows rather than marble.
p0=vm(nt,'MULTIPLY',direction,(5.0,5.0,7.2));warp=texnoise(nt,p0,.73,2,.56)
q=vm(nt,'ADD',direction,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(.075,.075,.06)))
large=texnoise(nt,vm(nt,'MULTIPLY',q,(4.7,4.7,6.2)),1,3,.56).outputs['Fac']
small=texnoise(nt,vm(nt,'MULTIPLY',q,(12.5,12.5,15.5)),1,2,.56).outputs['Fac']
density=add(nt,mul(nt,large,.78),mul(nt,small,.22))
grey=ramp(nt,density,[(.10,(.21,.216,.23,1)),(.33,(.33,.337,.35,1)),(.48,(.18,.185,.20,1)),(.64,(.075,.085,.102,1)),(.83,(.038,.045,.06,1))])
lit=ramp(nt,density,[(.12,(3.5,3.12,2.64,1)),(.30,(2.85,2.51,2.14,1)),(.46,(1.9,1.71,1.49,1)),(.62,(.71,.68,.65,1)),(.84,(.28,.29,.31,1))])
# Sky luminance is broad and softly blended; avoid the prior ring/disc contour.
width=shot_value('sky broadness',[1.65,1.15,1.25,1.25,.72,1.1,1.0,1.65,.73,1.15,.7,1.20,.55,.85,1.70])
zone=mathn(nt,'EXPONENT',mul(nt,dist,mathn(nt,'DIVIDE',-2.8,width)))
openmask=smooth(nt,add(nt,mul(nt,zone,.87),mul(nt,sub(nt,.60,density),.68)),.10,.84)
c=mix(nt,openmask,grey,lit)
# Warm low solar core is a radiance lobe only, not an occulting object.
core=mathn(nt,'EXPONENT',mul(nt,dist,-86.))
power=shot_value('native solar glow B03/B06',[4.,5.,4.,9.,1.5,3.,5.2,4.5,1.2,4.,1.,3.2,.6,1.2,4.5])
sunrad=mul(nt,core,mul(nt,sub(nt,1,mul(nt,smooth(nt,density,.43,.8),.50)),power))
c=mix(nt,1,c,mix(nt,1,(1,.91,.78,1),sunrad,'MULTIPLY'),'ADD')
# A camera-only World color in Eevee, ambient light remains modest.
visible=nt.nodes.new('ShaderNodeBackground');visible.name='ENV14 visible sky';link(nt,c,visible.inputs[0]);visible.inputs[1].default_value=1.0
ambient=nt.nodes.new('ShaderNodeBackground');ambient.name='ENV14 illumination';ambient.inputs[0].default_value=(.26,.26,.28,1);ambient.inputs[1].default_value=.22
lp=nt.nodes.new('ShaderNodeLightPath');mixsh=nt.nodes.new('ShaderNodeMixShader');link(nt,lp.outputs['Is Camera Ray'],mixsh.inputs[0]);link(nt,ambient.outputs[0],mixsh.inputs[1]);link(nt,visible.outputs[0],mixsh.inputs[2])
oo=nt.nodes.new('ShaderNodeOutputWorld');link(nt,mixsh.outputs[0],oo.inputs[0])
''' +s[b:]
# More visible actors via ambient/edge fill, lower sun angle.
s=s.replace("(.43,-.85,-.48),2.8,(1,.79,.51),.085","(.43,-.85,-.40),2.8,(1,.83,.62),.085")
s=s.replace("115,(1,.89,.81),4.2","150,(1,.91,.83),4.2")
s=s.replace("155,(.70,.81,1),4.0","180,(.83,.87,1),4.0")
# Remove original decorative B06 halo (not original contact VFX), if it exists.
s=s.replace("or o.name.startswith(('broken columns','broken cross beam','far ridge'))","or o.name.startswith(('broken columns','broken cross beam','far ridge')) or o.name=='R3 B06 distant warm optical halo'")
# Its action stays in fp; hide via driver? hide_render keyed on old sphere, set hold
# via material-independent hide at render collection level rather than deleting action.
s=s.replace("o.hide_render=True;hidden.append(o.name)","""if o.name=='R3 B06 distant warm optical halo':
   # animated hide_render would override a direct boolean: move only the
   # known decorative halo into its own render-disabled collection.
   hcol=bpy.data.collections.new('ENV14 disabled obsolete halo');s.collection.children.link(hcol);hcol.hide_render=True
   for c0 in list(o.users_collection):c0.objects.unlink(o)
   hcol.objects.link(o)
  else:o.hide_render=True
  hidden.append(o.name)""")
s=s.replace("s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='8'","s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='8'")
# B06 halo is in old environment scope; original Action hashed, untouched.
p.write_text(s)
