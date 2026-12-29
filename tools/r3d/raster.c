// Tiny offline 3D renderer for the "build in 3D, show as 2D" test.
// Camera: the game's oblique top-down view. Screen x = x, screen y = y - z (y points south/toward the
// viewer, z is up). Depth (nearer = larger) = y + z. Sun from the upper left (north-west, high).
// Input (binary): int ntri; then per triangle: 3 x (pos xyz, normal xyz, uv) floats, int material, int part.
// Output: out.rgba (W*H*4 bytes, straight alpha), out.id (W*H uint32 part*8+facing), out.hdr (W H x0 y0 S).
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static float PA = 0.5f, PB = 0.866f; static int UNLIT = 0;
static int AW = 0, AH = 0; static float AOX, AOY, APPU; static uint8_t *ALB = 0;
static float h2(int x, int y);
static int NT = 0, TW[8], TH[8]; static float TP[8]; static uint8_t *TX[8];
static void texs(int k, float u, float v, float *c) { // mirrored-repeat texture lookup, u,v in world units
  int w = TW[k], h = TH[k]; int x = (int)floorf(u * TP[k]), y = (int)floorf(v * TP[k]);
  x %= 2 * w; if (x < 0) x += 2 * w; if (x >= w) x = 2 * w - 1 - x;
  y %= 2 * h; if (y < 0) y += 2 * h; if (y >= h) y = 2 * h - 1 - y;
  uint8_t *p = TX[k] + 3 * (y * w + x); c[0] = p[0] / 255.f; c[1] = p[1] / 255.f; c[2] = p[2] / 255.f;
}
static void vor(float x, float y, float *f1, float *f2, int *cid, float *dx, float *dy) {
  int ix = (int)floorf(x), iy = (int)floorf(y); *f1 = *f2 = 9;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    int cx = ix + i, cy = iy + j; float px = cx + 0.15f + 0.7f * h2(cx, cy), py = cy + 0.15f + 0.7f * h2(cy * 7 + 3, cx * 13 + 1);
    float d = sqrtf((px - x) * (px - x) + (py - y) * (py - y));
    if (d < *f1) { *f2 = *f1; *f1 = d; *cid = cx * 92837 + cy * 1231; *dx = x - px; *dy = y - py; } else if (d < *f2) *f2 = d;
  }
}

typedef struct { float p[3], n[3], uv[2]; } V;
typedef struct { V v[3]; int mat, part; } T;

static float fr(float x) { return x - floorf(x); }
static float h2(int x, int y) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }
static float vnoise(float x, float y) {
  int ix = (int)floorf(x), iy = (int)floorf(y); float fx = x - ix, fy = y - iy;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
  float a = h2(ix, iy), b = h2(ix + 1, iy), c = h2(ix, iy + 1), d = h2(ix + 1, iy + 1);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
static float fbm(float x, float y) { return 0.55f * vnoise(x, y) + 0.3f * vnoise(x * 2.1f, y * 2.1f) + 0.15f * vnoise(x * 4.3f, y * 4.3f); }

// base colour for a material at uv (world units); returns alpha (0 = cut away)
static int shade_mat(int m, float u, float v, float *c) {
  float n = fbm(u * 0.9f, v * 0.9f);
  switch (m) {
  case 0: { // lime plaster, warm cream; patchy weathering, vertical rain streaks, damp near the ground
    float st = fbm(u * 0.45f + 7, v * 0.3f); st = st > 0.56f ? (st - 0.56f) * 1.0f : 0;
    float streak = fbm(u * 2.2f, v * 0.18f + 11); streak = streak > 0.62f ? (streak - 0.62f) * 0.9f : 0;
    float damp = fmaxf(0, (v + 3.2f) * 0.12f); // v = -z: last few units above the ground
    float g = fbm(u * 2.5f, v * 2.5f) * 0.06f;
    float d = st + streak + g;
    c[0] = 1.02f - d - damp * 0.5f; c[1] = 0.95f - d * 1.1f - damp * 0.35f; c[2] = 0.78f - d * 1.35f - damp * 0.45f; break; }
  case 1: c[0] = 0.36f + 0.05f * n; c[1] = 0.22f + 0.03f * n; c[2] = 0.13f; break; // timber beams
  case 2: { // barrel clay tiles: channels run down the slope (v), side by side in u; overlap steps along v
    float cu = u / 1.0f, ch = floorf(cu), s = fr(cu);
    float row = floorf(v / 1.3f + 0.5f * fmodf(ch, 2.f)), t = fr(v / 1.3f + 0.5f * fmodf(ch, 2.f));
    float k = h2((int)ch, (int)row) * 0.22f - 0.05f;
    if (h2((int)ch * 7 + 1, (int)row * 3) > 0.93f) k -= 0.12f;        // odd replacement tiles, brighter
    else if (h2((int)ch * 5 + 2, (int)row * 11) > 0.94f) k += 0.14f; // old dark tiles
    float bulge = 0.62f + 0.55f * sinf(3.14159f * s);         // round tile: lit crown, dark gutters
    float lip = t > 0.78f ? 0.5f : (t < 0.14f ? 1.2f : 1.f); // shadow under each overlap
    c[0] = (0.6f - k) * bulge * lip; c[1] = (0.265f - k * 0.45f) * bulge * lip; c[2] = (0.2f - k * 0.3f) * bulge * lip;
    { float l = (c[0] + c[1] + c[2]) / 3; for (int q = 0; q < 3; q++) c[q] = c[q] * 0.8f + l * 0.2f; c[0] *= 0.95f; }
    if (getenv("R3D_ROOF")) { float rr, rg, rb; if (sscanf(getenv("R3D_ROOF"), "%f,%f,%f", &rr, &rg, &rb) == 3) { c[0] *= rr; c[1] *= rg; c[2] *= rb; } }
    float mo = fbm(u * 0.5f + 3, v * 0.5f); if (mo > 0.6f) { float a = fminf(1, (mo - 0.6f) * 5); c[0] = c[0] * (1 - 0.35f * a) + 0.05f * a; c[1] = c[1] * (1 - 0.35f * a) + 0.12f * a; c[2] *= 1 - 0.4f * a; } // moss
    break; }
  case 3: { // window glass: dark teal with a pale glint in the top-left of each pane
    c[0] = 0.13f; c[1] = 0.2f; c[2] = 0.26f;
    if (fr(u) < 0.35f && fr(v) < 0.3f) { c[0] = 0.45f; c[1] = 0.6f; c[2] = 0.66f; }
    break; }
  case 4: { // shutters: vertical planks
    float s = fr(u / 0.45f); float k = s < 0.15f ? 0.7f : 1.f;
    c[0] = (0.42f + 0.05f * n) * k; c[1] = (0.27f + 0.03f * n) * k; c[2] = 0.17f * k; break; }
  case 5: { // door planks
    float s = fr(u / 0.6f); float k = s < 0.12f ? 0.68f : 1.f;
    c[0] = (0.47f + 0.05f * n) * k; c[1] = (0.31f + 0.03f * n) * k; c[2] = 0.19f * k; break; }
  case 6: { // stone footing: coursed blocks
    float row = floorf(v / 0.8f), s = fr(u / 1.4f + 0.5f * fmodf(row, 2.f)), t = fr(v / 0.8f);
    float k = 0.55f + 0.12f * h2((int)floorf(u / 1.4f + 0.5f * fmodf(row, 2.f)), (int)row);
    if (s < 0.07f || t < 0.12f) k *= 0.65f;
    c[0] = k; c[1] = k * 0.97f; c[2] = k * 0.92f; break; }
  case 7: { // awning: red and cream stripes
    int st = ((int)floorf(u / 1.0f)) & 1; float sh = 1.f - 0.25f * fr(v);
    if (st) { c[0] = 0.78f * sh; c[1] = 0.14f * sh; c[2] = 0.12f * sh; } else { c[0] = 0.95f * sh; c[1] = 0.9f * sh; c[2] = 0.8f * sh; }
    break; }
  case 8: { // palm trunk: warm grey-brown with ring scars
    float t = fr(v / 0.8f); float k = t < 0.3f ? 0.7f : 1.f;
    c[0] = (0.66f + 0.06f * n) * k; c[1] = (0.52f + 0.05f * n) * k; c[2] = (0.36f + 0.03f * n) * k; break; }
  case 9: { // palm frond: u = across (-1..1), v = along 0..1. Leaflets cut out.
    float w = sinf(3.14159f * fminf(v * 1.1f, 1.f)) * 0.95f + 0.08f;
    float au = fabsf(u);
    if (au > w) return 0;
    float lf = fr(v * 11.f - au * 1.4f);
    if (au > 0.18f && lf > 0.78f) return 0;
    float g = 0.8f + 0.35f * (1.f - au) * (lf < 0.4f ? 1.f : 0.6f);
    c[0] = (0.16f + 0.2f * v * v) * g; c[1] = (0.46f + 0.12f * (1 - au)) * g; c[2] = (0.1f + 0.04f * v) * g;
    if (au < 0.1f) { c[0] = 0.5f; c[1] = 0.55f; c[2] = 0.22f; }
    if (getenv("R3D_FERN")) { c[0] = c[0] * 1.5f + 0.05f; c[1] = c[1] * 1.18f + 0.04f; } // ferns: brighter yellow-green so they read on grass
    break; }
  case 10: c[0] = 0.5f; c[1] = 0.46f; c[2] = 0.42f; break; // chimney / sill stone
  case 11: c[0] = 0.62f; c[1] = 0.45f; c[2] = 0.18f; break; // coconuts
  case 12: { float s = fr(v / 0.5f); float k = s < 0.14f ? 0.62f : 1.f; c[0] = (0.6f + 0.06f * n) * k; c[1] = (0.43f + 0.04f * n) * k; c[2] = 0.26f * k; break; }
  case 13: { float h = h2((int)floorf(u * 3), (int)floorf(v * 3)); if (h > 0.55f) { if (h > 0.8f) { c[0] = 0.92f; c[1] = 0.3f; c[2] = 0.35f; } else { c[0] = 0.98f; c[1] = 0.85f; c[2] = 0.3f; } } else { c[0] = 0.2f; c[1] = 0.45f; c[2] = 0.15f; } break; }
  case 14: c[0] = 0.25f; c[1] = 0.33f; c[2] = 0.36f; break; // iron
  case 30: { // painted ground albedo, looked up by world x,y (u,v)
    int ax = (int)floorf((u - AOX) * APPU), ay = (int)floorf((v - AOY) * APPU);
    if (!ALB || ax < 0 || ay < 0 || ax >= AW || ay >= AH) { c[0] = 1; c[1] = 0; c[2] = 1; break; }
    uint8_t *a = ALB + 3 * (ay * AW + ax); c[0] = a[0] / 255.f; c[1] = a[1] / 255.f; c[2] = a[2] / 255.f; break; }
  case 31: { // cliff rock: Voronoi fractured chunks in (x + y, height) so faces never stretch (triplanar-style)
    float f1, f2, dx, dy; int id; vor(u * 0.55f, v * 0.75f, &f1, &f2, &id, &dx, &dy);
    float k = 0.3f + 0.14f * h2(id, 7);
    float hl = -(dx + dy) * 0.6f; k *= 1.f + hl;            // lit upper-left of each chunk
    if (f2 - f1 < 0.09f) k *= 0.45f;                        // cracks
    c[0] = k * 0.95f; c[1] = k * 0.93f; c[2] = k * 0.98f;
    { float sb = fr(v / 1.35f + 0.25f * fbm(u * 0.15f, 3.f)); int layer = (int)floorf(v / 1.35f + 0.25f * fbm(u * 0.15f, 3.f));   // strata
      float lt = 0.9f + 0.2f * h2(layer, 91); c[0] *= lt; c[1] *= lt; c[2] *= lt * (0.97f + 0.06f * h2(layer, 92));
      if (sb < 0.1f) { c[0] *= 0.55f; c[1] *= 0.55f; c[2] *= 0.6f; } else if (sb < 0.2f) { c[0] *= 1.12f; c[1] *= 1.12f; c[2] *= 1.1f; } }
    if (fbm(u * 0.4f, v * 0.4f) > 0.66f) { c[0] *= 0.8f; c[1] *= 1.05f; c[2] *= 0.7f; } // moss
    break; }
  case 32: { // waterfall: falling sheets - pale foam streaks over blue-green water, darker gaps, bright lip
    float st = fbm(u * 2.6f, v * 0.22f + 4.f), st2 = fbm(u * 6.f, v * 0.5f);
    float k = 0.55f + 0.5f * st;
    c[0] = 0.55f * k; c[1] = 0.85f * k; c[2] = 0.9f * k;
    if (st > 0.55f) { c[0] = 0.85f; c[1] = 0.95f; c[2] = 0.97f; }
    if (st2 > 0.72f) { c[0] = 0.98f; c[1] = 1.0f; c[2] = 1.0f; }
    if (st < 0.38f) { c[0] = 0.12f; c[1] = 0.45f; c[2] = 0.55f; }
    break; }
  case 33: { // cobbles: Voronoi stones in (x, y + height)
    float f1, f2, dx, dy; int id; vor(u * 1.1f, v * 1.4f, &f1, &f2, &id, &dx, &dy);
    float k = 0.55f + 0.12f * h2(id, 3); k *= 1.f - (dx + dy) * 0.35f;
    if (f2 - f1 < 0.12f) k *= 0.55f;
    c[0] = k * 1.0f; c[1] = k * 0.95f; c[2] = k * 0.86f; break; }
  case 34: return shade_mat(30, u, v, c);
  case 23: { float r = sqrtf(u * u + v * v); float ring = fr(r * 2.2f); float k = ring < 0.25f ? 0.75f : 1.f; if (r > 0.82f) k = 0.55f;
    c[0] = 0.78f * k; c[1] = 0.6f * k; c[2] = 0.38f * k; break; } // log end grain
  case 25: c[0] = 1.25f; c[1] = 1.0f; c[2] = 0.55f; break;          // lantern glow (bright, survives shading)
  case 26: { float row = fr(u / 0.8f); int cell = (int)floorf(v / 0.7f);  // vegetable bed: soil rows with plants
    if (row < 0.45f && h2((int)floorf(u / 0.8f), cell) > 0.2f) { float g = 0.8f + 0.3f * h2(cell, 3); c[0] = 0.25f * g; c[1] = 0.55f * g; c[2] = 0.18f * g; }
    else { c[0] = 0.38f; c[1] = 0.26f; c[2] = 0.17f; } break; }
  case 20: { shade_mat(4, u, v, c); float l = (c[0] + c[1] + c[2]) / 3; c[0] = l * 0.55f; c[1] = l * 0.95f; c[2] = l * 1.45f; break; } // blue-painted shutters
  case 21: { shade_mat(5, u, v, c); float l = (c[0] + c[1] + c[2]) / 3; c[0] = l * 0.6f; c[1] = l * 1.35f; c[2] = l * 0.8f; break; }  // green door
  case 22: { shade_mat(0, u, v, c); c[0] *= 0.98f; c[1] *= 0.9f; c[2] *= 0.8f; break; } // ochre-washed plaster
  case 35: { float row = floorf(v / 0.75f), t = fr(v / 0.75f), sx = fr(u / 1.5f + 0.5f * fmodf(row, 2.f));
    float k = 0.55f + 0.14f * h2((int)floorf(u / 1.5f + 0.5f * fmodf(row, 2.f)), (int)row);
    if (t < 0.14f || sx < 0.06f) k *= 0.5f; else if (t < 0.3f) k *= 1.12f;
    c[0] = k * 0.98f; c[1] = k * 0.94f; c[2] = k * 0.86f; break; }
  case 17: { float fu = fr(u / 1.0f) * 2 - 1; if (v > 0.55f + 0.45f * sqrtf(fmaxf(0, 1 - fu * fu))) return 0;
    return shade_mat(7, u, 0.2f, c); } // albedo ground on stair risers (darkened later)
  case 18: case 27: case 28: case 29: return shade_mat(15, u, v, c);
  case 15: { // leaf clumps: alpha-masked leaves, light tops, dark undersides
    float f = fbm(u * 2.2f, v * 2.2f);
    if (f < 0.12f) return 0;
    float k = 0.8f + 0.5f * (f - 0.3f);
    c[0] = 0.2f * k; c[1] = 0.48f * k; c[2] = 0.13f * k; break; }
  case 16: { float s = fbm(u * 1.5f, v * 6.f); c[0] = 0.52f + 0.12f * s; c[1] = 0.35f + 0.07f * s; c[2] = 0.21f; break; } // bark
  default:
    if (m >= 40 && m < 40 + NT) { texs(m - 40, u, v, c); { float gk = m == 40 ? 1.36f : 1.22f; c[0] *= gk; c[1] *= gk; c[2] *= gk * 0.97f; } break; }
    c[0] = c[1] = c[2] = 1; }
  return 1;
}

int main(int argc, char **argv) {
  if (argc < 4) { fprintf(stderr, "raster in.bin S outprefix\n"); return 1; }
  FILE *f = fopen(argv[1], "rb"); int nt; if (fread(&nt, 4, 1, f) != 1) return 1;
  T *t = malloc(sizeof(T) * nt);
  for (int i = 0; i < nt; i++) { if (fread(t[i].v, sizeof(V), 3, f) != 3 || fread(&t[i].mat, 4, 2, f) != 2) return 1; }
  fclose(f);
  float S = atof(argv[2]);
  { char *e = getenv("R3D_TEX"); if (e) { char buf[4096]; strncpy(buf, e, sizeof buf - 1); buf[sizeof buf - 1] = 0;
      for (char *tok = strtok(buf, ","); tok && NT < 8; tok = strtok(0, ",")) { char fn2[512]; float ppu = 6;
        char *colon = strrchr(tok, ':'); if (colon) { *colon = 0; ppu = atof(colon + 1); }
        snprintf(fn2, sizeof fn2, "%s.hdr", tok); FILE *g = fopen(fn2, "r"); if (!g) return 2;
        if (fscanf(g, "%d %d", &TW[NT], &TH[NT]) != 2) return 2; fclose(g);
        snprintf(fn2, sizeof fn2, "%s.rgb", tok); g = fopen(fn2, "rb"); TX[NT] = malloc(TW[NT] * TH[NT] * 3);
        if (fread(TX[NT], 3, TW[NT] * TH[NT], g) != (size_t)(TW[NT] * TH[NT])) return 2; fclose(g); TP[NT] = ppu; NT++; } } }
  UNLIT = getenv("R3D_UNLIT") != 0;
  if (getenv("R3D_PA")) PA = atof(getenv("R3D_PA")); if (getenv("R3D_PB")) PB = atof(getenv("R3D_PB"));
  if (argc > 4) { char fn2[512]; snprintf(fn2, sizeof fn2, "%s.hdr", argv[4]); FILE *g = fopen(fn2, "r");
    if (fscanf(g, "%d %d %f %f %f", &AW, &AH, &AOX, &AOY, &APPU) != 5) return 1; fclose(g);
    snprintf(fn2, sizeof fn2, "%s.rgb", argv[4]); g = fopen(fn2, "rb"); ALB = malloc(AW * AH * 3); if (fread(ALB, 3, AW * AH, g) != (size_t)(AW * AH)) return 1; fclose(g); }
  // screen bounds
  float x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (int i = 0; i < nt; i++) for (int k = 0; k < 3; k++) {
    float *p = t[i].v[k].p, sx = p[0], sy = PA * p[1] - PB * p[2];
    if (sx < x0) x0 = sx; if (sx > x1) x1 = sx; if (sy < y0) y0 = sy; if (sy > y1) y1 = sy;
  }
  x0 -= 0.5f; y0 -= 0.5f; x1 += 0.5f; y1 += 0.5f;
  int W = (int)ceilf((x1 - x0) * S), H = (int)ceilf((y1 - y0) * S);
  // sun
  float L[3] = {-0.6f, 0.3f, 0.75f}; float ll = sqrtf(L[0] * L[0] + L[1] * L[1] + L[2] * L[2]); for (int k = 0; k < 3; k++) L[k] /= ll;
  float e1[3] = {L[1], -L[0], 0}; float l1 = sqrtf(e1[0] * e1[0] + e1[1] * e1[1]); e1[0] /= l1; e1[1] /= l1;
  float e2[3] = {L[1] * e1[2] - L[2] * e1[1], L[2] * e1[0] - L[0] * e1[2], L[0] * e1[1] - L[1] * e1[0]};
  // shadow map
  float SS = S * 0.75f; float u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9;
  for (int i = 0; i < nt; i++) for (int k = 0; k < 3; k++) {
    float *p = t[i].v[k].p; float a = p[0] * e1[0] + p[1] * e1[1] + p[2] * e1[2], b = p[0] * e2[0] + p[1] * e2[1] + p[2] * e2[2];
    if (a < u0) u0 = a; if (a > u1) u1 = a; if (b < v0) v0 = b; if (b > v1) v1 = b;
  }
  u0 -= 1; v0 -= 1; int SW = (int)((u1 - u0 + 2) * SS), SH = (int)((v1 - v0 + 2) * SS);
  float *sm = malloc(sizeof(float) * SW * SH); for (int i = 0; i < SW * SH; i++) sm[i] = -1e9f;
  for (int i = 0; i < nt; i++) {
    float X[3], Y[3], D[3], U[3], VV[3];
    for (int k = 0; k < 3; k++) { float *p = t[i].v[k].p;
      X[k] = (p[0] * e1[0] + p[1] * e1[1] + p[2] * e1[2] - u0) * SS; Y[k] = (p[0] * e2[0] + p[1] * e2[1] + p[2] * e2[2] - v0) * SS;
      D[k] = p[0] * L[0] + p[1] * L[1] + p[2] * L[2]; U[k] = t[i].v[k].uv[0]; VV[k] = t[i].v[k].uv[1]; }
    float ar = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (fabsf(ar) < 1e-6f) continue;
    int bx0 = fmaxf(0, floorf(fminf(X[0], fminf(X[1], X[2])))), bx1 = fminf(SW - 1, ceilf(fmaxf(X[0], fmaxf(X[1], X[2]))));
    int by0 = fmaxf(0, floorf(fminf(Y[0], fminf(Y[1], Y[2])))), by1 = fminf(SH - 1, ceilf(fmaxf(Y[0], fmaxf(Y[1], Y[2]))));
    for (int y = by0; y <= by1; y++) for (int x = bx0; x <= bx1; x++) {
      float px = x + 0.5f, py = y + 0.5f;
      float w0 = ((X[1] - px) * (Y[2] - py) - (X[2] - px) * (Y[1] - py)) / ar, w1 = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / ar, w2 = 1 - w0 - w1;
      if (w0 < 0 || w1 < 0 || w2 < 0) continue;
      if (t[i].mat == 9 || t[i].mat == 15 || t[i].mat == 17 || (t[i].mat >= 18 && t[i].mat <= 19) || (t[i].mat >= 27 && t[i].mat <= 29)) { float c[3]; if (!shade_mat(t[i].mat, w0 * U[0] + w1 * U[1] + w2 * U[2], w0 * VV[0] + w1 * VV[1] + w2 * VV[2], c)) continue; }
      float d = w0 * D[0] + w1 * D[1] + w2 * D[2]; if (d > sm[y * SW + x]) sm[y * SW + x] = d;
    }
  }
  // main pass
  float *zb = malloc(sizeof(float) * W * H); uint8_t *rgba = calloc(W * H, 4); uint32_t *id = calloc(W * H, 4);
  for (int i = 0; i < W * H; i++) zb[i] = -1e9f;
  for (int i = 0; i < nt; i++) {
    float X[3], Y[3], Z[3];
    for (int k = 0; k < 3; k++) { float *p = t[i].v[k].p; X[k] = (p[0] - x0) * S; Y[k] = (PA * p[1] - PB * p[2] - y0) * S; Z[k] = PB * p[1] + PA * p[2]; }
    float ar = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (fabsf(ar) < 1e-6f) continue;
    int bx0 = fmaxf(0, floorf(fminf(X[0], fminf(X[1], X[2])))), bx1 = fminf(W - 1, ceilf(fmaxf(X[0], fmaxf(X[1], X[2]))));
    int by0 = fmaxf(0, floorf(fminf(Y[0], fminf(Y[1], Y[2])))), by1 = fminf(H - 1, ceilf(fmaxf(Y[0], fmaxf(Y[1], Y[2]))));
    for (int y = by0; y <= by1; y++) for (int x = bx0; x <= bx1; x++) {
      float px = x + 0.5f, py = y + 0.5f;
      float w0 = ((X[1] - px) * (Y[2] - py) - (X[2] - px) * (Y[1] - py)) / ar, w1 = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / ar, w2 = 1 - w0 - w1;
      if (w0 < 0 || w1 < 0 || w2 < 0) continue;
      float z = w0 * Z[0] + w1 * Z[1] + w2 * Z[2]; if (z <= zb[y * W + x]) continue;
      V *a = &t[i].v[0], *b = &t[i].v[1], *c = &t[i].v[2];
      float u = w0 * a->uv[0] + w1 * b->uv[0] + w2 * c->uv[0], v = w0 * a->uv[1] + w1 * b->uv[1] + w2 * c->uv[1];
      float col[3]; if (!shade_mat(t[i].mat, u, v, col)) continue;
      float P[3], N[3];
      for (int k = 0; k < 3; k++) { P[k] = w0 * a->p[k] + w1 * b->p[k] + w2 * c->p[k]; N[k] = w0 * a->n[k] + w1 * b->n[k] + w2 * c->n[k]; }
      float nl = sqrtf(N[0] * N[0] + N[1] * N[1] + N[2] * N[2]) + 1e-9f; for (int k = 0; k < 3; k++) N[k] /= nl;
      if ((t[i].mat == 9 || t[i].mat == 15 || t[i].mat == 18 || (t[i].mat >= 27 && t[i].mat <= 29)) && (PB * N[1] + PA * N[2]) < 0) for (int k = 0; k < 3; k++) N[k] = -N[k]; // two-sided fronds
      if ((t[i].mat == 33 || t[i].mat == 34) && N[2] < 0.8f) { col[0] *= 0.55f; col[1] *= 0.55f; col[2] *= 0.6f; } // stair risers
      float ndl = N[0] * L[0] + N[1] * L[1] + N[2] * L[2];
      // shadow lookup (3x3 soft)
      float su = (P[0] * e1[0] + P[1] * e1[1] + P[2] * e1[2] - u0) * SS, sv = (P[0] * e2[0] + P[1] * e2[1] + P[2] * e2[2] - v0) * SS;
      float d = P[0] * L[0] + P[1] * L[1] + P[2] * L[2], lit = 0; int cnt = 0;
      for (int oy = -1; oy <= 1; oy++) for (int ox = -1; ox <= 1; ox++) {
        int sx = (int)su + ox, sy = (int)sv + oy; cnt++;
        if (sx < 0 || sy < 0 || sx >= SW || sy >= SH || d >= sm[sy * SW + sx] - 0.12f) lit += 1;
      }
      lit /= cnt;
      float dif = fmaxf(0, ndl) * lit;
      float ao = getenv("R3D_NOAO") ? 1.f : 0.78f + 0.22f * fminf(1, P[2] / 2.5f); // darker near the ground
      float sky = 0.66f + 0.1f * N[2];
      float k = (sky + 0.6f * dif) * ao;
      // warm light, cool shade
      int LEAF = t[i].mat == 15 || t[i].mat == 18 || (t[i].mat >= 27 && t[i].mat <= 29);
      if (LEAF && (N[1] * PB + N[2] * PA) < 0.42f && h2(x / 4, y / 4 + 7) > 0.45f) continue;
      if (LEAF) {
        static const float RAMP[5][3] = {{0.06f, 0.16f, 0.1f}, {0.12f, 0.3f, 0.12f}, {0.24f, 0.45f, 0.13f}, {0.39f, 0.58f, 0.16f}, {0.62f, 0.76f, 0.27f}};
        float f = fbm(u * 2.6f, v * 2.6f);
        int idx = (int)floorf(powf(fmaxf(0.f, ndl), 1.6f) * (0.3f + 0.7f * lit) * 4.6f + 0.1f + (f - 0.5f) * 1.4f);
        { // small leaves: dots one band lighter on the lit side, one darker in the shade
          int gx = (int)floorf(u * 1.7f), gy = (int)floorf(v * 1.7f); float lx = fr(u * 1.7f) - 0.5f, ly = fr(v * 1.7f) - 0.5f;
          if (h2(gx + 17, gy * 3) > 0.35f && lx * lx * 1.8f + ly * ly < 0.09f) idx += idx >= 2 ? 1 : -1; }
        if (getenv("R3D_LEAFZ") && P[2] < atof(getenv("R3D_LEAFZ"))) idx -= 1;   // lower, inner clumps sit in shade
        int glow = ndl < -0.1f && (N[1] * PB + N[2] * PA) < 0.6f && h2(x / 2, y / 2) > 0.3f;  // translucency: thin leaves on the far rim glow
        if (glow && idx < 2) idx = 2;
        if (idx < 0) idx = 0; if (idx > 4) idx = 4;
        zb[y * W + x] = z; uint8_t *o = rgba + 4 * (y * W + x);
        o[0] = RAMP[idx][0] * 255; o[1] = RAMP[idx][1] * 255; o[2] = RAMP[idx][2] * 255; o[3] = 255;
        if (glow) { o[0] = fminf(255, o[0] * 1.35f + 18); o[1] = fminf(255, o[1] * 1.12f + 8); }
        if ((t[i].mat == 18 || t[i].mat >= 27) && idx >= 1) { // small flower dots on the lit side
          int gx = (int)floorf(u * 2.4f), gy = (int)floorf(v * 2.4f);
          float hh = h2(gx * 3 + 11, gy * 5 + 7), fx = fr(u * 2.4f) - 0.5f, fy = fr(v * 2.4f) - 0.5f;
          static const uint8_t FL[3][3] = {{225, 50, 70}, {240, 120, 160}, {250, 240, 235}};
          int cell = t[i].mat >= 27 ? t[i].mat - 27 : (int)(h2(gx, gy) * 2.99f);
          if (hh > (t[i].mat >= 27 ? 0.15f : 0.45f) && fx * fx + fy * fy < (t[i].mat >= 27 ? 0.11f : 0.06f)) { o[0] = FL[cell][0]; o[1] = FL[cell][1]; o[2] = FL[cell][2]; } }
        id[y * W + x] = (uint32_t)(t[i].part + 1); continue;
      }
      float r = col[0] * (k + 0.05f * dif), g = col[1] * k, bb = col[2] * (k - 0.06f * dif + 0.04f * (1 - lit));
      { float sh = fmaxf(1.f - lit, fminf(1.f, fmaxf(0.f, -ndl * 2.f))); r *= 1.f - 0.2f * sh; g *= 1.f - 0.07f * sh; bb *= 1.f + 0.14f * sh; }
      if (UNLIT) { r = col[0]; g = col[1]; bb = col[2]; }   // albedo only: lighting comes from Blender
      zb[y * W + x] = z;
      uint8_t *o = rgba + 4 * (y * W + x);
      o[0] = fminf(255, r * 255); o[1] = fminf(255, g * 255); o[2] = fminf(255, fmaxf(0, bb) * 255); o[3] = 255;
      id[y * W + x] = (uint32_t)(t[i].part + 1);
    }
  }
  char fn[512];
  snprintf(fn, sizeof fn, "%s.rgba", argv[3]); f = fopen(fn, "wb"); fwrite(rgba, 4, W * H, f); fclose(f);
  snprintf(fn, sizeof fn, "%s.id", argv[3]); f = fopen(fn, "wb"); fwrite(id, 4, W * H, f); fclose(f);
  snprintf(fn, sizeof fn, "%s.z", argv[3]); f = fopen(fn, "wb"); fwrite(zb, 4, W * H, f); fclose(f);
  snprintf(fn, sizeof fn, "%s.hdr", argv[3]); f = fopen(fn, "w"); fprintf(f, "%d %d %f %f %f\n", W, H, x0, y0, S); fclose(f);
  return 0;
}
