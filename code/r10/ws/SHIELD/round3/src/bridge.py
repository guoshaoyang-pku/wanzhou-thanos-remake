import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parents[1];src=O.parent.parent/'TITAN/round2/TITAN_rigged.blend'
names=json.loads(next(x.removeprefix('HIERARCHY_JSON ') for x in (O/'sword-probe.log').read_text().splitlines() if x.startswith('HIERARCHY_JSON ')))
bpy.ops.wm.read_factory_settings(use_empty=True)
c=bpy.data.collections.new('TITAN_live_actor');bpy.context.scene.collection.children.link(c)
with bpy.data.libraries.load(str(src),link=True) as (a,b):b.objects=list(names)
for o in b.objects:c.objects.link(o)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'titan_bridge.blend'))
print('BRIDGE',len(c.objects))
