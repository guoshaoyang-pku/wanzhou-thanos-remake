from pathlib import Path
p=Path(__file__).with_name('apply_env.py');s=p.read_text()
# New cloud model: nonuniform storm opacity instead of the R1 broad additive wash.
start=s.index("dx=sub(nt,xyz['X'],cx)")
end=s.index("em=nt.nodes.new('ShaderNodeEmission')",start)
s=s[:start]+'''dx=sub(nt,xyz['X'],cx);dz=sub(nt,xyz['Z'],cz)
# Broad 3D domain-warped billows; cloud shape not tied to the camera.
p0=vm(nt,'MULTIPLY',pos,(.095,.05,.12))
warp=texnoise(nt,p0,.66,3,.59)
warpvec=vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5))
warpvec=vm(nt,'MULTIPLY',warpvec,(9.0,5.0,6.0))
q=vm(nt,'ADD',pos,warpvec)
q1=vm(nt,'MULTIPLY',q,(.103,.04,.19))
q2=vm(nt,'MULTIPLY',q,(.048,.04,.084))
billow=texnoise(nt,q1,1.0,4,.68).outputs['Fac']
large=texnoise(nt,q2,1.0,3,.58).outputs['Fac']
density=add(nt,mul(nt,billow,.70),mul(nt,large,.30))
# Dark bluish storm clouds, a lit scalloped edge, and soft occlusion.
cloudshade=ramp(nt,density,[(.13,(.033,.042,.060,1)),(.34,(.092,.112,.149,1)),(.43,(.065,.079,.108,1)),(.51,(.036,.043,.060,1)),(.65,(.012,.018,.029,1)),(.83,(.006,.010,.017,1))])
# A torn, elongated aperture in the left/upper bank. Distortion makes the
# visible boundary a cloud contour, not a smooth radial gradient.
bend=mul(nt,sub(nt,large,.5),10.)
dist=add(nt,mul(nt,mul(nt,add(nt,dx,bend),add(nt,dx,bend)),1/245),mul(nt,mul(nt,add(nt,dz,mul(nt,sub(nt,billow,.5),7.5)),add(nt,dz,mul(nt,sub(nt,billow,.5),7.5))),1/112))
zone=mathn(nt,'EXPONENT',mul(nt,dist,-1))
# The bright slit follows clear holes in overlapping cloud lobes.
opening=smooth(nt,sub(nt,add(nt,mul(nt,zone,.90),mul(nt,sub(nt,.58,density),1.65)),.05),.40,.76)
cloud_edge=mul(nt,smooth(nt,zone,.12,.75),mul(nt,smooth(nt,density,.30,.47),sub(nt,1,smooth(nt,density,.47,.66))))
# Sky radiance has cool dense clouds, warm rim and high dynamic range in holes.
c=mix(nt,mul(nt,cloud_edge,.70),cloudshade,(.45,.34,.23,1))
c=mix(nt,opening,c,(10.0,8.1,5.8,1))
# White gold sun core peeks through the same cloud mask; restrict its extent.
halo=mathn(nt,'EXPONENT',mul(nt,add(nt,mul(nt,mul(nt,dx,dx),1/13),mul(nt,mul(nt,dz,dz),1/10)),-1))
sunrad=mul(nt,halo,mul(nt,smooth(nt,opening,.12,.76),22.))
if shot=='A1':
 # Moving cloud shadow darkens the bank, while the narrow slit remains hot.
 v=nt.nodes.new('ShaderNodeValue');v.outputs[0].default_value=1.
 d=v.outputs[0].driver_add('default_value');d.driver.expression='1.0-0.0038*(frame-1)'
 sunrad=mul(nt,sunrad,v.outputs[0])
c=mix(nt,1,c,mix(nt,1,(1,.91,.78,1),sunrad,'MULTIPLY'),'ADD')
''' +s[end:]
# Adjust sun slit position slightly inward to avoid the extreme left boundary.
s=s.replace("screen_at_y(f,.065,.87)","screen_at_y(f,.14,.85)")
# Make atmosphere and background darker except the far range, which is low contrast and cool.
s=s.replace("(.013,.012,.012) if shot=='A4' else (.008,.008,.009),(.045,.038,.032) if shot=='A4' else (.030,.027,.025),.035,2.3","(.005,.006,.007),(.019,.018,.017),.022,2.3")
s=s.replace("(.007,.009,.012),(.025,.022,.022),.035,3.5","(.004,.005,.007),(.015,.015,.016),.025,3.5")
s=s.replace("(.23,.20,.18,1);bg.inputs[1].default_value=.31","(.20,.21,.24,1);bg.inputs[1].default_value=.095")
s=s.replace("(.11,.13,.16),(.26,.27,.29),.48","(.12,.15,.20),(.18,.205,.25),.34")
s=s.replace("(.060,.067,.075),(.145,.149,.152),.39","(.020,.027,.038),(.065,.081,.105),.18")
s=s.replace("(.026,.028,.031),(.065,.061,.057),.21","(.009,.012,.016),(.035,.039,.046),.12")
s=s.replace("(.018,.020,.023),(.068,.061,.058),.16,1.1","(.007,.010,.014),(.028,.033,.040),.09,1.1")
s=s.replace("[(-8,16,7),(-3.5,27,9),(6.1,17,9),(12,24,8),(-15,35,11)]","[(-8,16,11),(-3.5,27,15),(6.1,17,14),(12,24,12),(-15,35,16),(-12,21,15),(2.5,31,12),(17,34,14)]")
s=s.replace("h=rng.uniform(.35,2.3)","h=rng.uniform(.28,2.8)")
# Additional broken lintels/stone blocks, same ground depth layers, no actor changes.
s=s.replace("mesh('broken wall silhouettes',verts,faces,ruin_mat)","""for x,y,h in [(-7.6,17.7,2.8),(5.9,18.2,2.0),(-13.2,25.4,3.3),(12.7,27.3,2.5)]:
 for k in range(4):
  fragment(x+k*.48,y,-.35,rng.uniform(.40,.62),.55,max(.35,h-.36*k),rng.uniform(-.2,.2))
 fragment(x+.36,y,h*.55,1.45,.47,.45,.18)
mesh('broken wall silhouettes',verts,faces,ruin_mat)""")
# Actual high backlight and very little frontal energy.
s=s.replace("sun('directional sun from upper left',(0.60,-.74,-.66),2.7,(1,.82,.60),.075)","sun('directional sun from upper left',(0.38,-.94,-.58),3.5,(1,.76,.47),.060)")
s=s.replace("area('large gold rim',(-4.8,3.4,6.4),(-.1,0,2.0),5100 if shot=='A1' else 5600,(1,.78,.48),2.5,4.2)","area('large gold rim',(-3.8,5.3,6.2),(-.1,0,2.4),6900 if shot=='A1' else 7600,(1,.72,.40),1.8,3.0)")
s=s.replace("area('high soft left edge',(-3.4,.6,5.6),(0,-.2,2.4),650,(1,.86,.68),3.0)","area('high soft left edge',(-2.8,2.9,6.0),(0,-.2,2.5),620,(1,.83,.56),2.0)")
s=s.replace("285 if shot=='A1' else 325,(1,.88,.76),4.8","46 if shot=='A1' else 48,(1,.87,.76),5.2")
s=s.replace("250,(.68,.76,.9),4.2","60,(.68,.76,.9),4.2")
s=s.replace(".012,(.70,.72,.77),.005",".009,(.65,.69,.76),.006")
s=s.replace(".014,(.79,.73,.65),.020",".007,(.72,.70,.68),.006")
# Replace all hard cone geometry with emission volumes. Each fire is a single
# bounded cloud of turbulent hot gas with feathered density and temperature.
a=s.index("# Real 3D emissive flame lobes")
b=s.index("def groundheight",a)
s=s[:a]+'''# Turbulent hot-gas volume: no triangles or visible surface material.
def flame_volume(cx,cy,z,h,r,j):
 center=(cx,cy,z+h*.43);dim=(r*3.1,r*2.8,h*1.65)
 x,y,zz=center;dx,dy,dz=[v*.5 for v in dim]
 vs=[(x+i*dx,y+k*dy,zz+l*dz) for i,k,l in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 mm,nt=mat('hot gas volume %d'%j);g,sp=geom(nt)
 # normalized height, taper width, moving/turbulent billow envelope
 t=mathn(nt,'DIVIDE',sub(nt,sp['Z'],z),h)
 wind=mul(nt,mul(nt,t,t),r*.38)
 px=sub(nt,sub(nt,sp['X'],cx),wind);py=sub(nt,sp['Y'],cy)
 width=add(nt,.25,mul(nt,sub(nt,1,smooth(nt,t,.18,1.10)),.75))
 rad=mathn(nt,'DIVIDE',add(nt,mul(nt,px,px),mul(nt,py,py)),mul(nt,mul(nt,width,width),r*r))
 radial=mathn(nt,'EXPONENT',mul(nt,rad,-2.15))
 height=mul(nt,smooth(nt,t,-.06,.10),sub(nt,1,smooth(nt,t,.43,1.07)))
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(4.0,4.0,4.8)),1.0,3.5,.66);n.noise_dimensions='4D';d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*0.17+%s'%(j*1.91)
 turbulence=smooth(nt,n.outputs['Fac'],.26,.71)
 fac=mul(nt,mul(nt,radial,height),mul(nt,turbulence,turbulence))
 # Emission in a volume closure, not an emissive surface. Use no named attrs.
 p=nt.nodes.new('ShaderNodeVolumePrincipled')
 for attr in ('Density Attribute','Color Attribute','Temperature Attribute'):
  if attr in p.inputs:p.inputs[attr].default_value=''
 p.inputs['Density'].default_value=0
 firecolor=ramp(nt,t,[(0,(1.0,.55,.17,1)),(.27,(1.0,.20,.025,1)),(.62,(1.0,.075,.006,1)),(1,(.42,.018,.001,1))])
 link(nt,firecolor,p.inputs['Emission Color'])
 link(nt,mul(nt,fac,24),p.inputs['Emission Strength'])
 oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,p.outputs[0],oo.inputs['Volume'])
 return mesh('soft turbulent fire %d'%j,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm)
''' + s[b:]
s=s.replace("for k in range(6):flame(x+rng.uniform(-.45,.45),y+rng.uniform(-.22,.22),z,rng.uniform(.27,.75),rng.uniform(.10,.23),j*6+k)","flame_volume(x,y,z,.85 if j==0 else .72,.46 if j==0 else .36,j)")
s=s.replace("l.energy=55","l.energy=26")
# More prominent dark smoke, with narrower lower stem and animated volume turbulence.
s=s.replace("(x+.55,y,z+3.6),(2.65,2.45,7.6),.85","(x+.55,y,z+3.6),(2.45,2.25,7.6),1.18")
s=s.replace("(x+.38,y,z+2.0),(2.2,2.1,4.4),.60","(x+.42,y,z+2.6),(2.15,2.1,5.8),1.12")
s=s.replace("gl.inputs['Threshold'].default_value=1.8;gl.inputs['Strength'].default_value=.53;gl.inputs['Size'].default_value=.8","gl.inputs['Threshold'].default_value=2.6;gl.inputs['Strength'].default_value=.30;gl.inputs['Size'].default_value=.66")
s=s.replace("s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='8'","s.eevee.volumetric_samples=48;s.eevee.volumetric_tile_size='4'")
s=s.replace('ENV14 | cloud break and ruined battlefield','ENV14 | R2 storm and ruined battlefield')
p.write_text(s)
