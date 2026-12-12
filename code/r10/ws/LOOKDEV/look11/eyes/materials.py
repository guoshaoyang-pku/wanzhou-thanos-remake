import bpy,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'/data/r10render/look3/look6-4k60/config')
import wanzhou_sun
s=bpy.context.scene;wanzhou_sun.apply(s)
def value(val):
 try:return list(val)
 except TypeError:return str(val)
def desc(node):
 return {k.name:(k.links[0].from_node.name+':'+k.links[0].from_socket.name if k.is_linked else value(k.default_value)) for k in node.inputs if hasattr(k,'default_value')}
d={}
for n in ['目影.001','目光2.001','目光.001','目.001']:
 m=bpy.data.materials[n];nt=m.node_tree;t=nt.nodes.get('mmd_base_tex')
 d[n]={'diffuse':list(m.diffuse_color),'custom':dict((str(k),str(v)) for k,v in m.items()),
       'nodes':{node.name:desc(node) for node in nt.nodes if node.type not in ['TEX_IMAGE','OUTPUT_MATERIAL']},
       'img_packed':hashlib.sha256(t.image.packed_file.data).hexdigest() if t and t.image.packed_file else None}
(Path(__file__).parent/'details.json').write_text(json.dumps(d,indent=1,ensure_ascii=False))
