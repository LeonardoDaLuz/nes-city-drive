/* nucleo em C do treino dos tiles: k-means com pesos e reescolha de codigos */
#include <float.h>
#include <stdlib.h>
#include <string.h>
static inline float dist(const float *a, const float *b, int d) { float s = 0; for (int q = 0; q < d; q++) { float t = a[q]-b[q]; s += t*t; } return s; }
/* x[n][d], w[n], c[k][d] (entra com a semente), r[n] sai com o grupo, e[n] com o erro */
void kmeans(const float *x, const float *w, int n, int d, float *c, int k, int iters, int *r, float *e) {
  double *s = malloc(sizeof(double)*k*d), *m = malloc(sizeof(double)*k);
  for (int it = 0; it <= iters; it++) {
#pragma omp parallel for schedule(static)
    for (int i = 0; i < n; i++) { float b = it ? dist(x+(size_t)i*d, c+(size_t)r[i]*d, d) : FLT_MAX; int bj = it ? r[i] : 0; for (int j = 0; j < k; j++) { float v = dist(x+(size_t)i*d, c+(size_t)j*d, d); if (v < b) { b = v; bj = j; } } r[i] = bj; e[i] = b; }
    if (it == iters) break;
    memset(s, 0, sizeof(double)*k*d); memset(m, 0, sizeof(double)*k);
    for (int i = 0; i < n; i++) { double *q = s+(size_t)r[i]*d; m[r[i]] += w[i]; for (int j = 0; j < d; j++) q[j] += w[i]*x[(size_t)i*d+j]; }
    for (int j = 0; j < k; j++) if (m[j] > 0) for (int q = 0; q < d; q++) c[(size_t)j*d+q] = s[(size_t)j*d+q]/m[j];
    else { int b = 0; float v = -1; for (int i = 0; i < n; i++) if (e[i]*w[i] > v) { v = e[i]*w[i]; b = i; } memcpy(c+(size_t)j*d, x+(size_t)b*d, sizeof(float)*d); e[b] = 0; }   /* grupo vazio: vai para o pior caso */
  }
  free(s); free(m);
}
/* para cada endereco a (amostras ordenadas, ini[a]..ini[a+1]) escolhe o codigo c < nc de menor erro: tile = tab[base[i] + c*passo] */
void escolhe(const float *f, const float *w, const int *ini, int na, const int *tab, const int *base, int passo, int nc, const float *g, int d, int *cod) {
#pragma omp parallel
  { double *s = malloc(sizeof(double)*nc);
#pragma omp for schedule(dynamic, 32)
    for (int a = 0; a < na; a++) { if (ini[a] == ini[a+1]) continue; memset(s, 0, sizeof(double)*nc);
      for (int i = ini[a]; i < ini[a+1]; i++) for (int c = 0; c < nc; c++) s[c] += w[i]*dist(f+(size_t)i*d, g+(size_t)tab[base[i]+c*passo]*d, d);
      int b = cod[a]; if (b < 0 || b >= nc) b = 0; for (int c = 0; c < nc; c++) if (s[c] < s[b]) b = c; cod[a] = b; }
    free(s); }
}
