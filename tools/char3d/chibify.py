"""Make a character more chibi: scale everything above the neck (head + hat) about the neck point, blending smoothly
across the neck so there is no seam. Usage: python3 chibify.py in.glb out.glb NECK_Z SCALE"""
import sys
import numpy as np
import bpy
inp, outp, NECK, S = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    p = co @ M[:3, :3].T + M[:3, 3]
    head = p[p[:, 2] > NECK + 0.05]
    piv = np.array([np.median(head[:, 0]), np.median(head[:, 1]), NECK])
    t = np.clip((p[:, 2] - (NECK - 0.03)) / 0.06, 0, 1); w = t * t * (3 - 2 * t)
    p = p + (w * (S - 1))[:, None] * (p - piv)
    co = p @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
bpy.ops.export_scene.gltf(filepath=outp, export_format='GLB')
print('ok')
