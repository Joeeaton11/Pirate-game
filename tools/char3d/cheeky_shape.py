"""Cheeky proportions pass (free, no re-generation): shorter legs (feet kept rigid) and a bigger head, so the
3D model matches the chibi in-game Cheeky. Usage: python3 cheeky_shape.py in.glb out.glb [LEG_K] [HEAD_S]"""
import sys, numpy as np, bpy
inp, outp = sys.argv[1], sys.argv[2]
LEG_K = float(sys.argv[3]) if len(sys.argv) > 3 else 0.75
HEAD_S = float(sys.argv[4]) if len(sys.argv) > 4 else 1.3
CROTCH, ANKLE, NECK = -0.17, -0.42, 0.14
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
m = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = m; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = np.empty(len(m.data.vertices) * 3); m.data.vertices.foreach_get('co', co); p = co.reshape(-1, 3)
z = p[:, 2].copy()
# legs: squash between ankle and crotch, feet move up rigidly
zl = np.where(z < CROTCH, CROTCH + (np.maximum(z, ANKLE) - CROTCH) * LEG_K + np.minimum(z - ANKLE, 0), z)
p[:, 2] = zl
# head: scale about the neck, blended across it
head = p[p[:, 2] > NECK + 0.05]
piv = np.array([np.median(head[:, 0]), np.median(head[:, 1]), NECK])
t = np.clip((p[:, 2] - (NECK - 0.03)) / 0.06, 0, 1); w = t * t * (3 - 2 * t)
p = p + (w * (HEAD_S - 1))[:, None] * (p - piv)
m.data.vertices.foreach_set('co', p.ravel()); m.data.update()
bpy.ops.export_scene.gltf(filepath=outp, export_format='GLB')
print('ok', p.min(0).round(3), p.max(0).round(3))
