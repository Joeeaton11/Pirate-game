// Hydraulic (droplet) erosion on a float height grid. Rain droplets run downhill, pick up sediment where
// they speed up and drop it where they slow down, carving gullies and leaving fans at the foot of slopes.
// erode in.f32 W H cell ndrops seed out.f32
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static uint32_t rs;
static float rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return (rs & 0xffffff) / 16777216.f; }

int main(int argc, char **argv) {
  if (argc < 8) return 1;
  int W = atoi(argv[2]), H = atoi(argv[3]); float cell = atof(argv[4]); int nd = atoi(argv[5]); rs = atoi(argv[6]) * 2654435761u + 1;
  float *h = malloc(sizeof(float) * W * H); FILE *f = fopen(argv[1], "rb"); if (fread(h, 4, W * H, f) != (size_t)(W * H)) return 1; fclose(f);
  for (int i = 0; i < W * H; i++) h[i] /= cell;          // work in cell units
  const float inertia = 0.06f, cap = 5.f, mins = 0.01f, dep = 0.25f, ero = 0.35f, evap = 0.015f, grav = 4.f;
  const int R = 2, steps = 70;
  for (int d = 0; d < nd; d++) {
    float x = rnd() * (W - 2), y = rnd() * (H - 2), dx = 0, dy = 0, sp = 1, water = 1, sed = 0;
    for (int s = 0; s < steps; s++) {
      int ix = (int)x, iy = (int)y; float fx = x - ix, fy = y - iy; int i = iy * W + ix;
      float a = h[i], b = h[i + 1], c = h[i + W], e = h[i + W + 1];
      float gx = (b - a) * (1 - fy) + (e - c) * fy, gy = (c - a) * (1 - fx) + (e - b) * fx;
      float hh = a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + e * fx * fy;
      dx = dx * inertia - gx * (1 - inertia); dy = dy * inertia - gy * (1 - inertia);
      float l = sqrtf(dx * dx + dy * dy); if (l < 1e-6f) break; dx /= l; dy /= l;
      float nx = x + dx, ny = y + dy;
      if (nx < 1 || ny < 1 || nx >= W - 2 || ny >= H - 2) break;
      int jx = (int)nx, jy = (int)ny; float gfx = nx - jx, gfy = ny - jy; int j = jy * W + jx;
      float nh = h[j] * (1 - gfx) * (1 - gfy) + h[j + 1] * gfx * (1 - gfy) + h[j + W] * (1 - gfx) * gfy + h[j + W + 1] * gfx * gfy;
      float dh = nh - hh;
      float c2 = fmaxf(-dh * sp * water * cap, mins);
      if (sed > c2 || dh > 0) { // deposit
        float amt = dh > 0 ? fminf(dh, sed) : (sed - c2) * dep; sed -= amt;
        h[i] += amt * (1 - fx) * (1 - fy); h[i + 1] += amt * fx * (1 - fy); h[i + W] += amt * (1 - fx) * fy; h[i + W + 1] += amt * fx * fy;
      } else {                  // erode within a small radius
        float amt = fminf((c2 - sed) * ero, -dh), wsum = 0;
        for (int oy = -R; oy <= R; oy++) for (int ox = -R; ox <= R; ox++) { float w = fmaxf(0, R - sqrtf(ox * ox + oy * oy)); wsum += w; }
        for (int oy = -R; oy <= R; oy++) for (int ox = -R; ox <= R; ox++) {
          int px = ix + ox, py = iy + oy; if (px < 0 || py < 0 || px >= W || py >= H) continue;
          float w = fmaxf(0, R - sqrtf(ox * ox + oy * oy)) / wsum; h[py * W + px] -= amt * w; }
        sed += amt;
      }
      sp = sqrtf(fmaxf(0, sp * sp + dh * grav * -1)); water *= 1 - evap; x = nx; y = ny;
    }
  }
  for (int i = 0; i < W * H; i++) h[i] *= cell;
  f = fopen(argv[7], "wb"); fwrite(h, 4, W * H, f); fclose(f);
  return 0;
}
