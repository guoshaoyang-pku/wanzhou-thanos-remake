"""SEG6 round4 look: start from round3 father asset (navy damask robe, cel skin, graded hair) and
 * bring back the source's broad diagonal sleeve stripes, softer than v5: light grey-violet, soft edges, over the navy damask;
 * moustache: upper-lip strands grow ~2.3x longer and hang down over the mouth so the beard covers the mouth opening.
Blender -b SEG6/round3/assets/father.blend --disable-autoexec --python-exit-code 1 --python fix_father_look_r4.py -- OUT.blend"""
import bpy, sys
from mathutils import Vector as V
D = bpy.data
OUT = sys.argv[sys.argv.index('--') + 1:][0]
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
# ------------------------------------------------------------- robe: soft diagonal sleeve stripes
m = D.materials['FATHER robe navy damask']; nt = m.node_tree; L = nt.links.new
p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
base = p.inputs['Base Color'].links[0].from_socket           # damask + piping result from round3
tc = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeTexCoord')
gs = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], gs.inputs[0])
gx = N(nt, 'ShaderNodeMath', operation='SUBTRACT'); gx.inputs[1].default_value = .5; L(gs.outputs['X'], gx.inputs[0])
gab = N(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(gx.outputs[0], gab.inputs[0])
# diagonal coordinate along the sleeve: |x| * 7 + z * 2.5  -> wide bands every ~1/7 of the half-width
d1 = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(gab.outputs[0], d1.inputs[0]); d1.inputs[1].default_value = 7.0
d2 = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(gs.outputs['Z'], d2.inputs[0]); d2.inputs[1].default_value = 2.5
L(d2.outputs[0], d1.inputs[2])
fr = N(nt, 'ShaderNodeMath', operation='FRACT'); L(d1.outputs[0], fr.inputs[0])
# soft band: 0.10..0.46 on, with ~0.06 soft edges
tri = N(nt, 'ShaderNodeMath', operation='PINGPONG'); tri.inputs[1].default_value = .5; L(fr.outputs[0], tri.inputs[0])   # 0..0.5..0
band = N(nt, 'ShaderNodeMapRange'); band.interpolation_type = 'SMOOTHSTEP'
band.inputs['From Min'].default_value = .16; band.inputs['From Max'].default_value = .24; L(tri.outputs[0], band.inputs['Value'])
arm = N(nt, 'ShaderNodeMapRange'); arm.interpolation_type = 'SMOOTHSTEP'
arm.inputs['From Min'].default_value = .20; arm.inputs['From Max'].default_value = .25; L(gab.outputs[0], arm.inputs['Value'])   # sleeves only
fac = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(band.outputs[0], fac.inputs[0]); L(arm.outputs[0], fac.inputs[1])
fac2 = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(fac.outputs[0], fac2.inputs[0]); fac2.inputs[1].default_value = .85
# stripe colour keeps the fabric motif: light grey-violet * (0.8 + motif)
sc = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='OVERLAY'); sc.inputs['Factor'].default_value = .35
sc.inputs[6].default_value = (.30, .28, .40, 1); L(base, sc.inputs[7])
mix = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(fac2.outputs[0], mix.inputs['Factor']); L(base, mix.inputs[6]); L(sc.outputs[2], mix.inputs[7])
L(mix.outputs[2], p.inputs['Base Color'])
m.name = 'FATHER robe navy damask striped'
# ------------------------------------------------------------- moustache over the mouth
rig = next(o for o in D.objects if o.type == 'ARMATURE')
Mr = rig.matrix_world
def bw(n): return Mr @ rig.data.bones[n].head_local
eyeR, eyeL = bw('R_eye_89_110'), bw('L_eye_92_113'); eyez = (eyeR.z + eyeL.z) / 2; eyey = (eyeR.y + eyeL.y) / 2; cx = (eyeR.x + eyeL.x) / 2
bo = D.objects['FATHER.hair.beard']; me = bo.data
attr = me.attributes.get('moustache') or me.attributes.new('moustache', 'FLOAT', 'POINT')
mw = bo.matrix_world; n = 0
def ss(a, b, x):
    t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
for v in me.vertices:
    q = mw @ v.co
    w = (1 - ss(.045, .075, abs(q.x - cx))) * ss(eyez - .16, eyez - .14, q.z) * (1 - ss(eyez - .10, eyez - .08, q.z)) * (1 - ss(eyey + .0, eyey + .04, q.y))
    attr.data[v.index].value = w; n += w > .5
g = [md for md in bo.modifiers if md.type == 'NODES'][0].node_group
Ns = g.nodes; L = g.links.new
inst = next(x for x in Ns if x.bl_idname == 'GeometryNodeInstanceOnPoints')
sc_src = inst.inputs['Scale'].links[0].from_socket
na = Ns.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = 'moustache'
ma = Ns.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; L(na.outputs['Attribute'], ma.inputs[0]); ma.inputs[1].default_value = 1.3; ma.inputs[2].default_value = 1.0
mu = Ns.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(sc_src, mu.inputs[0]); L(ma.outputs[0], mu.inputs[1])
L(mu.outputs[0], inst.inputs['Scale'])
print('MOUSTACHE verts', n, 'of', len(me.vertices))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)
print('FIX1_FATHER_R4_DONE')
