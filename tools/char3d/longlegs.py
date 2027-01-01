"""Lengthen a character's legs: stretch everything below the hip line downwards by FACTOR, blending in just
below the hip so the coat hem and waist keep their shape. Usage: python3 longlegs.py in.glb out.glb HIP_Z FACTOR"""
import sys
import numpy as np
import bpy
inp, outp, HIP, K = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    p = co @ M[:3, :3].T + M[:3, 3]
    d = np.clip(HIP - p[:, 2], 0, None)                 # depth below the hip
    # stretch grows from 1 at the hip to K over the first 3 cm, so there is no crease
    t = np.clip(d / 0.03, 0, 1); ramp = t * t * (3 - 2 * t)
    # integrate the local stretch: displacement = (K-1) * (d - 0.03*(1 - ramp-ish)) approx
    extra = (K - 1) * np.where(d < 0.03, d * ramp * 0.5, d - 0.015)
    p[:, 2] -= extra
    co = p @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
bpy.ops.export_scene.gltf(filepath=outp, export_format='GLB')
print('ok')
