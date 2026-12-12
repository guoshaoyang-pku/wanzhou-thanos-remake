import bpy,sys,json,hashlib
from pathlib import Path
s=bpy.context.scene
def val(x):
 try:return list(x) if not isinstance(x,(str,int,float,bool)) else x
 except:return str(x)
frames=(487,563,588,665,666,667,668,669,670,671,672,675,679,680,681,702,706,707,729)
def snap():
 nt=s.node_tree
 return {'nodes':[(n.name,n.bl_idname,[(i.identifier,val(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]) for n in sorted(nt.nodes,key=lambda n:n.name)],'links':sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)}
res=[]
for f in frames:
 s.frame_set(f);bpy.context.view_layer.update();res.append((f,snap()))
raw=json.dumps(res,sort_keys=True,ensure_ascii=False)
print('COMPOSITOR_HASH',hashlib.sha256(raw.encode()).hexdigest())
