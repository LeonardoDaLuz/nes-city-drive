/* vizinho mais proximo (forca bruta) para a quantizacao vetorial */
#include <float.h>
#include <string.h>
void nearest(const float *x, int n, const float *c, int k, int d, int *r, float *e) {
#pragma omp parallel for schedule(dynamic, 64)
  for (int i0 = 0; i0 < n; i0 += 8) {
    int m = n-i0 < 8 ? n-i0 : 8; float best[8]; int bi[8] = {0};
    for (int i = 0; i < m; i++) best[i] = FLT_MAX;
    for (int j = 0; j < k; j++) for (int i = 0; i < m; i++) {
      const float *a = x+(size_t)(i0+i)*d, *b = c+(size_t)j*d; float s = 0;
      for (int q = 0; q < d; q++) { float t = a[q]-b[q]; s += t*t; }
      if (s < best[i]) { best[i] = s; bi[i] = j; }
    }
    memcpy(r+i0, bi, m*4); memcpy(e+i0, best, m*4);
  }
}
