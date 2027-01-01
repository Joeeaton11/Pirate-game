"""Lengthen a character's legs by stretching only the trousers (between the boot tops and the hip line);
the boots keep their shape and just move down. A smooth ramp at both ends avoids creases.
Usage: python3 longlegs.py in.glb out.glb HIP_Z BOOT_TOP_Z FACTOR"""
import sys
import numpy as np
import bpy
inp, outp, HIP, BOOT, K = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
R = 0.015  # ramp width at each end
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    p = co @ M[:3, :3].T + M[:3, 3]
    # local stretch factor s(z): 1 above the hip and below the boot tops, K in between (smoothly); integrate downwards
    zs = np.linspace(HIP + 0.02, p[:, 2].min() - 0.01, 4000)
    def sm(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
    f = 1 + (K - 1) * sm((HIP - zs) / R) * sm((zs - BOOT) / R)
    dz = np.diff(zs, prepend=zs[0])
    depth_new = np.cumsum(-dz * f)                 # new depth below HIP+0.02 for each sample
    depth_old = (HIP + 0.02) - zs
    disp = depth_new - depth_old                   # how far each height moves down
    below = p[:, 2] < HIP + 0.02
    p[below, 2] -= np.interp(-p[below, 2], -zs, disp)
    co = p @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
bpy.ops.export_scene.gltf(filepath=outp, export_format='GLB')
print('ok')
