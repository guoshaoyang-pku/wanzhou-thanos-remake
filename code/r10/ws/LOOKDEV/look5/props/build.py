"""Build the two Look5 native scene revisions, using their frozen Look4 inputs."""
import bpy,os,sys
from pathlib import Path
tools=Path(__file__).resolve().parent
sys.path[:0]=[str(tools), str(tools.parents[3]/"src")]
import wanzhou_contact_dust
import wanzhou_paper_grip
scene=bpy.context.scene
tag=os.environ['TAG']
if tag=='SEG2':
    import wanzhou_waiting
    wanzhou_paper_grip.apply(scene)
    wanzhou_waiting.apply(scene)
wanzhou_contact_dust.apply(scene,tag)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.environ['SCENEOUT'])
