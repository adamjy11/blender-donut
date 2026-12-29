"""Render an additional angle in a disposable copy of the finished daylight scene."""
import bpy as b
from mathutils import Vector
from pathlib import Path
assert b.app.background and Path(b.data.filepath).name=='sunroom.blend'
s=b.context.scene
cam=s.camera
cam.location=(.28,-4.15,1.42)
d=Vector((.1,.76,1.23))-cam.location
cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
cam.data.dof.focus_distance=d.length;cam.data.lens=32;cam.data.shift_y=0
s.cycles.samples=224;s.cycles.adaptive_threshold=.014
s.render.resolution_percentage=75
s.render.filepath=str(Path(__file__).resolve().parents[1]/'sunroom-front.png')
b.ops.render.render(write_still=True)
