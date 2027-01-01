"""Read a BVH walk (CMU motion capture, free to use) and save world positions of the main joints per frame.
Usage: python3 extract_gait.py walk.bvh out.npz"""
import sys, numpy as np, bpy
bvh, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_anim.bvh(filepath=bvh, axis_forward='-Z', axis_up='Y', global_scale=1.0, rotate_mode='NATIVE')
arm = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
act = arm.animation_data.action; f0, f1 = map(int, act.frame_range)
J = ['Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase',
     'LowerBack', 'Spine', 'Spine1', 'Neck', 'Head', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand']
names = [b.name for b in arm.pose.bones]
J = [j for j in J if j in names]
P = np.zeros((f1 - f0 + 1, len(J), 3))
for fi, f in enumerate(range(f0, f1 + 1)):
    bpy.context.scene.frame_set(f)
    for k, j in enumerate(J):
        P[fi, k] = np.array(arm.matrix_world @ arm.pose.bones[j].head)
np.savez(out, P=P, J=np.array(J), fps=1.0 / bpy.context.scene.render.fps if False else 120.0)
print('frames', P.shape, 'joints', J)
