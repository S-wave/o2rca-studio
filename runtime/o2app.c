/* The part every O²RCA app shares: reads forms, draws them, turns touches into events.
 * It talks to whoever shows it (O²RCA Studio on a PC, later the shell on the phone) in lines:
 *   in:  size W H | down X Y | move X Y | up X Y | cancel | text UTF8 | press backspace/enter | back | quit
 *        form BYTES\n... (only the designer's viewer)
 *   out: frame N W H | keyboard 0/1 | bye
 * Pictures go into the shared file O2APP_FRAME, two of them, used in turn.
 * On the phone (O2APP_SOCK is set) the same words travel as packets to the shell, with
 *   in:  size W H Z (Z: thousandths of a screen dot to one unit of a form) | seen 0/1 | cover LEFT RIGHT BOTTOM | free SET N
 *   out: hello ID TRY NAME | bufs SET W H STRIDE (and three memories) | frame SET N | leave | fell SIGNAL */
#define _GNU_SOURCE
#include "o2app.h"
#include "o2app-inside.h"
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <pthread.h>
#include <sys/eventfd.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <execinfo.h>
#include <fcntl.h>
#include <poll.h>
#include <dlfcn.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <netinet/in.h>
#include <sys/stat.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>
#include "shell/typeface.h"
#include "shell/typeface-backup.h"
#include "shell/emoji.h"

enum { K_LABEL, K_BUTTON, K_TILE, K_SWITCH, K_SLIDER, K_TEXTBOX, K_LIST, K_PROGRESS, K_CANVAS, K_TIMER, K_ROW, K_ROUND, K_TOGGLE, K_CHECK, K_RADIO, K_TABS, K_CHOICE, K_STEPPER, K_KEYPAD, K_PINDOTS, K_SEEK, K_MEDIA, K_BLOCKS, K_COLOUR, K_FACT, K_ICON, K_PICTURE, K_RING, K_CHART, K_BARS, K_WAVE, K_CHAT, K_LOG, K_SIGNAL, K_BATTERY, K_FACE, K_BADGE, K_LINE, K_CARD, K_GRID, K_LYRICS, K_DRAWLIST, K_ACTIVITY, K_ORCINUS, K_CALL, K_ALL };
static const char *const kinds[K_ALL] = {"label", "button", "tile", "switch", "slider", "textbox", "list", "progress", "canvas", "timer", "row", "round", "toggle", "check", "radio", "tabs", "choice", "stepper", "keypad", "pindots", "seek", "media", "blocks", "colour", "fact", "icon", "picture", "ring", "chart", "bars", "wave", "chat", "log", "signal", "battery", "face", "badge", "line", "card", "grid", "lyrics", "drawlist", "activity", "orcinus", "call"};
enum { A_LEFT = 1, A_TOP = 2, A_RIGHT = 4, A_BOTTOM = 8 };
#define ROW 104
#define DESIGN_W 1080
#define DESIGN_H 2162

static uint32_t *px; static int W = DESIGN_W, H = DESIGN_H;   /* the screen in units of a form */
static void veil(void); static int PW = DESIGN_W, PH = DESIGN_H; static double Z = 1; static int VX, VY;   /* in its own dots; dots to a unit; how far the form is moved for the keyboard */
static int clip_x0, clip_y0, clip_x1, clip_y1, org_x, org_y;
static Form *stack[16]; static int depth, designing, dirty = 1, leaving;
static Control *doing;   /* whose turn it is: for crash reports */
static void width_of(int percent);
static void painted(Control *c) { Control *was = doing; doing = c; width_of(100); c->on_paint(c); width_of(100); doing = was; }
static int in_fd = 3, out_fd = 4, phone, unseen, cover[3];
static Control *held, *focus; static int hx, hy, sx, sy, moved, back_held; static double scroll0, last_t; static int last_y;
static char box[1024], box_words[130]; static int box_due, box_on, box_held, box_count; static char box_label[3][40]; static void (*box_answer)(int);

double seconds(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
void redraw(void) { dirty = 1; }
static void say(const char *f, ...) { char s[1400]; va_list a; va_start(a, f); int n = vsnprintf(s, sizeof s, f, a); va_end(a); if (n >= (int)sizeof s) n = sizeof s - 1; if ((phone ? send(out_fd, s, (size_t)n - 1, MSG_NOSIGNAL) : write(out_fd, s, (size_t)n)) < 0 && errno != EAGAIN) leaving = 1; }

/* ---- on the phone nothing is drawn here: what is on the page goes into a list, and the shell draws it
 * with what it draws its own pages with (own-app-ui.h there: ua_replay). Places are 1080 across. ---- */
enum { UD_BOX = 1, UD_WORDS, UD_ICON, UD_PATH, UD_FILL, UD_RING, UD_CLIP, UD_PICTURE, UD_HEAD, UD_HELD, UD_VEIL, UD_WIDE };
#define LIST_MOST 131072
static uint32_t *list; static int list_n, list_room, list_waits, list_clip[4];
static void put_raw(int what, const float *q, int n, uint32_t c, const char *text) {
    int letters_ = text ? (int)strlen(text) / 4 + 1 : 0, all = 2 + n + letters_; if (list_n + all > LIST_MOST) return;
    if (list_n + all > list_room) { int room = list_room ? list_room * 2 : 4096; while (room < list_n + all) room *= 2; uint32_t *m = realloc(list, (size_t)room * 4); if (!m) return; list = m; list_room = room; }
    uint32_t *w = list + list_n; w[0] = (uint32_t)what << 24 | (uint32_t)(all - 1); memcpy(w + 1, q, (size_t)n * 4); w[1 + n] = c; if (text) { w[1 + n + letters_] = 0; memcpy(w + 2 + n, text, strlen(text)); } list_n += all;
}
static void put(int what, const float *q, int n, uint32_t c, const char *text) {
    int now[4] = {clip_x0, clip_y0, clip_x1, clip_y1}; if (now[2] <= now[0] || now[3] <= now[1]) return;
    if (memcmp(now, list_clip, sizeof now)) { memcpy(list_clip, now, sizeof now); const float k[4] = {(float)(now[0] / Z), (float)(now[1] / Z), (float)(now[2] / Z), (float)(now[3] / Z)}; put_raw(UD_CLIP, k, 4, 0, NULL); }
    put_raw(what, q, n, c, text);
}
#define PUT(what, c, text, ...) do { const float q_[] = {__VA_ARGS__}; put(what, q_, (int)(sizeof q_ / sizeof *q_), c, text); } while (0)

/* ---- drawing ---- */
static int dot_x(double x) { return (int)lround((x - VX) * Z); }
static int dot_y(double y) { return (int)lround((y - VY) * Z); }
static void clip_to(int x, int y, int w, int h) {
    clip_x0 = dot_x(x); clip_y0 = dot_y(y); clip_x1 = dot_x(x + w); clip_y1 = dot_y(y + h); if (clip_x0 < 0) clip_x0 = 0; if (clip_y0 < 0) clip_y0 = 0; if (clip_x1 > PW) clip_x1 = PW; if (clip_y1 > PH) clip_y1 = PH;
}
static void clip_all(void) { clip_x0 = clip_y0 = 0; clip_x1 = PW; clip_y1 = PH; org_x = org_y = 0; }
static inline void blend(int x, int y, Colour c, double k) {   /* dots */
    if (x < clip_x0 || y < clip_y0 || x >= clip_x1 || y >= clip_y1 || k <= 0) return;
    uint32_t *d = px + (size_t)y * PW + x; if (k >= 1) { *d = c; return; }
    unsigned a = (unsigned)(k * 256), o = *d, r = 0xff000000u;
    for (int s = 0; s < 24; s += 8) { unsigned f = c >> s & 255, b = o >> s & 255; r |= ((f * a + b * (256 - a)) >> 8) << s; }
    *d = r;
}
static void fill(int x, int y, int x1, int y1, Colour c) {   /* dots */
    if (x < clip_x0) x = clip_x0; if (y < clip_y0) y = clip_y0; if (x1 > clip_x1) x1 = clip_x1; if (y1 > clip_y1) y1 = clip_y1;
    for (int j = y; j < y1; j++) { uint32_t *d = px + (size_t)j * PW; for (int i = x; i < x1; i++) d[i] = c; }
}
/* What is thin is as thin everywhere; what is big meets its neighbour without a gap. */
static int far(int from, double to, int size) { int n = (int)lround(size * Z); return size > 0 && size <= 12 ? from + (n > 0 ? n : 1) : (int)lround(to); }
void draw_box(int x, int y, int w, int h, Colour c) {
    x += org_x; y += org_y; if (phone) { if (w > 0 && h > 0) PUT(UD_BOX, c, NULL, x - VX, y - VY, w, h); return; } int x0 = dot_x(x), y0 = dot_y(y); fill(x0, y0, far(x0, (x + w - VX) * Z, w), far(y0, (y + h - VY) * Z, h), c);
}
static void frame_box(int x, int y, int w, int h, int t, Colour c) {
    if (phone) { draw_box(x, y, w, t, c); draw_box(x, y + h - t, w, t, c); draw_box(x, y + t, t, h - 2 * t, c); draw_box(x + w - t, y + t, t, h - 2 * t, c); return; }
    int x0 = dot_x(x + org_x), y0 = dot_y(y + org_y), x1 = dot_x(x + w + org_x), y1 = dot_y(y + h + org_y), n = (int)lround(t * Z); if (n < 1) n = 1;
    fill(x0, y0, x1, y0 + n, c); fill(x0, y1 - n, x1, y1, c); fill(x0, y0 + n, x0 + n, y1 - n, c); fill(x1 - n, y0 + n, x1, y1 - n, c);
}
/* A shape is how far a point is from its edge (less than 0: inside); half a pixel each way is the soft edge. */
#define SHAPE(X0, Y0, X1, Y1, EXPR) do { int a_ = (int)floor(X0) - 1, b_ = (int)floor(Y0) - 1, c_ = (int)ceil(X1) + 1, d_ = (int)ceil(Y1) + 1; \
    if (a_ < clip_x0) a_ = clip_x0; if (b_ < clip_y0) b_ = clip_y0; if (c_ > clip_x1) c_ = clip_x1; if (d_ > clip_y1) d_ = clip_y1; \
    for (int j_ = b_; j_ < d_; j_++) for (int i_ = a_; i_ < c_; i_++) { double X = i_ + .5, Y = j_ + .5, D = (EXPR); if (D < .5) blend(i_, j_, c, .5 - D); } } while (0)
static double seg_d(double x, double y, const double *q, double h) {   /* a bar from q0,q1 to q2,q3 with square ends */
    double dx = q[2] - q[0], dy = q[3] - q[1], L = hypot(dx, dy); if (L < 1e-6) return hypot(x - q[0], y - q[1]) - h;
    double u = ((x - q[0]) * dx + (y - q[1]) * dy) / L, v = fabs((x - q[0]) * dy - (y - q[1]) * dx) / L, e = fmax(-u, u - L); return fmax(e, v - h);
}
static void vg_path(double cx, double cy, double s, double th, int closed, uint32_t c, const float *q, int n) {
    if (phone) { float k[130] = {(float)(cx - VX), (float)(cy - VY), (float)s, (float)th, (float)closed}; if (n < 2 || n > 60) return; memcpy(k + 5, q, (size_t)n * 8); put(UD_PATH, k, 5 + 2 * n, c, NULL); return; }
    cx = (cx - VX) * Z; cy = (cy - VY) * Z; s *= Z; th *= Z;
    double g[64][4], dot[64][2]; int k = 0, nd = 0, m = closed ? n : n - 1; double h = th / 2, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; if (m < 1 || m > 60) return;
    for (int i = 0; i < n; i++) { double x = cx + q[2 * i] * s, y = cy + q[2 * i + 1] * s; x0 = fmin(x0, x); x1 = fmax(x1, x); y0 = fmin(y0, y); y1 = fmax(y1, y); }
    for (int i = 0; i < m; i++) {
        int j = (i + 1) % n; double ax = cx + q[2 * i] * s, ay = cy + q[2 * i + 1] * s, bx = cx + q[2 * j] * s, by = cy + q[2 * j + 1] * s, L = hypot(bx - ax, by - ay); if (L < 1e-3) continue; double dx = (bx - ax) / L, dy = (by - ay) / L;
        for (int e = 0; e < 2; e++) {
            int a = e ? j : i, o = e ? (j + 1) % n : (i + n - 1) % n; if (!closed && (a == 0 || a == n - 1)) continue;
            double ux = e ? q[2 * o] - q[2 * a] : q[2 * a] - q[2 * o], uy = e ? q[2 * o + 1] - q[2 * a + 1] : q[2 * a + 1] - q[2 * o + 1], U = hypot(ux, uy); if (U < 1e-9) continue;
            double cs = (ux * dx + uy * dy) / U, t2 = cs > -1 ? sqrt((1 - cs) / (1 + cs)) : 9;
            if (t2 < 1.02) { double go = fmax(h * t2, .9);   /* always a little over the other piece: no seam */
                if (e) { bx += dx * go; by += dy * go; } else { ax -= dx * go; ay -= dy * go; } }
            else { dot[nd][0] = e ? bx : ax; dot[nd++][1] = e ? by : ay; if (nd > 60) nd = 60; }
        }
        g[k][0] = ax; g[k][1] = ay; g[k][2] = bx; g[k++][3] = by;
    }
    #define NEAR ({ double b = 1e9; for (int z = 0; z < k; z++) b = fmin(b, seg_d(X, Y, g[z], h)); for (int z = 0; z < nd; z++) b = fmin(b, hypot(X - dot[z][0], Y - dot[z][1]) - h); b; })
    if (k > 6) {   /* a long line: only the dots near each piece are measured, not all of them against every piece */
        int ax = (int)floor(x0 - th) - 1, ay = (int)floor(y0 - th) - 1, bx = (int)ceil(x1 + th) + 1, by = (int)ceil(y1 + th) + 1; if (ax < clip_x0) ax = clip_x0; if (ay < clip_y0) ay = clip_y0; if (bx > clip_x1) bx = clip_x1; if (by > clip_y1) by = clip_y1;
        int bw = bx - ax, bh = by - ay; if (bw <= 0 || bh <= 0) return; static float *far_; static size_t far_room; size_t all = (size_t)bw * (size_t)bh; if (all > far_room) { float *m = realloc(far_, all * sizeof *m); if (!m) return; far_ = m; far_room = all; } for (size_t i = 0; i < all; i++) far_[i] = 9;
        for (int z = 0; z < k + nd; z++) { const double *a = z < k ? g[z] : dot[z - k]; double l = z < k ? fmin(a[0], a[2]) : a[0], r = z < k ? fmax(a[0], a[2]) : a[0], t = z < k ? fmin(a[1], a[3]) : a[1], b = z < k ? fmax(a[1], a[3]) : a[1];
            int i0 = (int)floor(l - h) - 1, i1 = (int)ceil(r + h) + 1, j0 = (int)floor(t - h) - 1, j1 = (int)ceil(b + h) + 1; if (i0 < ax) i0 = ax; if (i1 > bx) i1 = bx; if (j0 < ay) j0 = ay; if (j1 > by) j1 = by;
            for (int j = j0; j < j1; j++) for (int i = i0; i < i1; i++) { double X = i + .5, Y = j + .5, D = z < k ? seg_d(X, Y, a, h) : hypot(X - a[0], Y - a[1]) - h; float *f = far_ + (size_t)(j - ay) * (size_t)bw + (i - ax); if (D < *f) *f = (float)D; } }
        for (int j = ay; j < by; j++) for (int i = ax; i < bx; i++) { double D = far_[(size_t)(j - ay) * (size_t)bw + (size_t)(i - ax)]; if (D < .5) blend(i, j, c, .5 - D); }
        return;
    }
    SHAPE(x0 - th, y0 - th, x1 + th, y1 + th, NEAR);
}
static double poly_d(double x, double y, const double *q, int n) {
    double b = 1e18; int in = 0;
    for (int i = 0, j = n - 1; i < n; j = i++) { double ax = q[2 * i], ay = q[2 * i + 1], bx = q[2 * j], by = q[2 * j + 1], ex = bx - ax, ey = by - ay, wx = x - ax, wy = y - ay, l = ex * ex + ey * ey, t = l > 0 ? (wx * ex + wy * ey) / l : 0; t = t < 0 ? 0 : t > 1 ? 1 : t;
        double dx = wx - ex * t, dy = wy - ey * t; b = fmin(b, dx * dx + dy * dy); if ((ay > y) != (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax) in = !in; }
    return in ? -sqrt(b) : sqrt(b);
}
static void vg_fill(double cx, double cy, double s, uint32_t c, const float *q, int n) {
    if (phone) { float k[140] = {(float)(cx - VX), (float)(cy - VY), (float)s}; if (n < 3 || n > 64) return; memcpy(k + 3, q, (size_t)n * 8); put(UD_FILL, k, 3 + 2 * n, c, NULL); return; }
    cx = (cx - VX) * Z; cy = (cy - VY) * Z; s *= Z;
    double p[256]; if (n < 3 || n > 128) return; double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (int i = 0; i < n; i++) { p[2 * i] = cx + q[2 * i] * s; p[2 * i + 1] = cy + q[2 * i + 1] * s; x0 = fmin(x0, p[2 * i]); x1 = fmax(x1, p[2 * i]); y0 = fmin(y0, p[2 * i + 1]); y1 = fmax(y1, p[2 * i + 1]); }
    SHAPE(x0, y0, x1, y1, poly_d(X, Y, p, n));
}
static double ring_d(double dx, double dy, double r, double a0, double a1, double h) {
    double l = hypot(dx, dy), d = fabs(l - r) - h; if (a1 - a0 >= 2 * M_PI - .01) return d;
    double mid = (a0 + a1) / 2, half = (a1 - a0) / 2, a = fabs(remainder(atan2(dy, dx) - mid, 2 * M_PI)); return fmax(d, (a - half) * (l > 1 ? l : 1));
}
static void vi_ring(double cx, double cy, double r, double a0, double a1, double th, uint32_t c) {
    if (phone) { PUT(UD_RING, c, NULL, (float)(cx - VX), (float)(cy - VY), (float)r, (float)a0, (float)a1, (float)th); return; }
    cx = (cx - VX) * Z; cy = (cy - VY) * Z; r *= Z; th *= Z;
    if (th <= 0) { SHAPE(cx - r, cy - r, cx + r, cy + r, hypot(X - cx, Y - cy) - r); return; }
    double o = r + th; SHAPE(cx - o, cy - o, cx + o, cy + o, ring_d(X - cx, Y - cy, r, a0, a1, th / 2));
}
#include "shell/icons.h"
static void an_icon(int i, double cx, double cy, double s, uint32_t c, int on) { if (phone) PUT(UD_ICON, c, NULL, (float)i, (float)(cx - VX), (float)(cy - VY), (float)s, (float)on); else vg_icon(i, cx, cy, s, c, on); }
#define vg_icon an_icon
static const char *const icon_names[] = {
#include "icon-names.h"
};
static int icon_of(const char *s) { for (int i = 0; i < (int)(sizeof icon_names / sizeof *icon_names); i++) if (!strcmp(icon_names[i], s)) return i; return -1; }

static int utf8_whole(const char *s) {   /* 1 unless it ends in the middle of a letter */
    size_t n = strlen(s), k = 0; while (k < 3 && k < n && ((unsigned char)s[n - 1 - k] & 0xc0) == 0x80) k++; if (k >= n) return 1; unsigned char c = (unsigned char)s[n - 1 - k]; return c < 0x80 ? k == 0 : (c >= 0xf0 ? 3u : c >= 0xe0 ? 2u : 1u) == k;
}
/* Letters: the shell's, at any size, averaged down from the sheet. */
static int glyph_of(unsigned cp, unsigned role, Typeface **face, unsigned *fr) {
    *fr = role; *face = tf_load(role); int i = tf_index(*face, cp);
    if (i < 0 && role) { *fr = 0; *face = tf_load(0); i = tf_index(*face, cp); }
    if (i < 0) { i = tf_backup(cp); if (i >= 0) { *face = &typefaces[2]; *fr = 2; } else if (i != TF_SKIP) i = tf_index(*face, '?'); }
    return i;
}
/* A letter in one size, at one of four places inside a dot each way: drawn once, kept. */
typedef struct { int fr, i, fx, fy, w, h; float k, wide; uint8_t *px; } Letter;
/* A narrower letter (typeface.h) has its bars cut: which place of the drawn one stands u from its left. */
static double letter_from(int i, double u, double left) {
    double at = 0, from = 0; for (int n = 0; n < TF_BARS && tf_bar[i][n].run; n++) { double run = tf_bar[i][n].run, whole = tf_bar[i][n].at - from, b = run * left;
        if (u < at + whole) return from + u - at; at += whole; if (u < at + b) return tf_bar[i][n].at + run * (1 - left) / 2 + u - at; at += b; from = tf_bar[i][n].at + run; }
    return from + u - at;
}
static const Letter *letter(const Typeface *t, int fr, int i, double kz, double gx, double gy, int *ax, int *ay) {
    double less = tf_less((unsigned)fr, i), left = less > 0 ? 1 - less / tf_bars[i] : 1;
    static Letter kept[4096]; int qx = (int)floor(gx * 4 + .5), qy = (int)floor(gy * 4 + .5); *ax = qx >> 2; *ay = qy >> 2; qx &= 3; qy &= 3; const TypefaceGlyph *g = &t->glyphs[i];
    unsigned at = ((unsigned)i * 2654435761u ^ (unsigned)(kz * 4096) * 40503u ^ (unsigned)(fr * 16 + qy * 4 + qx) * 977u ^ (unsigned)(left * 1000) * 7919u) % 4096; Letter *l = &kept[at]; if (l->px && l->fr == fr && l->i == i && l->fx == qx && l->fy == qy && l->k == (float)kz && l->wide == (float)left) return l;
    double x0 = qx / 4., y0 = qy / 4.; int w = (int)ceil(x0 + (g->w - less) * kz), h = (int)ceil(y0 + g->h * kz); if (w < 1 || h < 1 || w > 2000 || h > 2000) return NULL; free(l->px); *l = (Letter){fr, i, qx, qy, w, h, (float)kz, (float)left, malloc((size_t)w * h)}; if (!l->px) return NULL;
    for (int j = 0; j < h; j++) for (int q = 0; q < w; q++) { unsigned sum = 0; for (int m = 0; m < 9; m++) { int u = (int)floor((q + (m % 3 + .5) / 3 - x0) / kz), v = (int)floor((j + (m / 3 + .5) / 3 - y0) / kz); if (u < 0 || v < 0 || v >= g->h) continue; const uint8_t *row = t->pixels + (size_t)(g->y + v) * t->h.width + (size_t)g->x; if (less <= 0) { if (u < g->w) sum += row[u]; continue; }
        int from = (int)floor(letter_from(i, (q + (m % 3 + .5) / 3 - x0) / kz, left)); if (from >= 0 && from < g->w) sum += row[from]; } l->px[(size_t)j * w + q] = (uint8_t)(sum / 9); }
    return l;
}
static double wide_said = 1;   /* the letters' width the shell knows of, in this picture */
static double letters(double x, double y, int scale, const char *s, size_t n, Colour c, int show) {
    unsigned role = tf_role((unsigned)scale), sz = tf_scale((unsigned)scale); double pen = 0, right = 0; const char *end = s + n;
    if (!tf_load(0)) return 0;
    if (phone && show) { char one[2048]; snprintf(one, sizeof one, "%.*s", (int)(n < sizeof one ? n : sizeof one - 1), s); while (*one && !utf8_whole(one)) one[strlen(one) - 1] = 0; if (role && tf_width != wide_said) { PUT(UD_WIDE, 0, NULL, (float)tf_width); wide_said = tf_width; } if (*one) PUT(UD_WORDS, c, one, (float)(x - VX), (float)(y - VY), (float)scale); show = 0; }
    while (s < end && *s) {
        const char *e; int em = (unsigned char)*s >= 0xe2 ? emoji_match(s, &e) : -1; if (em >= 0) { const char *one = s; unsigned cp = utf8_next(&one); if (one == e && cp < 0x1f000 && tf_index(tf_load(0), cp) >= 0) em = -1; }
        if (em >= 0) { int cell = show ? em_want(em) : -1; double wh = 8. * sz, dw = wh * Z; int ex = dot_x(x + pen), ey = dot_y(y);
            if (cell >= 0) for (int j = 0; j < (int)dw; j++) for (int i = 0; i < (int)dw; i++) { int u = (int)(i * EM_CELL / dw), v = (int)(j * EM_CELL / dw); blend(ex + i, ey + j, c, em_cell[cell].px[v * EM_CELL + u] / 255.); }
            pen += wh; if (pen > right) right = pen; s = e; continue; }
        unsigned cp = utf8_next(&s), fr; Typeface *t; int i = glyph_of(cp, role, &t, &fr); if (i < 0) continue;
        TypefaceGlyph *g = &t->glyphs[i]; double k = 8. * sz / t->h.line_height, less = tf_less(fr, i);
        if (show && less > 0 && tf_slope[i]) { float q[64]; int n_, round_; for (int part_ = 0; (n_ = tf_stroke(g->code, less, part_, q, &round_)); part_++) vg_path(x + pen + g->left * k, y + g->top * k, k, TF_STROKE * k, round_, c, q, n_); }
        else if (show && tf_pixels(t, fr) && g->w > 0) {
            double kz = k * Z, gx = (x + pen + g->left * k - VX) * Z, gy = (y + g->top * k - VY) * Z; const Letter *l = NULL; int ax, ay;
            if (gx > clip_x1 || gy > clip_y1 || gx + (g->w - less) * kz < clip_x0 || gy + g->h * kz < clip_y0) {} else if ((l = letter(t, (int)fr, i, kz, gx, gy, &ax, &ay)) && l->px) for (int j = ay < clip_y0 ? clip_y0 : ay; j < ay + l->h && j < clip_y1; j++) { const uint8_t *m = l->px + (size_t)(j - ay) * l->w - ax; uint32_t *to = px + (size_t)j * PW; for (int q = ax < clip_x0 ? clip_x0 : ax; q < ax + l->w && q < clip_x1; q++) if (m[q] == 255) to[q] = c | 0xff000000u; else if (m[q]) blend(q, j, c, m[q] / 255.); }
        }
        double edge = pen + (g->left + g->w - less) * k; if (edge > right) right = edge; pen += (g->advance / 64. - less) * k + tf_gap(role, cp, sz);
    }
    return right > pen ? right : pen;
}
int words_width(int size, const char *s) { return (int)(letters(0, 0, size, s, strlen(s), 0, 0) + .999); }
static void words(int x, int y, int size, const char *s, Colour c) { letters(x + org_x, y + org_y, size, s, strlen(s), c, 1); }
/* The wide letters of headings have a width of their own: 100 as they were drawn, 0 the narrowest (LetterWidth). What is too long for its place gets narrower first, then smaller. */
static double own_width = 1; static void width_of(int percent) { own_width = tf_width = percent < 0 ? 0 : percent > 100 ? 1 : percent / 100.; }
void letter_width(int percent) { width_of(percent); }
static void narrower(int size, const char *s, int w) {
    tf_width = own_width; int all = words_width(size, s); if (all <= w || own_width <= .2) return; tf_width = .2; int none = words_width(size, s); if (none < w && all > none) tf_width = .2 + (own_width - .2) * (w - 1. - none) / (all - none);
}
static int fit(int size, const char *s, int w) { int role = size >= 34; if (role) narrower(size, s, w); if (role) size -= 32; while (size > 2 && words_width(size + 32 * role, s) > w) size--; return size + 32 * role; }
static void words_cut(int x, int y, int w, int size, const char *s, Colour c) {   /* what does not fit ends in dots */
    if (words_width(size, s) <= w) { words(x, y, size, s, c); return; } char t[600]; snprintf(t, sizeof t - 4, "%s", s);
    do utf8_erase(t); while (*t && words_width(size, t) + words_width(size, "...") > w); strcat(t, "..."); words(x, y, size, t, c);
}
/* Lines at blanks. draw 0: only how many. */
#include "textbox.h"
static int paragraph(int x, int y, int w, int most, int size, int align, const char *s, Colour c, int draw) {
    int lines = 0, lh = box_step(size);
    while (*s && lines < most) {
        const char *next, *end = line_end(s, w, size, &next);
        if (draw) { double tw = align ? letters(0, 0, size, s, (size_t)(end - s), 0, 0) : 0; letters(org_x + x + (align == 1 ? (w - tw) / 2 : align == 2 ? w - tw : 0), org_y + y + lines * lh, size, s, (size_t)(end - s), c, 1); }
        lines++; s = next;
    }
    return lines * lh;
}
void draw_line(double x0, double y0, double x1, double y1, double th, Colour c) { const float q[4] = {(float)x0, (float)y0, (float)x1, (float)y1}; vg_path(org_x, org_y, 1, th, 0, c, q, 2); }
void draw_circle(double x, double y, double r, double th, Colour c) { vi_ring(x + org_x, y + org_y, r, 0, 2 * M_PI, th, c); }
void draw_words(int x, int y, int size, Colour c, const char *f, ...) { char s[1024]; va_list a; va_start(a, f); vsnprintf(s, sizeof s, f, a); va_end(a); words(x, y, size, s, c); }
int draw_text_block(int x, int y, int w, int most, int size, Colour c, const char *s) { return paragraph(x, y, w, most, size, 0, s, c, 1); }
int text_block_height(int w, int most, int size, const char *s) { return paragraph(0, 0, w, most, size, 0, s, 0, 0); }
void draw_icon(const char *name, double x, double y, double s, Colour c) { int i = icon_of(name); if (i >= 0) vg_icon(i, x + org_x, y + org_y, s, c, 1); }

/* ---- controls ---- */
static char *formatted(const char *f, va_list a) { char *s = NULL; if (vasprintf(&s, f, a) < 0) s = strdup(""); return s; }
void set_text(Control *c, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); if (c == focus) { size_t n = strlen(s); if (caret >= strlen(c->text) || caret > n) caret = n; while (caret && ((unsigned char)s[caret] & 192) == 128) caret--; } free(c->text); c->text = s; dirty = 1; }
void set_title(Form *w, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); free(w->title); w->title = s; dirty = 1; }
void list_add(Control *l, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); char **n = realloc(l->items, (size_t)(l->count + 1) * sizeof *n); if (!n) { free(s); return; } l->items = n; n[l->count++] = s; dirty = 1; }
void list_clear(Control *l) { for (int i = 0; i < l->count; i++) free(l->items[i]); free(l->items); l->items = NULL; l->count = 0; l->selected = -1; l->scroll = l->speed = 0; dirty = 1; }
const char *list_text(Control *l, int i) { return i >= 0 && i < l->count ? l->items[i] : ""; }
static int b_short(const char *b) { while (*b) { size_t n = strcspn(b, ","); if (n > 22) return 0; b += n; if (*b) b++; } return 1; }
static void box_buttons(const char *b, void (*answer)(int)) { const char *whole = b; box_count = 0; while (b && *b && box_count < 3) { size_t n = strcspn(b, ","); snprintf(box_label[box_count++], sizeof box_label[0], "%.*s", (int)n, b); b += n; if (*b) b++; } if (!box_count) strcpy(box_label[box_count++], "ok"); box_answer = answer; box_on = 1; box_held = 0; dirty = 1; if (phone && strlen(box) < 240 && b_short(whole)) { box_on = 0; box_due = 1; snprintf(box_words, sizeof box_words, "%s", *whole ? whole : "OK"); } }
void message_box(const char *f, ...) { va_list a; va_start(a, f); vsnprintf(box, sizeof box, f, a); va_end(a); box_buttons("ok", NULL); }
void ask(void (*answer)(int), const char *buttons, const char *f, ...) { va_list a; va_start(a, f); vsnprintf(box, sizeof box, f, a); va_end(a); box_buttons(buttons, answer); }
static void box_close(int i) { void (*f)(int) = box_answer; box_on = box_held = 0; box_answer = NULL; dirty = 1; if (f) f(i); }
static Form *top(void) { return depth ? stack[depth - 1] : NULL; }
static void call(Handler h, Control *c);
static void focus_on(Control *c) { if (c == focus) return; Control *was = focus; focus = c; if (c) { caret = strlen(c->text); box_up = 0; } say("keyboard %d\n", c != NULL); dirty = 1; if (was) call(was->on_leave, was); if (c && c == focus) call(c->on_focus, c); }

static void call(Handler h, Control *c) { Control *was = doing; doing = c; if (h) h(c); doing = was; dirty = 1; }
#include "world.h"
#include "controls.h"
#include "media.h"
#include "calls.h"
static void draw_control_(Control *c);
static void draw_control(Control *c) { width_of(c->heading ? c->letter_width : 100); draw_control_(c); width_of(100); }
static void draw_control_(Control *c) {
    int x = c->x, y = c->y, w = c->w, h = c->h, press = c == held && !moved && c->enabled; if (w < 1 || h < 1 || c->kind == K_TIMER || c->kind == K_ACTIVITY || c->kind == K_CALL) return;
    Colour black = grey(0), ink = grey(c->enabled ? c->shade : c->shade * 45 / 100), dim = grey(c->enabled ? 150 : 80); char *s = c->text ? c->text : ""; int size = c->size + (c->heading ? 32 : 0); if (draw_more(c, press, ink, dim)) return;
    switch (c->kind) {
    case K_LABEL: paragraph(x, y, w, h / (c->size * 8 + 6) > 0 ? h / (c->size * 8 + 6) : 1, size, c->align, s, ink, 1); break;
    case K_BUTTON: { int lit = press != c->filled, sc = fit(size, s, w - 24); draw_box(x, y, w, h, lit ? ink : grey(28)); if (c->icon >= 0) { int r = h / 5, tw = words_width(sc, s), all = tw + (tw ? 2 * r + 24 : 0); vg_icon(c->icon, x + (w - all) / 2. + (tw ? r : 0), y + h / 2., r, lit ? black : ink, 1); if (tw) words(x + (w - all) / 2 + 2 * r + 24, y + (h - 8 * c->size) / 2, sc, s, lit ? black : ink); }
        else words(x + (w - words_width(sc, s)) / 2, y + (h - 8 * (sc >= 34 ? sc - 32 : sc)) / 2, sc, s, lit ? black : ink); break; }
    case K_TILE: { int lit = press != c->filled, sc = fit(size, s, w - 40); double r = h >= 240 ? 32 : h * .13; if (lit) draw_box(x, y, w, h, ink); else frame_box(x, y, w, h, 2, ink); if (c->icon >= 0) vg_icon(c->icon, x + 26 + r, y + 30 + r, r, lit ? black : ink, 1); words(x + 20, y + h - 8 * (sc >= 34 ? sc - 32 : sc) - (h >= 240 ? 30 : 16), sc, s, lit ? black : ink); break; }
    case K_SWITCH: { words_cut(x, y + h / 2 - 4 * c->size, w - 150, size, s, ink); int a = x + w - 116, b = y + h / 2 - 24; draw_box(a, b, 112, 48, ink); draw_box(a + 4, b + 4, 104, 40, black); if (c->checked) draw_box(a + 9, b + 9, 94, 30, ink); draw_box(c->checked ? a + 92 : a - 2, b - 6, 22, 60, black); draw_box(c->checked ? a + 96 : a - 2, b - 6, 18, 60, ink); break; }
    case K_SLIDER: { int span = c->max > c->min ? c->max - c->min : 1, at = (int)((double)(c->value - c->min) * (w - 20) / span), my = y + h / 2; at = at < 0 ? 0 : at > w - 20 ? w - 20 : at; draw_box(x, my - 4, w, 8, grey(70)); draw_box(x, my - 4, at + 10, 8, ink); draw_box(x + at, my - 26, 20, 52, ink); break; }
    case K_PROGRESS: { int my = y + h / 2; if (c->value < 0) { double now = seconds(); for (int i = 0; i < 5; i++) { double u = fmod(now * .55 - i * .07 + 1., 1.) * 1.35; if (u < 1) draw_box(x + (int)((u + .09 * sin(2 * M_PI * u)) * (w - 10)), my - 5, 10, 10, ink); } break; }
        int span = c->max > c->min ? c->max - c->min : 1; double k = (double)(c->value - c->min) / span; k = k < 0 ? 0 : k > 1 ? 1 : k; draw_box(x, my - 4, w, 8, grey(70)); draw_box(x, my - 4, (int)(w * k), 8, ink); break; }
    case K_TEXTBOX: { int on = c == focus; draw_box(x, y, w, h, grey(34)); if (on) frame_box(x, y, w, h, 3, ink); int ox0 = clip_x0, oy0 = clip_y0, ox1 = clip_x1, oy1 = clip_y1; clip_to(x + 20, y, w - 40, h);
        char dots[600]; s = box_text(c, dots, sizeof dots); double cx = 0; int line = 0, lh = box_step(c->size); if (on) { box_push(c, s); line = caret_line(c, s, box_caret(c), &cx); }
        if (c->multiline) { int hh = paragraph(x + 24, y + 20, w - 48, 9999, size, 0, s, ink, 0), up = on ? box_up : hh > h - 40 ? hh - h + 40 : 0; paragraph(x + 24, y + 20 - up, w - 48, 9999, size, 0, s, ink, 1); if (on) draw_box(x + 23 + (int)cx, y + 18 - up + line * lh, 4, lh, ink); }
        else if (!*s && !on && c->hint && *c->hint) { int hx0 = x + 24; if (c->icon >= 0) { vg_icon(c->icon, x + 50, y + h / 2., 20, dim, 1); hx0 = x + 92; } words_cut(hx0, y + (h - 8 * c->size) / 2, x + w - 20 - hx0, size, c->hint, dim); }
        else { int up = on ? box_up : 0, ty = y + (h - 8 * c->size) / 2; words(x + 24 - up, ty, size, s, ink); if (on) draw_box(x + 25 - up + (int)cx, y + 24, 4, h - 48, ink); }
        clip_x0 = ox0; clip_y0 = oy0; clip_x1 = ox1; clip_y1 = oy1; break; }
    case K_LIST: { int ox0 = clip_x0, oy0 = clip_y0, ox1 = clip_x1, oy1 = clip_y1; clip_to(x, y, w, h); if (c->filled) draw_box(x, y, w, h, grey(20)); if (!c->count && designing) { words(x + 24, y + 30, 5, "rows are added by your code", dim); frame_box(x, y, w, h, 2, grey(48)); }
        for (int i = (int)c->scroll / ROW; i < c->count; i++) { int ry = y + i * ROW - (int)c->scroll; if (ry >= y + h) break; int lit = (press && hy >= ry && hy < ry + ROW) || (!press && i == c->selected); if (lit) draw_box(x, ry, w, ROW, ink); else draw_box(x, ry + ROW - 2, w, 2, grey(48)); words_cut(x + 24, ry + (ROW - 8 * c->size) / 2, w - 48, size, c->items[i], lit ? black : ink); }
        clip_x0 = ox0; clip_y0 = oy0; clip_x1 = ox1; clip_y1 = oy1; break; }
    case K_CANVAS: clip_to(x, y, w, h); org_x = x; org_y = y; if (c->on_paint) painted(c); else if (designing) { frame_box(0, 0, w, h, 2, grey(80)); words(20, 20, 4, "canvas: draw it in its paint event", dim); } clip_all(); tone = 0; break;
    }
}
static void veil(void) { if (phone) PUT(UD_VEIL, 0, NULL, 0); else for (size_t i = 0; i < (size_t)PW * PH; i++) px[i] = 0xff000000u | (px[i] >> 2 & 0x3f3f3f); }   /* what lies under a question */
/* The keyboard is over a part of the screen: the text box being typed into is moved to where it is seen. */
static int room_moves, page_x, page_y, down_x, down_y;   /* how far the page on the screen is moved, and was when the finger came: a tap counts from there */
static void make_room_for(const Control *c);
static void make_room(void) {
    static double from_x, from_y, at_x, at_y, t0; static int to_x, to_y; static const Form *was; make_room_for(focus); double now = seconds();
    if (was != top() || !phone) { was = top(); from_x = at_x = to_x = VX; from_y = at_y = to_y = VY; t0 = 0; }   /* it slides there while the keyboard comes; another page is simply there */
    if (VX != to_x || VY != to_y) { from_x = at_x; from_y = at_y; to_x = VX; to_y = VY; t0 = now; }
    double k = (now - t0) / .24; room_moves = k < 1; k = k < 1 ? 1 - (1 - k) * (1 - k) * (1 - k) : 1; at_x = from_x + (to_x - from_x) * k; at_y = from_y + (to_y - from_y) * k; VX = page_x = (int)lround(at_x); VY = page_y = (int)lround(at_y);
}
static void make_room_for(const Control *c) {
    VX = VY = 0; if (!c) return; int left = (int)(cover[0] / Z), right = W - (int)(cover[1] / Z), bottom = H - (int)(cover[2] / Z);
    if (cover[2] && c->y + c->h + 40 > bottom) { VY = c->y + c->h + 40 - bottom; if (VY > c->y - 40) VY = c->y - 40; }
    if (cover[1] && c->x + c->w + 40 > right) { VX = c->x + c->w + 40 - right; if (VX > c->x - 40) VX = c->x - 40; } else if (cover[0] && c->x - 40 < left) VX = c->x - 40 - left;
}
/* The pieces of a page that turn as one, in dots: the head, each thing, each row of a list. */
typedef struct { int x0, y0, x1, y1; } Piece;
#define PIECES 600
static Piece piece[PIECES]; static int pieces, turn_ask;
static void note(double x, double y, double w, double h) { Piece q = {dot_x(x), dot_y(y), dot_x(x + w), dot_y(y + h)}; if (q.x0 < 0) q.x0 = 0; if (q.y0 < 0) q.y0 = 0; if (q.x1 > PW) q.x1 = PW; if (q.y1 > PH) q.y1 = PH; if (pieces < PIECES && q.x0 < q.x1 && q.y0 < q.y1) piece[pieces++] = q; }
static void note_control(const Control *c) {
    if (c->kind == K_TIMER || c->kind == K_ACTIVITY || c->kind == K_CALL) return; if (c->kind != K_LIST) { note(c->x, c->y, c->w, c->h); return; }
    for (int i = (int)c->scroll / ROW; i < c->count; i++) { double a = c->y + i * ROW - (int)c->scroll, b = a + ROW; if (a >= c->y + c->h) break; if (a < c->y) a = c->y; if (b > c->y + c->h) b = c->y + c->h; note(c->x, a, c->w, b - a); }
}
static int here(const Control *c) { return c->only != (W > H ? 1 : 2); }   /* one that is only for the other way of holding the phone */
/* The button under the finger: the shell tips it. */
static void put_held(const Control *c) {
    int x = c->x, y = c->y, w = c->w, h = c->h;
    switch (c->kind) {
    case K_BUTTON: case K_TILE: case K_ROW: case K_ROUND: case K_TOGGLE: case K_CHECK: case K_CHOICE: break;
    case K_LIST: { int i = (hy - y + (int)c->scroll) / ROW; if (i >= c->count) return; y += i * ROW - (int)c->scroll; h = ROW; break; }
    case K_GRID: { int i = item_at(c, hx, hy), s = cell(c); if (i < 0) return; x += i % columns(c) * (s + 16); y += i / columns(c) * (s + 16) - (int)c->scroll; w = h = s; break; }
    case K_KEYPAD: { int i = pad_at(c, hx, hy); if (i < 0) return; x += (c->w + 12) * (i % 3) / 3; y += (c->h + 12) * (i / 3) / 4; w = c->w / 3; h = c->h / 4; break; }
    case K_MEDIA: { x += c->w * third_at(c, hx) / 3; w = c->w / 3; break; }
    default: return; }
    PUT(UD_HELD, 0, NULL, x - VX, y - VY, w, h);
}
static int headed(const Form *f) { return !f->fullscreen && f->title && *f->title; }
/* Fullscreen: no heading here, and the shell takes its status bar away. */
static void full_round(void) { static int was; int is = depth && top() && top()->fullscreen; if (is == was) return; was = is; dirty = 1; say("full %d\n", is); }
/* How the form in front wants to be held: the shell turns, and sends the new size. */
static void way_round(void) { static int was = 1; const Form *f = depth ? top() : NULL; int d = f && f->orientation > 0 && f->orientation <= LANDSCAPE_REVERSED ? f->orientation : 0, is = d * 2 + (!f || f->autorotate); if (is == was) return; was = is; say("way %d %d\n", d, is & 1); }
#define HEAD_END 310
static void draw_head(Form *f) {
    if (headed(f) && phone) { PUT(UD_HEAD, 0, f->title, (float)((depth > 1) | (back_held ? 2 : 0))); wide_said = 1; }
    else if (headed(f)) {   /* the head of every page: wordmark, name, two strokes */
        double x = 55; x += letters(x, 35, 37, "O", 1, grey(255), 1); x += letters(x, 30, 2, "2", 1, grey(255), 1) + 2; letters(x, 35, 37, "RCA", 3, grey(255), 1);
        char low[200]; size_t i = 0; for (; f->title[i] && i + 1 < sizeof low; i++) { unsigned char ch = (unsigned char)f->title[i]; low[i] = ch >= 'A' && ch <= 'Z' ? (char)(ch + 32) : (char)ch; } low[i] = 0;
        int back = depth > 1 ? 100 : 0; if (back) vg_icon(VI_LEFT, 79, 160, 24, grey(back_held ? 130 : 255), 1); words(55 + back, 100, fit(44, low, W - 110 - back), low, grey(255)); width_of(100); draw_box(55, 280, 66, 4, grey(255)); draw_box(55, 291, 22, 4, grey(255));
    }
}
static void draw_form(Form *f) { frame_no++;
    make_room();
    clip_all(); if (!phone) fill(0, 0, PW, PH, grey(0)); pieces = 0; if (headed(f)) { note(0, 0, W, 90); note(0, 90, W, 160); note(0, 250, W, 60); }
    int over = VY > 0 && headed(f); if (!over) draw_head(f);   /* pushed up by the keyboard, the page goes under its heading */
    if (phone && held && !moved && held->enabled) put_held(held);
    for (int i = 0; i < f->count; i++) if (here(f->controls[i]) && (f->controls[i]->visible || designing)) { note_control(f->controls[i]); draw_control(f->controls[i]); }
    if (over) { int x = VX, y = VY; VX = VY = 0; draw_box(0, 0, W, HEAD_END, grey(0)); draw_head(f); VX = x; VY = y; }
    if (open_choice) { VX = VY = 0; draw_choice(); }
    if (box_on) { VX = VY = 0; veil(); int th = paragraph(0, 0, W - 110, 14, 6, 0, box, 0, 0), y = 0; draw_box(0, y, W, th + 300, grey(28)); paragraph(55, y + 80, W - 110, 14, 6, 0, box, grey(255), 1); for (int i = 0; i < box_count; i++) { int bx = 55 + i * 324, on = box_held == i + 1; draw_box(bx, y + th + 140, 308, 104, grey((i == 0) != on ? 255 : 58)); middle(bx + 154, y + th + 172, 290, 5, box_label[i], grey((i == 0) != on ? 0 : 255)); } }
}
static int box_button(int x, int y) { int th = paragraph(0, 0, W - 110, 14, 6, 0, box, 0, 0), i = (x - 55) / 324; return x >= 55 && i < box_count && x < 55 + i * 324 + 308 && y >= th + 140 && y < th + 244 ? i + 1 : 0; }

/* A bigger or smaller screen than the form was made for: what is held at both sides grows, else it moves along. */
static void arrange(Form *f) {
    int side = W > H && f->lw > 0, gx = W - (side ? f->lw : f->dw), gy = H - (side ? f->lh : f->dh); f->w = W; f->h = H;   /* sideways has places of its own */
    for (int i = 0; i < f->count; i++) { Control *c = f->controls[i]; int a = c->anchor;
        if (c->put[4]) { int x = c->x - c->put[0], y = c->y - c->put[1], w = c->w - c->put[2], h = c->h - c->put[3]; c->dx += x; c->lx += x; c->dy += y; c->ly += y; c->dw += w; c->lw += w; c->dh += h; c->lh += h; }   /* the code has moved it: there it stays */
        c->x = side ? c->lx : c->dx; c->y = side ? c->ly : c->dy; c->w = side ? c->lw : c->dw; c->h = side ? c->lh : c->dh;
        if (a & A_RIGHT) { if (a & A_LEFT) c->w += gx; else c->x += gx; } if (a & A_BOTTOM) { if (a & A_TOP) c->h += gy; else c->y += gy; }
        c->put[0] = c->x; c->put[1] = c->y; c->put[2] = c->w; c->put[3] = c->h; c->put[4] = 1; }
}
static void letgo(void) { choice_shut(); Control *c = held; if (c) c->held = 0; held = NULL; back_held = 0; moved = 0; if (c) call(c->on_release, c); }
void show_form(Form *f) {
    if (!f) return; for (int i = 0; i < depth; i++) if (stack[i] == f) { if (depth > i + 1) turn_ask = -1; depth = i + 1; letgo(); focus_on(NULL); dirty = 1; return; }
    if (depth == 16) return; letgo(); focus_on(NULL); stack[depth++] = f; arrange(f); dirty = 1; if (depth > 1) turn_ask = 1;
    double now = seconds(); for (int i = 0; i < f->count; i++) f->controls[i]->next = now + f->controls[i]->interval / 1000.;
    if (!f->loaded) { f->loaded = 1; if (f->on_load) f->on_load(f); }
}
void close_form(void) {
    Form *f = top(); if (!f) return; f->loaded = 0; letgo(); focus_on(NULL); if (depth > 1) { depth--; turn_ask = -1; } else { depth = 0; leaving = 1; } if (f->on_close) f->on_close(f); if (top()) arrange(top()); dirty = 1;
}

/* ---- the form file ---- */
static char *quoted(const char **at) {   /* "a \"text\"\n" */
    const char *s = *at; while (*s == ' ') s++; if (*s != '"') return NULL; s++; char *o = malloc(strlen(s) + 1), *w = o; if (!o) return NULL;
    while (*s && *s != '"' && *s != '\n') { if (*s == '\\' && s[1]) { s++; *w++ = *s == 'n' ? '\n' : *s; s++; } else *w++ = *s++; } *w = 0; if (*s == '"') s++; *at = s; return o;
}
static Control *new_control(int kind, const char *name) {
    Control *c = calloc(1, sizeof *c); if (!c) return NULL; c->kind = kind; c->name = strdup(name); c->visible = c->enabled = 1; c->letter_width = 100; c->text = strdup(""); c->max = kind == K_ACTIVITY ? 0 : 100; if (kind == K_ACTIVITY) c->hint = strdup("play"); if (kind == K_CALL) c->hint = strdup("mute hold"); c->selected = -1; c->interval = kind == K_DRAWLIST ? 130 : 1000; c->size = kind == K_TILE || kind == K_ROW || kind == K_GRID || kind == K_CARD || kind == K_CHOICE ? 6 : kind == K_FACT || kind == K_RING ? 10 : kind == K_LYRICS ? 9 : kind == K_LOG || kind == K_BADGE ? 4 : 5; c->step = 1; c->columns = 2; if (kind == K_TABS) c->selected = 0; if (kind == K_PINDOTS) c->max = 8; if (kind == K_COLOUR) c->max = 0xffffff; if (kind == K_ORCINUS) c->size = 7, c->checked = c->filled = 1; c->shade = 255; c->icon = -1; c->anchor = A_LEFT | A_TOP; return c;
}
static void free_form(Form *f) { for (int i = 0; i < f->count; i++) { Control *c = f->controls[i]; list_clear(c); free(c->text); free(c->sub); free(c->unit); free(c->hint); free(c->picture); free(c->data); free(c->rows_at); free(c->saying); free((char *)c->name); free(c); } free(f->controls); free(f->title); free((char *)f->name); free(f); }
Form *o2_form_read(const char *s, const O2Bind *binds) {
    Form *f = calloc(1, sizeof *f); if (!f) return NULL; f->autorotate = 1; f->dw = DESIGN_W; f->dh = DESIGN_H; f->title = strdup(""); f->name = strdup("form"); Control *c = NULL; const O2Bind *b = NULL;
    while (*s) {
        const char *line = s, *nl = strchr(s, '\n'); s = nl ? nl + 1 : s + strlen(s); char word[40] = "", name[64] = ""; int n = 0;
        if (sscanf(line, "%39[^ \n]%n", word, &n) == 1 && line[0] != ' ' && line[0] != '\n') {   /* a new thing begins at the edge */
            if (word[0] == '#') continue; sscanf(line + n, " %63[^ \n]", name); if (!strcmp(word, "form")) { free((char *)f->name); f->name = strdup(name); c = NULL; continue; }
            int k = -1; for (int i = 0; i < K_ALL; i++) if (!strcmp(word, kinds[i])) k = i; if (k < 0 || !(c = new_control(k, name))) { c = NULL; continue; }
            c->form = f; Control **all = realloc(f->controls, (size_t)(f->count + 1) * sizeof *all); if (!all) break; f->controls = all; all[f->count++] = c;
            b = NULL; for (const O2Bind *q = binds; q && q->name; q++) if (!strcmp(q->name, name)) b = q; if (b) { if (b->where) *b->where = c; c->on_click = b->click; c->on_changed = b->changed; c->on_tick = b->tick; c->on_paint = b->paint; c->on_measure = b->measure; c->on_touch = b->touch; c->on_pinch = b->pinch; c->on_hold = b->hold; c->on_twice = b->twice; c->on_press = b->press; c->on_release = b->release; c->on_enter = b->enter; c->on_focus = b->focus; c->on_leave = b->leave; c->on_scrolled = b->scrolled; c->on_end = b->end; c->on_open = b->open; c->on_shut = b->shut; }
            continue; }
        if (sscanf(line, " %39[^ \n]%n", word, &n) != 1) continue; const char *v = line + n; int i = atoi(v); char rest[40] = ""; sscanf(v, " %39[^ \n]", rest);
        if (!c) { if (!strcmp(word, "title")) { char *q = quoted(&v); if (q) { free(f->title); f->title = q; } } else if (!strcmp(word, "size")) sscanf(v, "%d %d", &f->dw, &f->dh); else if (!strcmp(word, "fullscreen")) f->fullscreen = atoi(v); else if (!strcmp(word, "autorotate")) f->autorotate = atoi(v); else if (!strcmp(word, "orientation")) f->orientation = !strncmp(rest, "portrait", 8) ? strcmp(rest, "portrait") ? PORTRAIT_REVERSED : PORTRAIT : !strncmp(rest, "landscape", 9) ? strcmp(rest, "landscape") ? LANDSCAPE_REVERSED : LANDSCAPE : 0; else if (!strcmp(word, "landscape")) sscanf(v, "%d %d", &f->lw, &f->lh); continue; }
        if (!strcmp(word, "at")) sscanf(v, "%d %d %d %d", &c->dx, &c->dy, &c->dw, &c->dh); else if (!strcmp(word, "wide")) sscanf(v, "%d %d %d %d", &c->lx, &c->ly, &c->lw, &c->lh); else if (!strcmp(word, "only")) c->only = !strcmp(rest, "portrait") ? 1 : !strcmp(rest, "landscape") ? 2 : 0; else if (!strcmp(word, "text")) { char *q = quoted(&v); if (q) { free(c->text); c->text = q; } }
        else if (!strcmp(word, "sub") || !strcmp(word, "unit") || !strcmp(word, "hint")) { char *q = quoted(&v), **to = *word == 's' ? &c->sub : *word == 'u' ? &c->unit : &c->hint; if (q) { free(*to); *to = q; } }
        else if (!strcmp(word, "picture")) { char *q = quoted(&v); if (q) set_picture(c, q); free(q); } else if (!strcmp(word, "selected")) c->selected = i; else if (!strcmp(word, "stay")) c->stay = i; else if (!strcmp(word, "step")) c->step = i; else if (!strcmp(word, "columns")) c->columns = i < 1 ? 1 : i > 8 ? 8 : i; else if (!strcmp(word, "pin")) c->pin = i; else if (!strcmp(word, "letters")) c->letters = i;
        else if (!strcmp(word, "rows")) { char *q; while ((q = quoted(&v))) { list_add(c, "%s", q); free(q); } }
        else if (!strcmp(word, "value")) c->value = i; else if (!strcmp(word, "min")) c->min = i; else if (!strcmp(word, "max")) c->max = i; else if (!strcmp(word, "checked")) c->checked = i; else if (!strcmp(word, "visible")) c->visible = i; else if (!strcmp(word, "enabled")) c->enabled = i;
        else if (!strcmp(word, "interval")) c->interval = i < 10 ? 10 : i; else if (!strcmp(word, "fontsize")) c->size = i < 2 ? 2 : i > 26 ? 26 : i; else if (!strcmp(word, "shade")) c->shade = i < 0 ? 0 : i > 255 ? 255 : i; else if (!strcmp(word, "filled")) c->filled = i; else if (!strcmp(word, "heading")) c->heading = i; else if (!strcmp(word, "letterwidth")) c->letter_width = i < 0 ? 0 : i > 100 ? 100 : i; else if (!strcmp(word, "multiline")) c->multiline = i; else if (!strcmp(word, "password")) c->password = i;
        else if (!strcmp(word, "align")) c->align = !strcmp(rest, "center") ? 1 : !strcmp(rest, "right") ? 2 : 0; else if (!strcmp(word, "icon")) c->icon = icon_of(rest); else if (!strcmp(word, "face")) { set_face(c, rest); c->blink = 0; } else if (!strcmp(word, "anchor")) c->anchor = (strstr(v, "left") ? A_LEFT : 0) | (strstr(v, "right") ? A_RIGHT : 0) | (strstr(v, "top") ? A_TOP : 0) | (strstr(v, "bottom") ? A_BOTTOM : 0);
    }
    arrange(f); return f;
}

/* ---- touches and keys ---- */
static int touchable(const Control *c) {
    if (!c->visible || !c->enabled) return 0;
    switch (c->kind) { case K_LABEL: case K_PROGRESS: case K_TIMER: case K_ACTIVITY: case K_CALL: case K_PINDOTS: case K_FACT: case K_RING: case K_CHART: case K_WAVE: case K_SIGNAL: case K_BATTERY: case K_BADGE: case K_LINE: case K_CARD: case K_ICON: case K_PICTURE: case K_FACE: case K_ORCINUS: return c->on_click || c->on_hold || c->on_twice || c->on_press || c->on_release; } return 1;
}
static Control *under(int x, int y) { Form *f = top(); if (f) for (int i = f->count - 1; i >= 0; i--) { Control *c = f->controls[i]; if (here(c) && touchable(c) && x >= c->x && x < c->x + c->w && y >= c->y && y < c->y + c->h) return c; } return NULL; }
static void canvas_touch(Control *c, int down) { c->touch_x = hx - c->x; c->touch_y = hy - c->y; c->touch_down = down; call(c->on_touch, c); }
/* The second finger. A canvas with a Pinch event gets that, and its own touch ends; anything else was not tapped after all. */
static int two_down, pinching; static double two_x, two_y, two_far, two_mx, two_my;
static void pinched(Control *c, double k, double mx, double my, double dx, double dy) { c->pinch = k; c->pinch_x = (int)lround(mx - c->x); c->pinch_y = (int)lround(my - c->y); c->pan_x = (int)lround(dx); c->pan_y = (int)lround(dy); call(c->on_pinch, c); }
static void two_moved(void) {
    Control *c = held; if (!c || c->kind != K_CANVAS || box_on || open_choice) { if (c) moved = 1; return; } dirty = 1; c->touch2_x = (int)two_x - c->x; c->touch2_y = (int)two_y - c->y; c->touch2_down = two_down;
    if (!c->on_pinch) { canvas_touch(c, 1); return; }
    double far = fmax(hypot(two_x - hx, two_y - hy), 60), mx = (two_x + hx) / 2., my = (two_y + hy) / 2.; if (!pinching) { canvas_touch(c, 0); if (held != c) return; pinching = 1; two_far = far; two_mx = mx; two_my = my; return; }
    double k = far / two_far, dx = mx - two_mx, dy = my - two_my; if (fabs(dx) < 1) dx = 0; if (fabs(dy) < 1) dy = 0; if (!dx && !dy && fabs(k - 1) < .002) return; two_far = far; if (dx) two_mx = mx; if (dy) two_my = my; pinched(c, k, mx, my, dx, dy);
}
static void two_gone(int finger_stays) { if (!two_down) return; two_down = 0; Control *c = held; if (c && c->kind == K_CANVAS) { c->touch2_down = 0; if (finger_stays && (pinching || !c->on_pinch)) canvas_touch(c, 1); } pinching = 0; }
static void feel(const char *how) { if (phone) say("feel %s\n", how); }   /* the shell's sound and tap */
/* A list clicks as its rows pass, under the finger or gliding, as the shell's own do. */
static void detent(const Control *c) {
    static const Control *who; static int row; if (c->kind != K_LIST) return; int r = (int)floor(c->scroll / ROW); if (who == c && r != row) feel("detent"); who = c; row = r;
}
/* A finger that stays where it is for half a second: the thing is held, and not tapped. */
static double down_at, tapped_at; static int hold_off, tapped_row; static Control *tapped_last;   /* hold_off 1: it has moved, 2: it was held */
static double holding(double now) {
    Control *c = held; if (!c || !c->on_hold || hold_off || moved || two_down) return now + 60; if (now < down_at + .5) return down_at + .5;
    hold_off = 2; if (tapped_on(c, sx, sy)) { feel("select"); call(c->on_hold, c); } return now;
}
static void go_back(void) {   /* the arrow, or the swipe */
    Form *f = top(); if (f && f->on_back) { f->keep_open = 0; f->on_back(f); dirty = 1; int stays = f->keep_open || f != top(); f->keep_open = 0; if (stays) return; }
    if (phone && depth == 1) say("leave\n"); else close_form();
}
/* Which form is on the screen now, and how big that is. */
static void watch_form(void) {
    static Form *was; static int w, h; if (designing) return; Form *f = unseen ? NULL : top(), *old = was;
    if (f != was) { was = f; w = W; h = H; if (old && old->on_hidden) old->on_hidden(old); if (f && f == top() && f->on_shown) f->on_shown(f); dirty = 1; }
    else if (f && (w != W || h != H)) { w = W; h = H; if (f->on_resized) f->on_resized(f); dirty = 1; }
}
static void watch_list(Control *c) {   /* it was moved, by a finger or by code */
    if (c->scroll == c->scroll_was) return; c->scroll_was = c->scroll; double most = list_most(c); int end = most > 0 && c->scroll >= most - 1 && c->end_was != most; if (end) c->end_was = most; else if (c->scroll < most - ROW) c->end_was = 0;
    if (c->on_scrolled) { c->row = row_here(c, c->x + 1, c->y + 1); call(c->on_scrolled, c); } if (end) call(c->on_end, c);
}
static void touch(int what, int x, int y) {   /* 0 down, 1 move, 2 up, 3 taken away */
    Control *c; dirty = 1; x = (int)(x / Z); y = (int)(y / Z); if (what == 0) { down_x = page_x; down_y = page_y; } if (!box_on && !open_choice) { x += down_x; y += down_y; } if (box_on) { if (what == 0 || what == 1) box_held = box_button(x, y); else { int i = box_held; box_held = 0; if (what == 2 && i) feel("select"), box_close(i); } return; } if (open_choice) { choice_touch(what, x, y); if (!open_choice) feel("select"); return; }
    if (what == 0) { hold_off = 0; down_at = seconds(); hx = sx = last_y = x; hy = sy = y; last_y = y; last_t = seconds(); moved = 0; Form *f = top(); back_held = depth > 1 && f && headed(f) && (phone && W > H ? x - down_x > 200 && x - down_x < 480 && y - down_y < 110 : x - down_x < 150 && y - down_y > 100 && y - down_y < 220); held = c = back_held || (f && down_y > 0 && headed(f) && y - down_y < HEAD_END) ? NULL : under(x, y); if (!c) return; c->held = 1; if (c->on_press) { call(c->on_press, c); if (held != c) return; }   /* the cursor stays where it is: only its own key, the back swipe, Home and Bixby put the keyboard away */ if (drags(c->kind)) drag_to(c, x, y, 1); else if (scrolls(c->kind)) { scroll0 = c->scroll; moved = fabs(c->speed) > 60; c->speed = 0; }   /* a finger that stops the list presses nothing */ else if (c->kind == K_CANVAS) canvas_touch(c, 1); return; }
    c = held; if (what == 1) { hx = x; hy = y; if (!hold_off && (two_down || abs(x - sx) > 25 || abs(y - sy) > 25)) hold_off = 1; if (back_held && (abs(x - sx) > 90 || abs(y - sy) > 90)) back_held = 0; if (!c) return; if (two_down && c->kind == K_CANVAS && c->on_pinch) { two_moved(); return; }
        if (drags(c->kind)) drag_to(c, x, y, 0); else if (c->kind == K_CANVAS) canvas_touch(c, 1); else if (scrolls(c->kind)) { if (abs(y - sy) > 8) moved = 1; if (moved) { double most = list_most(c), now = seconds(), dt = now - last_t; c->scroll = scroll0 + sy - y; c->scroll = c->scroll < 0 ? 0 : c->scroll > most ? most : c->scroll; if (dt > .002) { if (dt < .2) c->speed = .4 * c->speed + .6 * (last_y - y) / dt; last_y = y; last_t = now; } detent(c); } }
        else moved = !(x >= c->x - 30 && x < c->x + c->w + 30 && y >= c->y - 30 && y < c->y + c->h + 30); return; }
    two_gone(0); int was_back = back_held, was_moved = moved; if (c && c->kind == K_CANVAS) { canvas_touch(c, 0); } if (held != c) return; Form *f = top(); letgo(); if (what == 3 || hold_off == 2 || f != top()) return; if (was_back) { feel("back"); go_back(); return; } if (!c || was_moved) { if (c && scrolls(c->kind) && seconds() - last_t > .1) c->speed = 0; return; }
    int was = turn_ask, on = c->checked; tapped(c, x, y); if (c->kind != K_TEXTBOX && c->kind != K_CANVAS && c->kind != K_LABEL && depth) feel(turn_ask != was && turn_ask ? turn_ask > 0 ? "open" : "back" : c->kind == K_SWITCH || c->kind == K_TOGGLE || c->kind == K_CHECK ? on ? "toggle_off" : "toggle_on" : c->kind == K_KEYPAD ? "key" : "select");
    if (!c->on_twice || hold_off || f != top()) return; double now = seconds(); if (tapped_last == c && tapped_row == c->row && now - tapped_at < .4) { tapped_last = NULL; call(c->on_twice, c); } else { tapped_last = c; tapped_row = c->row; tapped_at = now; }
}
static void typed(const char *s) {
    Control *c = focus; if (!c || !*s) return; size_t a = strlen(c->text), b = strlen(s); if (a + b > 60000) return; char *n = malloc(a + b + 1); if (!n) return; if (caret > a) caret = a;
    memcpy(n, c->text, caret); memcpy(n + caret, s, b); memcpy(n + caret + b, c->text + caret, a - caret + 1); free(c->text); c->text = n; caret += b; dirty = 1; call(c->on_changed, c);
}
static void pressed(const char *k) {
    Control *c = focus; if (!c || caret_key(c, k)) return; size_t to;
    if (!strcmp(k, "backspace")) { if (caret) { to = caret_prev(c->text, caret); caret_cut(c, to, caret); dirty = 1; call(c->on_changed, c); } }
    else if (!strcmp(k, "delete")) { if (c->text[caret]) { to = caret; caret_cut(c, to, caret_next(c->text, to)); dirty = 1; call(c->on_changed, c); } }
    else if (!strcmp(k, "enter")) { if (c->multiline) typed("\n"); else call(c->on_enter ? c->on_enter : c->on_click, c); }   /* Click: what it was called before */
}

/* ---- the loop ---- */
static char *shared; static size_t shared_size; static int picture;
static uint32_t *page, *before; static Piece before_piece[PIECES]; static int before_pieces, turning, turn_dir, drawn; static double turn_from, turn_next;
static uint8_t *page_map, *before_map;   /* which squares of 16 dots have something in or beside them: most of a page is black */
static void turn_over(void) { free(page); free(before); free(page_map); free(before_map); page_map = before_map = NULL; page = before = NULL; turning = 0; }
static int screen(int w, int h) {
    if (w < 100 || h < 100 || w > 4000 || h > 4000) return 0; const char *p = getenv("O2APP_FRAME"); size_t n = (size_t)w * h * 8; int fd = p ? open(p, O_RDWR | O_CREAT | O_CLOEXEC, 0600) : -1; if (fd < 0) return 0;
    off_t was = lseek(fd, 0, SEEK_END); if (was < (off_t)n && ftruncate(fd, (off_t)n)) {   /* never smaller: the old picture may still be being read */
        close(fd); return 0; } if (shared) munmap(shared, shared_size); shared = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0); close(fd); if (shared == MAP_FAILED) { shared = NULL; return 0; }
    shared_size = n; PW = w; PH = h; W = (int)(w / Z); H = (int)(h / Z); turn_over(); drawn = 0; for (int i = 0; i < depth; i++) arrange(stack[i]); dirty = 1; return 1;
}
static int sizes;
static int phone_screen(int w, int h, double z) {
    sizes = (sizes + 1) & 255; list_waits = 0;
    if (w < 100 || h < 100 || w > 8192 || h > 8192 || z < .2 || z > 8) return 0; PW = w; PH = h; Z = z; W = (int)(w / z + .5); H = (int)(h / z + .5); drawn = 0;
    for (int i = 0; i < depth; i++) arrange(stack[i]); dirty = 1; return 1;
}
/* ---- one page turning into the next, as the shell does it (o2-gles.h there): the old one swings
 * away about the left edge, the new one swings in, the top first. Forward one way, back the other. */
#define TURN_OUT .16
#define TURN_IN .28
#define TURN_SPREAD .12
#define MAP_W (PW / 16 + 3)
static uint8_t *map_of(const uint32_t *from) {
    int mw = MAP_W, mh = PH / 16 + 3; uint8_t *m = calloc((size_t)mw * mh, 1); if (!m) return NULL;
    for (int y = 0; y < PH; y++) { const uint32_t *r = from + (size_t)y * PW; for (int c = 0; c * 16 < PW; c++) { int e = c * 16 + 16 < PW ? c * 16 + 16 : PW; uint32_t o = 0; for (int x = c * 16; x < e; x++) o |= r[x]; if (o & 0xffffff) { uint8_t *t = m + (size_t)(y / 16) * mw + c; for (int j = 0; j < 3; j++) t[j * mw] = t[j * mw + 1] = t[j * mw + 2] = 1; } } }
    return m;   /* square x, y is at x + 1, y + 1 */
}
static void swing(const uint32_t *from, const uint8_t *map, uint32_t *to, const Piece *q, double deg, double light) {
    static int32_t sx[8193], up[8193]; double a = deg * M_PI / 180, c = cos(a), s = sin(a), d = 1.6 * PW, cy = (q->y0 + q->y1) / 2., big = 0; unsigned l = (unsigned)(light * 256);
    double e0 = q->x0 * c * d / (d + q->x0 * s), e1 = q->x1 * c * d / (d + q->x1 * s); int x0 = (int)floor(e0), x1 = (int)ceil(e1); if (x0 < 0) x0 = 0; if (x1 > PW) x1 = PW; if (x0 >= x1 || !l) return;
    for (int x = x0; x < x1; x++) { double at = (x + .5) * d / (d * c - (x + .5) * s), k = (d + at * s) / d; up[x] = (int32_t)(k * 65536); if (at < q->x0 || at >= q->x1 || k < .05) { sx[x] = -1; continue; } sx[x] = (int32_t)(fmax(at - .5, q->x0) * 256); up[x] = (int32_t)(k * 65536); if (1 / k > big) big = 1 / k; }
    int y0 = (int)floor(cy - (cy - q->y0) * big), y1 = (int)ceil(cy + (q->y1 - cy) * big); if (y0 < 0) y0 = 0; if (y1 > PH) y1 = PH; int64_t mid = (int64_t)(cy * 65536);
    for (int y = y0; y < y1; y++) { uint32_t *out = to + (size_t)y * PW; int64_t off = (int64_t)((y + .5 - cy) * 65536);
        for (int x = x0, x2; x < x1; x = x2) { x2 = x + 8 < x1 ? x + 8 : x1; int a = sx[x] < 0 ? q->x0 : sx[x] >> 8, b = sx[x2 - 1] < 0 ? q->x1 - 1 : sx[x2 - 1] >> 8, iv = (int)((mid + (off * up[x < x1 - 1 && sx[x] < 0 ? x + 1 : x] >> 16)) >> 20), any = !map; if (iv < 0 || iv > PH / 16) iv = iv < 0 ? 0 : PH / 16;
            if (map) for (int j = a >> 4; j <= b >> 4 && !any; j++) any = map[(size_t)(iv + 1) * MAP_W + j + 1]; if (!any) continue;
          for (; x < x2; x++) { if (sx[x] < 0) continue; int64_t v = mid + (off * up[x] >> 16) - 32768; if (v < (int64_t)q->y0 << 16) { if (v < ((int64_t)q->y0 << 16) - 32768) continue; v = (int64_t)q->y0 << 16; }
            int iy = (int)(v >> 16), ix = sx[x] >> 8; if (iy >= q->y1) continue; const uint32_t *m = from + (size_t)iy * PW + ix, *n = iy + 1 < q->y1 ? m + PW : m; int r = ix + 1 < q->x1; uint32_t A = m[0], B = m[r], C = n[0], D = n[r]; if (!((A | B | C | D) & 0xffffff)) continue;
            unsigned fx = sx[x] & 255, fy = v >> 8 & 255, wd = fx * fy >> 8, wb = fx - wd, wc = fy - wd, wa = 256 - fx - fy + wd;
            uint32_t rb = ((A & 0xff00ff) * wa + (B & 0xff00ff) * wb + (C & 0xff00ff) * wc + (D & 0xff00ff) * wd) >> 8 & 0xff00ff, gr = ((A >> 8 & 255) * wa + (B >> 8 & 255) * wb + (C >> 8 & 255) * wc + (D >> 8 & 255) * wd) >> 8;
            out[x] = 0xff000000u | ((rb * l >> 8) & 0xff00ff) | ((gr * l >> 8) << 8); } } }
}
/* The next picture into `to`. `last`: the one before it, `fresh`: something on the page has changed. */
static void draw_next(uint32_t *to, const uint32_t *last, int fresh) {
    size_t n = (size_t)PW * PH * 4; double now = seconds();
    if (turn_ask) { int ask = turn_ask; turn_ask = 0;
        if (drawn && !designing && !box_on) { uint32_t *keep = malloc(n), *mine = page ? page : malloc(n); if (keep && mine) { memcpy(keep, turning ? page : last, n); free(before_map); before_map = map_of(keep); free(before); before = keep; page = mine; memcpy(before_piece, piece, sizeof piece); before_pieces = pieces; turning = fresh = 1; turn_dir = ask; turn_from = now; } else { free(keep); if (mine != page) free(mine); } } }
    if (turning && (box_on || open_choice || now - turn_from >= TURN_OUT + TURN_IN + 2 * TURN_SPREAD)) turn_over(), fresh = 1;
    drawn = 1; if (!turning) { px = to; draw_form(top()); VX = VY = 0; clip_all(); draw_toast(); return; }
    if (fresh) { px = page; draw_form(top()); free(page_map); page_map = map_of(page); if (turn_from == now) turn_from = now = seconds(); }   /* getting ready is not a part of the motion */
    double t = now - turn_from; int in = t >= TURN_OUT + TURN_SPREAD; if (in) t -= TURN_OUT + TURN_SPREAD;
    const Piece *q = in ? piece : before_piece; int k = in ? pieces : before_pieces; for (size_t i = 0; i < n / 4; i++) to[i] = 0xff000000u;
    for (int i = 0; i < k; i++) { double a = (t - (q[i].y0 + q[i].y1) / 2. / PH * TURN_SPREAD) / (in ? TURN_IN : TURN_OUT); a = a < 0 ? 0 : a > 1 ? 1 : a; double e = in ? 1 - (1 - a) * (1 - a) * (1 - a) : a * a * a; swing(in ? page : before, in ? page_map : before_map, to, &q[i], turn_dir * (in ? 70 * (1 - e) : 80 * e), in ? e : 1 - e); }
}
static int can_show(void) { return top() && (phone ? drawn >= 0 && !unseen && !list_waits : shared != NULL); }
static void show(int fresh) {
    if (!phone) { const uint32_t *last = (uint32_t *)(shared + (picture ? shared_size / 2 : 0)); picture ^= 1; draw_next((uint32_t *)(shared + (picture ? shared_size / 2 : 0)), last, fresh); say("frame %d %d %d\n", picture, PW, PH); return; }
    if (box_due) { box_due = 0; say("ask %s\t%s\n", box_words, box); }
    if (turn_ask && drawn) say("turn %d\n", turn_ask); turn_ask = 0; drawn = 1; list_n = 0; clip_all(); int all[4] = {clip_x0, clip_y0, clip_x1, clip_y1}; memcpy(list_clip, all, sizeof all); wide_said = 1; draw_form(top()); VX = VY = 0;
    static uint32_t part[8001]; for (int at = 0; at < list_n || !at;) { int k = list_n - at < 8000 ? list_n - at : 8000; memcpy(part, (char[]){'L', at + k >= list_n ? '1' : '0', (char)sizes, 0}, 4); memcpy(part + 1, list + at, (size_t)k * 4); if (send(out_fd, part, (size_t)(k + 1) * 4, MSG_NOSIGNAL) < 0 && errno != EINTR) { leaving = 1; return; } at += k; if (!k) break; }
    list_waits = 1;
}
static char buf[262144]; static size_t have;
static void hear(char *l) {
    int a, b, z; if (sscanf(l, "size %d %d %d", &a, &b, &z) == 3 && phone) phone_screen(a, b, z / 1000.); else if (sscanf(l, "size %d %d %d", &a, &b, &z) >= 2) { if (sscanf(l, "size %*d %*d %d", &z) == 1 && z > 100) Z = z / 1000.; screen(a, b); }
    else if (!strcmp(l, "drawn")) list_waits = 0; else if (sscanf(l, "answer %d", &a) == 1) box_close(a); else if (sscanf(l, "seen %d", &a) == 1) { unseen = !a; list_waits = 0; dirty = 1; } else if (sscanf(l, "cover %d %d %d", &cover[0], &cover[1], &cover[2]) == 3) dirty = 1; else if (!strcmp(l, "unfocus")) focus_on(NULL); else if (sscanf(l, "down %d %d", &a, &b) == 2) touch(0, a, b); else if (sscanf(l, "move %d %d", &a, &b) == 2) touch(1, a, b); else if (sscanf(l, "two %d %d", &a, &b) == 2) { two_x = a / Z + down_x; two_y = b / Z + down_y; two_down = 1; two_moved(); } else if (!strcmp(l, "one")) two_gone(1); else if (!strncmp(l, "gps ", 4)) gps_refused(); else if (!strncmp(l, "opened ", 7)) { if (note_opened) note_opened(l + 7); dirty = 1; } else if (sscanf(l, "up %d %d", &a, &b) == 2) touch(2, a, b); else if (!strcmp(l, "cancel")) touch(3, 0, 0);
    else if (sscanf(l, "wheel %d %d", &a, &b) == 2) { char *r = strrchr(l, ' '); Control *c = under((int)(a / Z) + page_x, (int)(b / Z) + page_y); if (c && scrolls(c->kind) && r && !held && !box_on) { double most = list_most(c), to = c->scroll + atoi(r); c->speed = 0; c->scroll = to < 0 ? 0 : to > most ? most : to; dirty = 1; } else if (c && c->kind == K_CANVAS && c->on_pinch && c->enabled && r && !held && !box_on) { dirty = 1; pinched(c, pow(2, -atoi(r) / 400.), a / Z + page_x, b / Z + page_y, 0, 0); } }
    else if (!strncmp(l, "text ", 5)) typed(l + 5); else if (!strncmp(l, "press ", 6)) pressed(l + 6); else if (!strncmp(l, "media ", 6)) med_heard(l + 6); else if (!strncmp(l, "call ", 5)) call_heard(l + 5); else if (!strcmp(l, "back")) { if (open_choice) choice_shut(), dirty = 1; else if (box_on) box_close(0); else go_back(); } else if (!strcmp(l, "quit")) { while (depth) close_form(); leaving = 1; }
}
static int take(void) {   /* 0: whoever shows us is gone */
    if (phone) { ssize_t n; int any = 0; while ((n = recv(in_fd, buf, sizeof buf - 1, MSG_DONTWAIT)) > 0) { buf[n] = 0; hear(buf); any = 1; if (leaving) break; } return any || (n < 0 && (errno == EAGAIN || errno == EINTR)); }
    ssize_t n = read(in_fd, buf + have, sizeof buf - 1 - have); if (n <= 0) return n < 0 && errno == EINTR; have += (size_t)n; buf[have] = 0; char *at = buf, *nl;
    while ((nl = memchr(at, '\n', have - (size_t)(at - buf)))) {
        if (designing && !strncmp(at, "folder ", 7)) { *nl = 0; snprintf(picture_folder, sizeof picture_folder, "%s", at + 7); at = nl + 1; continue; } int bytes; if (designing && sscanf(at, "form %d", &bytes) == 1) { size_t left = have - (size_t)(nl + 1 - buf); if (bytes < 0 || bytes > (int)sizeof buf - 100) return 0; if (left < (size_t)bytes) break; char *t = strndup(nl + 1, (size_t)bytes); Form *f = o2_form_read(t, NULL); free(t); if (depth) free_form(stack[0]); stack[0] = f; depth = 1; arrange(f); dirty = 1; at = nl + 1 + bytes; continue; }
        *nl = 0; hear(at); at = nl + 1; if (leaving) break;
    }
    have -= (size_t)(at - buf); memmove(buf, at, have); if (have == sizeof buf - 1) have = 0; return 1;
}
static double moving(double now) {   /* timers, lists still rolling, busy dots. When to come back */
    double next = now + 60; Form *f = top(); static double was; double dt = now - was; was = now; if (dt > .1) dt = .016; if (!f || designing) return next; next = fmin(next, holding(now)); if (f != top()) return now;
    for (int i = 0; i < f->count && f == top(); i++) { Control *c = f->controls[i];
        if (c->kind == K_TIMER && c->enabled) { if (now >= c->next) { c->next = now + c->interval / 1000.; call(c->on_tick, c); } if (c->next < next) next = c->next; }
        else if (unseen) continue; else if (c->kind == K_LYRICS && c != held && !c->speed && c->goal != c->selected + 1) { double to = lyric_goal(c); c->scroll += (to - c->scroll) * (1 - exp(-dt * 9)); if (fabs(to - c->scroll) < 1) { c->scroll = to; c->goal = c->selected + 1; } dirty = 1; next = fmin(next, now + (phone ? .1 : .016)); }
        else if (scrolls(c->kind) && c->speed && c != held) { double most = list_most(c); c->scroll += c->speed * dt; c->speed *= exp(-dt * 2.5); if (c->scroll < 0 || c->scroll > most) { c->scroll = c->scroll < 0 ? 0 : most; c->speed = 0; } if (fabs(c->speed) < 5) c->speed = 0; detent(c); dirty = 1; if (c->speed) next = fmin(next, now + (phone ? .1 : .016)); }   /* on the phone "drawn" wakes it: a step for every picture shown */
        else if (c->kind == K_ORCINUS && c->visible) { double at = orc_tick(c, now); if (at < next) next = at; }
        else if (c->kind == K_PROGRESS && c->value < 0 && c->visible) { dirty = 1; next = fmin(next, now + .033); } }
    for (int i = 0; i < f->count && f == top(); i++) if (scrolls(f->controls[i]->kind) && (f->controls[i]->on_scrolled || f->controls[i]->on_end)) watch_list(f->controls[i]);
    if (room_moves && !unseen) { dirty = 1; next = fmin(next, now + .1); }   /* "drawn" wakes it sooner */
    if (toast_until) { if (now >= toast_until) toast_until = 0, dirty = 1; else next = fmin(next, toast_until); }
    return next;
}
#include "falls.h"
static void asked(int s) { (void)s; leaving = 1; }
double (*o2_also)(double now);   /* C#: what waits with await. When to come back */
int o2_run(Form *first) {
    const char *e = getenv("O2APP_IN"); if (e) in_fd = atoi(e); e = getenv("O2APP_OUT"); if (e) out_fd = atoi(e); signal(SIGPIPE, SIG_IGN); struct sigaction end = {.sa_handler = asked}; sigaction(SIGTERM, &end, NULL); setvbuf(stdout, NULL, _IOLBF, 0); fcntl(in_fd, F_SETFD, FD_CLOEXEC); fcntl(out_fd, F_SETFD, FD_CLOEXEC);
    if ((e = getenv("O2APP_SOCK"))) {
        struct sockaddr_un a = {.sun_family = AF_UNIX}; snprintf(a.sun_path, sizeof a.sun_path, "%s", e); in_fd = out_fd = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0); phone = unseen = 1; int big = 1 << 19; setsockopt(in_fd, SOL_SOCKET, SO_RCVBUF, &big, sizeof big);
        if (connect(in_fd, (void *)&a, sizeof a)) { fprintf(stderr, "the O2RCA shell does not answer: %s\n", strerror(errno)); return 1; }
        const char *id = getenv("O2APP_ID"), *try = getenv("O2APP_TRY"), *name = getenv("O2APP_NAME"); say("hello %s %d %s\n", id ? id : "app", try && *try == '1', name ? name : id ? id : "app"); }
    designing = !first; if (first) { hold_for_debugger(); catch_falls(); watched(1); } world_begins(); if (first) show_form(first);
    while (!leaving) { lent_back(); watch_form(); double now = seconds(), next = med_tick(now, moving(now)); call_round(); full_round(); way_round(); if (o2_also) next = fmin(next, o2_also(now)); if (leaving) break; if ((dirty || (turning && now >= turn_next)) && can_show()) { int fresh = dirty; dirty = 0; turn_next = now + .0155; show(fresh); } if (dirty && can_show()) next = now; if (turning && can_show()) next = fmin(next, turn_next); int ms = (int)ceil((next - seconds()) * 1000); struct pollfd p[2] = {{in_fd, POLLIN, 0}, {bell, POLLIN, 0}}; watched(0); int r = poll(p, 2, ms < 0 ? 0 : ms); watched(1); if (r > 0 && p[1].revents) world_said(); if (leaving) break; if (r > 0 && p[0].revents && !take()) { while (depth) close_form(); break; } if (r < 0 && errno != EINTR) break; }
    while (depth) close_form(); watch_form(); call_off(); world_ends(); say("bye\n"); return 0;
}
