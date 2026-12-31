/* The controls that came from the shell's own pages, drawn as they are there. Part of o2app.c. */
#define SEEN(c) int ox0 = clip_x0, oy0 = clip_y0, ox1 = clip_x1, oy1 = clip_y1; clip_to((c)->x, (c)->y, (c)->w, (c)->h)
#define UNSEEN clip_x0 = ox0, clip_y0 = oy0, clip_x1 = ox1, clip_y1 = oy1
static double part(const Control *c) { int span = c->max > c->min ? c->max - c->min : 1; double k = (double)(c->value - c->min) / span; return k < 0 ? 0 : k > 1 ? 1 : k; }
static void middle(int cx, int y, int w, int size, const char *s, Colour c) { size = fit(size, s, w); words(cx - words_width(size, s) / 2, y, size, s, c); }

void set_picture(Control *c, const char *name) { free(c->picture); c->picture = strdup(name ? name : ""); dirty = 1; }

/* ---- what things hold ---- */
void set_sub(Control *c, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); free(c->sub); c->sub = s; dirty = 1; }
void chart_clear(Control *c) { c->points = 0; dirty = 1; }
void chart_add(Control *c, double v) {
    if (c->points >= 2000) { memmove(c->data, c->data + 1, 1999 * sizeof *c->data); c->points = 1999; }
    if (c->points >= c->room) { int n = c->room ? c->room * 2 : 64; double *d = realloc(c->data, (size_t)n * sizeof *d); if (!d) return; c->data = d; c->room = n; } c->data[c->points++] = v; dirty = 1;
}
static double tall(const Control *c);
static double list_most(const Control *c) { double m = tall(c) - c->h; return m > 0 ? m : 0; }
static int at_end(const Control *c) { return c->scroll >= list_most(c) - 60; }
static void add_row(Control *c, char *s) { if (c->count >= 3000) { free(c->items[0]); memmove(c->items, c->items + 1, (size_t)(c->count - 1) * sizeof *c->items); c->count--; } char **n = realloc(c->items, (size_t)(c->count + 1) * sizeof *n); if (!n) { free(s); return; } c->items = n; n[c->count++] = s; dirty = 1; }
void bar_add(Control *c, double v, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); chart_add(c, v); add_row(c, s); }
void log_add(Control *c, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a), *n; va_end(a); int stay = c->scroll < list_most(c) - 60; for (char *at = s; at; at = n) { n = strchr(at, '\n'); if (n) { *n++ = 0; if (!*n) n = NULL; } add_row(c, strdup(at)); } free(s); if (!stay) c->scroll = list_most(c); }
void chat_add(Control *c, int mine, const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a), *t = NULL; va_end(a); int stay = !at_end(c); if (asprintf(&t, "%c%s", mine ? '>' : '<', s) >= 0) add_row(c, t); free(s); if (!stay) c->scroll = list_most(c); }

/* ---- lists of every sort: how high one row is ---- */
static int scrolls(int k) { return k == K_LIST || k == K_RADIO || k == K_GRID || k == K_CHAT || k == K_LOG || k == K_LYRICS || k == K_DRAWLIST; }
static int columns(const Control *c) { return c->columns > 0 ? c->columns : 2; }
static int cell(const Control *c) { return (c->w - (columns(c) - 1) * 16) / columns(c); }
static int bubble(const Control *c, const char *s, int *wide) {   /* a message: its height, and how wide it is */
    int most = c->w * 84 / 100 - 52, w = 0; const char *at = s + 1; while (*at) { size_t n = strcspn(at, "\n"); int q = (int)letters(0, 0, c->size, at, n, 0, 0) + 1; if (q > w) w = q; at += n; if (*at) at++; }
    *wide = (w < most ? w : most) + 52; return paragraph(0, 0, most, 200, c->size, 0, s + 1, 0, 0) + 46;
}
static int log_line(const Control *c) { return c->size * 8 + 8; }
static int lyric(const Control *c, int i) { return paragraph(0, 0, c->w, 9, c->size, 0, c->items[i], 0, 0) + 30; }
/* The list whose rows the app draws itself: as many as it says, each as high as it says. */
static void row_heights(Control *c) { if (c->rows_at) return; if (!(c->rows_at = malloc((size_t)(c->count + 1) * sizeof *c->rows_at))) return; double y = 0; for (int i = 0; i < c->count; i++) { c->rows_at[i] = y; c->row = i; c->row_h = c->interval; if (c->on_measure) c->on_measure(c); y += c->row_h > 0 ? c->row_h : 0; } c->rows_at[c->count] = y; }
void set_count(Control *c, int n) { int end = c->rows_at && c->stay && at_end(c); if (c->kind == K_DRAWLIST) { for (int i = 0; i < c->count && c->items; i++) free(c->items[i]); free(c->items); c->items = NULL; } c->count = n < 0 ? 0 : n; int first = !c->rows_at; free(c->rows_at); c->rows_at = NULL; if (c->w > 0) { double m = list_most(c); if (end || (first && c->stay) || c->scroll > m) c->scroll = m; } dirty = 1; }
void scroll_to(Control *c, int row) { if (c->kind != K_DRAWLIST) { c->scroll = row * (double)ROW; } else { row_heights(c); if (c->rows_at && row >= 0 && row <= c->count) c->scroll = c->rows_at[row]; } double m = list_most(c); if (c->scroll > m) c->scroll = m; if (c->scroll < 0) c->scroll = 0; c->speed = 0; dirty = 1; }
static int row_under(const Control *c, double at) { int a = 0, b = c->count; while (a < b) { int m = (a + b) / 2; if (c->rows_at[m + 1] <= at) a = m + 1; else b = m; } return a; }
static double tall(const Control *c) {
    if (c->kind == K_DRAWLIST) { row_heights((Control *)c); return c->rows_at ? c->rows_at[c->count] : 0; }
    double h = 0; int w; switch (c->kind) { case K_GRID: return (c->count + columns(c) - 1) / columns(c) * (cell(c) + 16.) - 16; case K_LOG: for (int i = 0; i < c->count; i++) h += paragraph(0, 0, c->w - 32, 50, c->size, 0, *c->items[i] ? c->items[i] : " ", 0, 0) + 2; return h + 24;
    case K_CHAT: for (int i = 0; i < c->count; i++) h += bubble(c, c->items[i], &w) + 14; return h; case K_LYRICS: for (int i = 0; i < c->count; i++) h += lyric(c, i); return h; default: return (double)c->count * ROW; }
}
static int item_at(const Control *c, int x, int y) {
    double at = y - c->y + c->scroll; int w; if (at < 0) return -1;
    if (c->kind == K_GRID) { int s = cell(c) + 16, k = (x - c->x) / s; if (k >= columns(c)) k = columns(c) - 1; int i = (int)(at / s) * columns(c) + k; return i < c->count ? i : -1; }
    if (c->kind == K_CHAT || c->kind == K_LYRICS) { for (int i = 0; i < c->count; i++) { at -= c->kind == K_CHAT ? bubble(c, c->items[i], &w) + 14 : lyric(c, i); if (at < 0) return i; } return -1; }
    if (c->kind == K_DRAWLIST) { row_heights((Control *)c); return c->rows_at && at < c->rows_at[c->count] ? row_under(c, at) : -1; }
    int i = (int)(at / ROW); return i < c->count ? i : -1;
}
/* The same for one with few rows, which stand at its lower edge. */
static int row_here(const Control *c, int x, int y) { double over = (c->kind == K_DRAWLIST && c->stay) || c->kind == K_CHAT ? c->h - tall(c) : 0; return item_at(c, x, y - (int)(over > 0 ? over : 0)); }
static double lyric_goal(const Control *c) { if (c->selected < 0) return 0; double y = 0; for (int i = 0; i < c->selected && i < c->count; i++) y += lyric(c, i); y -= c->h / 3.; double m = list_most(c); return y < 0 ? 0 : y > m ? m : y; }

/* ---- keys ---- */
static const char *const pad_keys[12] = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"}, *const pad_letters[12] = {"", "abc", "def", "ghi", "jkl", "mno", "pqrs", "tuv", "wxyz", "", "+", ""};
static int pad_at(const Control *c, int x, int y) { int a = (x - c->x) * 3 / (c->w > 0 ? c->w : 1), b = (y - c->y) * 4 / (c->h > 0 ? c->h : 1); return x < c->x || y < c->y || a > 2 || b > 3 ? -1 : b * 3 + a; }
static int third_at(const Control *c, int x) { int i = (x - c->x) * 3 / (c->w > 0 ? c->w : 1); return i < 0 ? 0 : i > 2 ? 2 : i; }

/* ---- colour ---- */
static Colour hsl(double h, double s, double l) { double q = l < .5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q; int v[3]; for (int i = 0; i < 3; i++) { double t = h + (1 - i) / 3.; t -= floor(t); double x = t < 1 / 6. ? p + (q - p) * 6 * t : t < .5 ? q : t < 2 / 3. ? p + (q - p) * (2 / 3. - t) * 6 : p; v[i] = (int)(x * 255 + .5); } return rgb(v[0], v[1], v[2]); }
static void to_hsl(Control *c) {   /* set by code, or just made */
    int v = c->value & 0xffffff; if (c->known == v + 1) return; c->known = v + 1; double r = (v >> 16) / 255., g = (v >> 8 & 255) / 255., b = (v & 255) / 255., a = fmax(r, fmax(g, b)), z = fmin(r, fmin(g, b)), d = a - z; c->hue[2] = (a + z) / 2; if (d < 1e-6) { c->hue[1] = 0; return; }
    c->hue[1] = c->hue[2] > .5 ? d / (2 - a - z) : d / (a + z); double h = a == r ? (g - b) / d : a == g ? 2 + (b - r) / d : 4 + (r - g) / d; h /= 6; c->hue[0] = h - floor(h);
}

/* ---- dragging ---- */
static int drags(int k) { return k == K_SLIDER || k == K_SEEK || k == K_BLOCKS || k == K_COLOUR; }
static void drag_to(Control *c, int x, int y, int first) {
    int was = c->value, left = c->x, w = c->w; dirty = 1;
    if (c->kind == K_COLOUR) { to_hsl(c); if (first) { c->grip = (y - c->y) * 3 / (c->h > 0 ? c->h : 1); if (c->grip > 2) c->grip = 2; } double k = (double)(x - left - 13) / (w > 26 ? w - 26 : 1); c->hue[c->grip] = k < 0 ? 0 : k > 1 ? 1 : k; c->value = (int)(hsl(c->hue[0], c->hue[1], c->hue[2]) & 0xffffff); c->known = c->value + 1; if (c->value != was) call(c->on_changed, c); return; }
    if (c->kind == K_BLOCKS) { if (c->icon >= 0) left += c->h + 24, w -= c->h + 24; if (first) { int i = (int)floor((x - left) * 10. / (w > 0 ? w : 1)) + 1; i = i < 0 ? 0 : i > 10 ? 10 : i; if (x < left) return; c->value = c->min + (c->max - c->min) * i / 10; if (c->value != was) call(c->on_changed, c); return; } }
    double k = (double)(x - left - 10) / (w > 20 ? w - 20 : 1); k = k < 0 ? 0 : k > 1 ? 1 : k; c->value = c->min + (int)lround(k * (c->max - c->min)); if (c->value != was && c->kind != K_SEEK) call(c->on_changed, c);
}

/* ---- the open drop-down, over everything ---- */
static Control *open_choice; static double choice_scroll, choice_from; static int choice_y, choice_moved;
static void choice_shut(void) { Control *c = open_choice; open_choice = NULL; if (c) call(c->on_shut, c); }
/* In what the keyboard leaves free. */
static void choice_place(int *x, int *w, int *y, int *h) {
    int left = (int)(cover[0] / Z), right = W - (int)(cover[1] / Z), high = H - (int)(cover[2] / Z), all = open_choice->count * ROW, most = high - 200; if (most < ROW) most = ROW;
    *x = left + 55; *w = right - left - 110; *h = all < most ? all : most; *y = (high - *h) / 2; if (*y < 0) *y = 0;
}
static void choice_touch(int what, int x, int y) {
    int left_, w, top_, h; choice_place(&left_, &w, &top_, &h); double most = open_choice->count * (double)ROW - h; hx = x; hy = y; dirty = 1;
    if (what == 0) { choice_y = y; choice_from = choice_scroll; choice_moved = 0; } else if (what == 1) { if (abs(y - choice_y) > 18) choice_moved = 1; if (choice_moved) { choice_scroll = choice_from + choice_y - y; choice_scroll = choice_scroll < 0 ? 0 : choice_scroll > most ? most : choice_scroll; } }
    else if (what == 3) choice_moved = 1; else if (!choice_moved) { Control *c = open_choice; int i = (int)((y - top_ + choice_scroll) / ROW), in = x >= left_ && x < left_ + w && y >= top_ && y < top_ + h; open_choice = NULL; if (in && i >= 0 && i < c->count) { int was = c->selected; c->selected = i; if (was != i) call(c->on_changed, c); } call(c->on_shut, c); }
}
static void draw_choice(void) {
    int x, w, y, h; choice_place(&x, &w, &y, &h); Control *c = open_choice; veil(); draw_box(x - 2, y - 2, w + 4, h + 4, grey(58)); draw_box(x, y, w, h, grey(20));
    int ox0 = clip_x0, oy0 = clip_y0, ox1 = clip_x1, oy1 = clip_y1; clip_to(x, y, w, h); for (int i = (int)choice_scroll / ROW; i < c->count; i++) { int ry = y + i * ROW - (int)choice_scroll; if (ry >= y + h) break; int lit = i == c->selected; if (lit) draw_box(x, ry, w, ROW, grey(255)); words_cut(x + 28, ry + 30, w - 70, 6, c->items[i], grey(lit ? 0 : 255)); } UNSEEN;
}

/* ---- notices ---- */
static char toast_text[300]; static double toast_until;
void toast(const char *f, ...) { va_list a; va_start(a, f); vsnprintf(toast_text, sizeof toast_text, f, a); va_end(a); if (phone) { say("toast %s\n", toast_text); return; } toast_until = seconds() + 2.6; dirty = 1; }
static void draw_toast(void) { if (seconds() >= toast_until) return; int th = paragraph(0, 0, W - 220, 3, 5, 0, toast_text, 0, 0); draw_box(55, 40, W - 110, th + 60, grey(58)); draw_box(57, 42, W - 114, th + 56, grey(20)); draw_box(57, 42, 8, th + 56, grey(255)); paragraph(100, 72, W - 220, 3, 5, 0, toast_text, grey(255), 1); }

static double sample(int i) { return 50 + 34 * sin(i * .55) + 12 * sin(i * 1.7); }   /* the designer has no data */
static void chevron(int x, int y, Colour c) { vg_icon(VI_RIGHT, x, y, 16, c, 1); }
/* ---- Orcinus: the drawing is the shell's own (shell/orcinus.h). He is told something new with set_text(), and says it letter by letter. ---- */
#include "shell/orcinus.h"
enum { ORC_TALK = 46 };   /* letters a second, as in the setup */
static const double ORC_TOP = .1944, ORC_BLINK = .13;   /* over his fin the drawing is empty */
static const char *const orc_faces[OF_FACES] = {"calm", "closed", "curious", "focused", "happy", "smug", "bored", "surprised", "singing", "angry"};
static int orc_shut(int face) { return face == OF_CLOSED || face == OF_SINGING; }
void set_face(Control *c, const char *face) {   /* a new face comes with a blink */
    for (int i = 0; i < OF_FACES; i++) if (face && !strcmp(face, orc_faces[i]) && i != c->face) { if (!orc_shut(i) && !orc_shut(c->face)) c->blink = seconds(); c->face = c->shown = i; dirty = 1; }
}
static int orc_letters(const char *s, const char *end) { int n = 0; for (; s < end; s++) if (((unsigned char)*s & 0xc0) != 0x80) n++; return n; }
/* Lines are broken as the whole sentence needs it, so no word jumps while he says it. told: how many letters are out; -1: only how high it is. */
static int orc_words(int x, int y, int w, int size, const char *s, int told, Colour c) {
    int lines = 0, lh = size * 8 + 14;
    while (*s && lines < 40) {
        const char *at = s, *cut = NULL, *end; while (*at && *at != '\n') { const char *was = at; utf8_next(&at); if (letters(0, 0, size, s, (size_t)(at - s), 0, 0) > w && was > s) { at = was; break; } if (*was == ' ') cut = was; }
        end = at; if (*at && *at != '\n' && *at != ' ') { if (cut) end = cut; else if (told < 0) return 1 << 20; } int n = orc_letters(s, end);   /* a word that has to be broken: no, smaller letters */
        if (told > 0) { const char *to = s; for (int k = 0; k < told && to < end; k++) utf8_next(&to); letters(x, y + lines * lh, size, s, (size_t)(to - s), c, 1); told = told > n ? told - n : 0; }
        lines++; s = end; if (*s == '\n' || *s == ' ') { s++; if (told > 0) told--; }
    }
    return lines * lh;
}
static double orc_tick(Control *c, double now) {   /* when he wants to be looked at again */
    const char *s = c->text ? c->text : ""; double next = now + 60; const char *end = s + strlen(s);
    if (!c->saying || strcmp(c->saying, s)) {   /* something new; what only goes on is not said again */
        size_t same = 0; if (c->saying) while (s[same] && s[same] == c->saying[same]) same++; while (same && ((unsigned char)s[same] & 0xc0) == 0x80) same--;
        int out = same > 4 ? orc_letters(s, s + same) : 0; if (out > c->told) out = c->told; free(c->saying); c->saying = strdup(s); c->told = out; c->since = now - (double)out / ORC_TALK; c->talks = *s != 0; dirty = 1;
    }
    if (c->talks) {
        int all = orc_letters(s, end), to = (int)((now - c->since) * ORC_TALK); if (to > all) to = all;
        if (to > c->told) { const char *at = s; int word = 0; for (int k = 0; k < to && *at; k++) { if (k >= c->told && *at != ' ' && *at != '\n') word = 1; utf8_next(&at); } if (word && c->checked && phone) say("feel letter\n"); c->told = to; dirty = 1; }
        if (to >= all) { c->talks = 0; if (c->on_changed) { call(c->on_changed, c); return now; } } else next = now + 1. / ORC_TALK;
    }
    if (!c->blinks || now > c->blinks) { if (c->blinks && !orc_shut(c->face)) c->blink = now; c->blinks = now + 2.6 + rand() % 4200 / 1000.; }
    int shut = now - c->blink < ORC_BLINK && !orc_shut(c->face), shown = shut ? OF_CLOSED : c->face; if (shown != c->shown) { c->shown = shown; dirty = 1; }
    next = fmin(next, shut ? c->blink + ORC_BLINK + .001 : c->blinks); return next;
}
static void orc_shape(const OrcShape *s, double x, double y, double S, Colour ink, Colour ground) {
    Colour c = s->kind == OS_DARK ? ground : ink; double th = s->wide * S; if (th < 2.2) th = 2.2; if (s->kind != OS_LINE) { vg_fill(x, y, S, c, s->at, s->n); return; }
    for (int e = 0; e < 2; e++) if (s->ends >> e & 1) { const float *a = s->at + (e ? 2 * (s->n - 1) : 0); vi_ring(x + a[0] * S, y + a[1] * S, th / 2, 0, 2 * M_PI, 0, c); }
    vg_path(x, y, S, th, 0, c, s->at, s->n);
}
static void orc_draw(const Control *c, Colour ink) {   /* he stands at the lower edge; his words go beside him where there is room, else over him */
    const char *s = c->text ? c->text : ""; int x = c->x, y = c->y, w = c->w, h = c->h, line = c->filled ? 3 : 0, size = c->size, told = designing ? 1 << 20 : c->told; h -= line; double S = fmin(w, h / (1 - ORC_TOP)), most = 1 / (1 - ORC_TOP);
    if (*s && w >= h * 1.3) { S = fmin(h * most, w * .6); int tx = x + (int)(S * .97), tw = w - (int)(S * .97); while (size > 3 && orc_words(0, 0, tw, size, s, -1, 0) > h * .8) size--; orc_words(tx, y + 4, tw, size, s, told, ink); }
    else if (*s) { while (size > 3 && orc_words(0, 0, w, size, s, -1, 0) > h * .4) size--; int th = orc_words(0, 0, w, size, s, -1, 0) + 16; if (th > h * .6) th = (int)(h * .6); S = fmin(w, (h - th) * most); orc_words(x, y + 4, w, size, s, told, ink); }
    double top_ = y + h - S; int face = designing ? c->face : c->shown; Colour ground = grey(0);
    for (size_t i = 0; i < sizeof orc_body / sizeof *orc_body; i++) orc_shape(orc_body + i, x, top_, S, ink, ground);
    for (int i = 0; i < orc_face[face].n; i++) orc_shape(orc_face[face].s + i, x, top_, S, ink, ground);
    if (line) draw_box(x, y + h, w, line, ink);
}
/* 1: it was one of these. */
static int draw_more(Control *c, int press, Colour ink, Colour dim) {
    int x = c->x, y = c->y, w = c->w, h = c->h, size = c->size + (c->heading ? 32 : 0); Colour black = grey(0); char *s = c->text ? c->text : "", *sub = c->sub ? c->sub : ""; double mx = x + w / 2., my = y + h / 2.;
    switch (c->kind) {
    case K_ROW: { if (press) draw_box(x, y, w, h, ink); Colour a = press ? black : ink; int tx = x + (press ? 20 : 0), r = 26; if (c->icon >= 0) { vg_icon(c->icon, tx + r + 4, my, r, a, 1); tx += 2 * r + 36; } int two = *sub != 0; words_cut(tx, (int)my - (two ? 46 : 4 * c->size), x + w - 60 - tx, size, s, a); if (two) words_cut(tx, (int)my + 14, x + w - 60 - tx, 4, sub, press ? black : dim); chevron(x + w - 26, (int)my, a); if (!press) draw_box(x, y + h - 2, w, 2, grey(48)); return 1; }
    case K_ROUND: { double r = (w < h ? w : h) / 2. - 4; if (press != c->filled) { draw_circle(mx, my, r + 2, 0, ink); if (c->icon >= 0) vg_icon(c->icon, mx, my, r * .42, black, 1); } else { draw_circle(mx, my, r, 4, ink); if (c->icon >= 0) vg_icon(c->icon, mx, my, r * .42, ink, 1); } return 1; }
    case K_TOGGLE: { int on = c->checked; draw_box(x, y, w, h, press ? grey(on ? 170 : 80) : on ? ink : grey(34)); Colour a = on ? black : ink; if (h >= 150 || w < h * 2) { int two = *sub && h >= 150; if (c->icon >= 0) vg_icon(c->icon, mx, y + h * (two ? .3 : .38), 28, a, 1); middle((int)mx, y + h - (two ? 74 : 46), w - 16, 4, s, a); if (two) middle((int)mx, y + h - 36, w - 16, 3, sub, on ? grey(70) : dim); }
        else { int tx = x + 30; if (c->icon >= 0) { vg_icon(c->icon, x + 54, my, 28, a, 1); tx = x + 104; } words_cut(tx, (int)my - (*sub ? 40 : 4 * c->size), x + w - 16 - tx, size, s, a); if (*sub) words_cut(tx, (int)my + 10, x + w - 16 - tx, 4, sub, on ? grey(70) : dim); } return 1; }
    case K_CHECK: { int b = 52, by = (int)my - b / 2; draw_box(x, by, b, b, press ? grey(150) : ink); draw_box(x + 4, by + 4, b - 8, b - 8, black); if (c->checked) { draw_line(x + 13, by + 27, x + 23, by + 37, 6, ink); draw_line(x + 23, by + 37, x + 40, by + 15, 6, ink); } words_cut(x + b + 28, (int)my - 4 * c->size, w - b - 28, size, s, ink); return 1; }
    case K_RADIO: { SEEN(c); for (int i = (int)c->scroll / ROW; i < c->count; i++) { int ry = y + i * ROW - (int)c->scroll; if (ry >= y + h) break; draw_circle(x + 28, ry + ROW / 2., 23, 4, ink); if (i == c->selected) draw_circle(x + 28, ry + ROW / 2., 13, 0, ink); words_cut(x + 80, ry + (ROW - 8 * c->size) / 2, w - 90, size, c->items[i], ink); } UNSEEN; return 1; }
    case K_TABS: { int n = c->count ? c->count : 1; for (int i = 0; i < c->count; i++) { int a = x + (w + 8) * i / n, b = x + (w + 8) * (i + 1) / n - 8, on = i == c->selected || (press && hx >= a && hx < b); draw_box(a, y, b - a, h, on ? ink : grey(28)); middle((a + b) / 2, (int)my - 4 * c->size, b - a - 16, size, c->items[i], on ? black : ink); } return 1; }
    case K_CHOICE: { const char *t = c->selected >= 0 && c->selected < c->count ? c->items[c->selected] : *s ? s : "choose"; if (press) draw_box(x, y, w, h, ink); else frame_box(x, y, w, h, 2, ink); words_cut(x + 28, (int)my - 4 * c->size, w - 110, size, t, press ? black : ink); vg_icon(VI_DOWN, x + w - 42, my, 16, press ? black : ink, 1); return 1; }
    case K_STEPPER: { char n[24]; snprintf(n, sizeof n, "%d", c->value); int at = press ? hx < x + h ? 1 : hx >= x + w - h ? 2 : 0 : 0; for (int i = 0; i < 2; i++) { int a = i ? x + w - h : x, lit = at == i + 1; draw_box(a, y, h, h, lit ? ink : grey(28)); Colour q = lit ? black : ink; draw_box(a + h / 2 - 20, (int)my - 2, 40, 5, q); if (i) draw_box(a + h / 2 - 2, (int)my - 20, 5, 40, q); } middle((int)mx, (int)my - (*s ? 40 : 32), w - 2 * h - 20, *s ? 7 : 8, n, ink); if (*s) middle((int)mx, (int)my + 22, w - 2 * h - 20, 3, s, dim); return 1; }
    case K_KEYPAD: { int down = press ? pad_at(c, hx, hy) : -1, gap = 12; for (int i = 0; i < 12; i++) { int a = x + (w + gap) * (i % 3) / 3, b = x + (w + gap) * (i % 3 + 1) / 3 - gap, t = y + (h + gap) * (i / 3) / 4, e = y + (h + gap) * (i / 3 + 1) / 4 - gap, enter = c->pin && i == 11, erase = c->pin && i == 9, lit = (down == i) != enter; draw_box(a, t, b - a, e - t, lit ? ink : grey(erase ? 46 : 28)); Colour q = lit ? black : ink; int cx = (a + b) / 2, cy = (t + e) / 2;
        if (erase) { vg_icon(VI_ERASE, cx, cy, 28, q, 1); continue; } if (enter) { middle(cx, cy - 24, b - a - 20, 6, *s ? s : "done", q); continue; } int k = e - t > 170 ? 16 : 12, up = c->letters && *pad_letters[i] ? 22 : 0; middle(cx, cy - 4 * k - up, b - a - 20, k, pad_keys[i], q); if (up) middle(cx, cy + 4 * k - up + 8, b - a - 20, 3, pad_letters[i], lit ? black : dim); } return 1; }
    case K_PINDOTS: { int n = c->max > 0 && c->max < 40 ? c->max : 8, b = h < 32 ? h : 32; double step = n > 1 ? fmin(70, (w - b) / (n - 1.)) : 0; for (int i = 0; i < n; i++) if (i < c->value) draw_box(x + (int)(i * step), (int)my - b / 2, b, b, ink); else draw_box(x + (int)(i * step), (int)my, b, 2, grey(80)); return 1; }
    case K_SEEK: { int at = (int)(w * part(c)), grab = c == held, ly = h > 90 ? y + 36 : (int)my; draw_box(x, ly - 4, w, 8, grey(70)); draw_box(x, ly - 4, at, 8, ink); draw_box(x + (at > w - 14 ? w - 14 : at < 7 ? 0 : at - 7), ly - (grab ? 34 : 20), 14, grab ? 68 : 40, ink); if (h > 90) { char a[24]; for (int i = 0; i < 2; i++) { int v = i ? c->max : c->value; if (v >= 3600) snprintf(a, sizeof a, "%d:%02d:%02d", v / 3600, v / 60 % 60, v % 60); else snprintf(a, sizeof a, "%d:%02d", v / 60, v % 60); words(i ? x + w - words_width(4, a) : x, ly + 34, 4, a, dim); } } return 1; }
    case K_MEDIA: { int r = h / 2, step = 2 * r + 18; if (step * 2 + 2 * r > w) { step = w / 3; r = step / 2 - 6; } for (int k = 0; k < 3; k++) { int cx = (int)mx + (k - 1) * step, lit = (k == 1) != (press && third_at(c, hx) == k); if (lit) draw_box(cx - r, (int)my - r, 2 * r, 2 * r, ink); else frame_box(cx - r, (int)my - r, 2 * r, 2 * r, 3, grey(190)); double g = r * (k == 1 ? .42 : .34); Colour q = lit ? black : ink;
        if (k == 1 && !c->checked) { static const float play[] = {-.7f, -1, 1, 0, -.7f, 1}; float a[6]; for (int i = 0; i < 6; i++) a[i] = play[i]; for (double t = 0; t <= 1; t += .5 / (g * Z)) draw_line(cx + a[0] * g, my + (-1 + 2 * t) * g, cx + a[2] * g, my, 1.2 / Z, q); } else vg_icon(k == 1 ? VI_PAUSE : k ? VI_NEXT : VI_PREV, cx, my, g, q, 1); } return 1; }
    case K_BLOCKS: { int left = x, ww = w; if (c->icon >= 0) { draw_box(x, y, h, h, grey(58)); vg_icon(c->icon, x + h / 2., my, h * .27, ink, 1); left += h + 24; ww -= h + 24; } double step = (ww + 8.) / 10, k = part(c) * 10; for (int i = 0; i < 10; i++) { int a = left + (int)lround(i * step), b = left + (int)lround((i + 1) * step) - 8; double f = k - i; f = f < 0 ? 0 : f > 1 ? 1 : f; int on = (int)lround((b - a) * f); if (on < b - a) draw_box(a + on, y, b - a - on, h, grey(74)); if (on) draw_box(a, y, on, h, ink); } return 1; }
    case K_COLOUR: { to_hsl(c); int each = h / 3; for (int k = 0; k < 3; k++) { int by = y + k * each + 12, bh = each - 24, was = 0; for (int i = 0; i < 48; i++) { double at = (i + .5) / 48, q[3] = {c->hue[0], c->hue[1], c->hue[2]}; q[k] = at; if (!k) q[1] = 1, q[2] = .5; if (k == 1 && (q[2] < .2 || q[2] > .8)) q[2] = .5; int to = w * (i + 1) / 48; draw_box(x + was, by, to - was, bh, hsl(q[0], q[1], q[2])); was = to; } int p = x + (int)((w - 26) * c->hue[k]), up = c == held && c->grip == k ? 11 : 6; draw_box(p - 4, by - up - 2, 34, bh + 2 * up + 4, black); draw_box(p, by - up, 26, bh + 2 * up, ink); } return 1; }
    case K_FACT: { int sc = fit(c->size, s, w - (c->unit && *c->unit ? words_width(4, c->unit) + 16 : 0)), base = y + 8 * c->size; words(x, base - 8 * sc, sc, s, ink); if (c->unit && *c->unit) words(x + words_width(sc, s) + 16, base - 44, 4, c->unit, dim); words_cut(x, base + 16, w, 4, sub, dim); return 1; }
    case K_ORCINUS: { SEEN(c); orc_draw(c, press ? dim : ink); UNSEEN; return 1; }
    case K_ICON: if (c->icon >= 0) vg_icon(c->icon, mx, my, (w < h ? w : h) * .42, press ? dim : ink, 1); else if (designing) frame_box(x, y, w, h, 2, grey(80)); return 1;
    case K_PICTURE: if (!draw_picture(c->picture, x, y, w, h, c->filled) && designing) { frame_box(x, y, w, h, 2, grey(80)); vg_icon(VI_PICTURE, mx, my, 30, dim, 1); } return 1;
    case K_RING: { double r = (w < h ? w : h) / 2. - 12, k = part(c); draw_circle(mx, my, r, 14, grey(60)); if (k > 0) vi_ring(mx + org_x, my + org_y, r, -M_PI / 2, -M_PI / 2 + 2 * M_PI * k, 14, ink); char n[24]; if (!*s) snprintf(n, sizeof n, "%d", c->value); const char *t = *s ? s : n; int sc = fit(c->size, t, (int)(r * 1.5)); words((int)mx - words_width(sc, t) / 2, (int)my - 4 * sc - (*sub ? 14 : 0), sc, t, ink); if (*sub) middle((int)mx, (int)my + 4 * sc, (int)(r * 1.4), 4, sub, dim); return 1; }
    case K_CHART: { int n = c->points; double lo = c->min, hi = c->max > c->min ? c->max : c->min + 1; if (!n && designing) n = 40; for (int k = 0; k <= 2; k++) { char t[24]; snprintf(t, sizeof t, "%g", hi - (hi - lo) * k / 2); int ly = y + (h - 2) * k / 2; draw_box(x, ly, w - 74, 2, grey(k == 2 ? 60 : 34)); words(x + w - words_width(3, t), k ? k == 2 ? ly - 24 : ly - 12 : ly, 3, t, dim); }
        int gw = w - 74; if (n < 2) return 1; SEEN(c); double last = 0, lx = 0; int col = -1; for (int i = 0; i < n; i++) { double v = (c->points ? c->data[i] : sample(i)), q = (v - lo) / (hi - lo), py; q = q < 0 ? 0 : q > 1 ? 1 : q; py = y + 3 + (h - 8) * (1 - q); double pxx = x + (double)gw * i / (n - 1); if (i) for (int a = (int)lx; a < (int)pxx; a++) if (a != col) { col = a; double at = last + (py - last) * (a - lx) / (pxx - lx); draw_box(a, (int)at, 1, y + h - 2 - (int)at, grey(44)); } last = py; lx = pxx; }
        for (int i = 0; i < n; i++) { double v = (c->points ? c->data[i] : sample(i)), q = (v - lo) / (hi - lo), py; q = q < 0 ? 0 : q > 1 ? 1 : q; py = y + 3 + (h - 8) * (1 - q); double pxx = x + (double)gw * i / (n - 1); if (i) draw_line(lx, last, pxx, py, 5, ink); lx = pxx; last = py; } UNSEEN; draw_circle(x + gw, last, 9, 0, ink); return 1; }
    case K_BARS: { int n = c->points < c->count ? c->points : c->count, fake = !n && designing; if (fake) n = 7; if (!n) return 1; double most = 0; for (int i = 0; i < n; i++) most = fmax(most, fake ? sample(i) : c->data[i]); if (c->max != 100 || most > 100) most = fmax(most, c->max); if (most <= 0) most = 1; int base = y + h - 54, room = h - 104; double each = (w + 18.) / n; for (int i = 0; i < n; i++) { double v = fake ? sample(i) : c->data[i]; int a = x + (int)(i * each), bw = (int)(each - (n > 14 ? 6 : 18)), on = i == c->selected, bh = (int)(room * fmax(v, 0) / most + .5); if (bw < 2) bw = 2; if (bh < 4) bh = 4; Colour q = on ? ink : dim; char t[24]; snprintf(t, sizeof t, v < 9.95 && v != floor(v) ? "%.1f" : "%.0f", v); draw_box(a, base - bh, bw, bh, on ? ink : grey(96)); if (each > 60) { middle(a + bw / 2, base - bh - 42, (int)each - 4, 4, t, q); middle(a + bw / 2, base + 16, (int)each - 4, 4, fake ? "day" : c->items[i], q); } draw_box(a, base, bw, on ? 6 : 2, on ? ink : grey(60)); } return 1; }
    case K_WAVE: { int n = w / 22, fake = !c->points && designing; double top_ = 26; for (int i = 0; i < n; i++) { int at = c->points - 1 - i; double v = fake ? sample(i * 3) : at >= 0 ? c->data[at] : 0; if (v > top_) top_ = v; } for (int i = 0; i < n; i++) { int at = c->points - n + i; double v = fake ? sample(i * 3) : at >= 0 ? c->data[at] : 0; int hh = 3 + (int)((h / 2 - 3) * pow(fmax(v, 0) / top_, 1.7)), g = (int)(c->shade * (.25 + .75 * i / (n > 1 ? n - 1 : 1))); draw_box(x + i * w / n, (int)my - hh, 10, 2 * hh, grey(g)); } return 1; }
    case K_CHAT: { SEEN(c); static char *fake[] = {"<Are you there?", ">Yes. chat_add(chat1, 1, \"...\") adds one of mine, and 0 one of theirs."}; char **it = c->count ? c->items : designing ? fake : NULL; int n = c->count ? c->count : it ? 2 : 0; double at = y - c->scroll; if (c->count && tall(c) < h) at = y + h - tall(c); for (int i = 0; i < n; i++) { int bw, bh = bubble(c, it[i], &bw), mine = it[i][0] == '>', bx = mine ? x + w - bw : x; if (at + bh > y && at < y + h) { draw_box(bx, (int)at, bw, bh, mine ? ink : grey(34)); paragraph(bx + 26, (int)at + 26, c->w * 84 / 100 - 52, 200, c->size, 0, it[i] + 1, mine ? black : ink, 1); } at += bh + 14; } UNSEEN; return 1; }
    case K_LOG: { draw_box(x, y, w, h, grey(16)); SEEN(c); if (!c->count && designing) words(x + 16, y + 14, c->size, "$ log_add(log1, \"...\") adds a line", dim); double at = y + 12 - c->scroll; for (int i = 0; i < c->count; i++) { const char *t = *c->items[i] ? c->items[i] : " "; int bh = paragraph(0, 0, w - 32, 50, c->size, 0, t, 0, 0) + 2; if (at + bh > y && at < y + h) paragraph(x + 16, (int)at, w - 32, 50, c->size, 0, t, ink, 1); at += bh; } UNSEEN; return 1; }
    case K_SIGNAL: { int on = (int)(part(c) * 4 + .99); for (int i = 0; i < 4; i++) { int bw = (w - 3 * (w / 10)) / 4, bh = h * (i + 1) / 4; draw_box(x + i * (bw + w / 10), y + h - bh, bw, bh, i < on ? ink : grey(60)); } return 1; }
    case K_BATTERY: { int tip = w / 14 + 3, bw = w - tip, t = h / 12 + 2; frame_box(x, y, bw, h, t, ink); draw_box(x + bw, y + h / 3, tip, h - 2 * (h / 3), ink); int in = bw - 4 * t; if (c->checked) { draw_box(x + 2 * t, y + 2 * t, (int)(in * part(c)), h - 4 * t, grey(110)); double bx = x + bw / 2., k = h * .34; draw_line(bx + .3 * k, my - k, bx - .4 * k, my + .1 * k, t, ink); draw_line(bx - .4 * k, my + .1 * k, bx + .4 * k, my - .1 * k, t, ink); draw_line(bx + .4 * k, my - .1 * k, bx - .3 * k, my + k, t, ink); } else draw_box(x + 2 * t, y + 2 * t, (int)(in * part(c)), h - 4 * t, ink); return 1; }
    case K_FACE: { if (draw_picture(c->picture, x, y, w, h, 1)) return 1; draw_box(x, y, w, h, grey(46)); const char *a = s, *b; while (*a == '#' || *a == ' ') a++; b = a; if (*b) utf8_next(&b); char t[8]; snprintf(t, sizeof t, "%.*s", (int)(b - a), a); int sc = h > 150 ? 14 : h > 90 ? 8 : 6; middle((int)mx, (int)my - 4 * sc, w, sc, t, grey(200)); return 1; }
    case K_BADGE: { if (!*s) return 1; int bw = words_width(c->size, s) + 28; if (bw < h) bw = h; int bx = c->align == 1 ? (int)mx - bw / 2 : c->align == 2 ? x + w - bw : x; draw_box(bx, y, bw, h, ink); middle(bx + bw / 2, (int)my - 4 * c->size, bw, c->size, s, black); return 1; }
    case K_LINE: draw_box(x, y, w, h, ink); return 1;
    case K_CARD: { draw_box(x, y, w, h, grey(58)); draw_box(x + 2, y + 2, w - 4, h - 4, grey(20)); words_cut(x + 28, y + 26, w - 56, size, s, ink); return 1; }
    case K_GRID: { SEEN(c); int s_ = cell(c); for (int i = 0; i < c->count; i++) { int gx = x + i % columns(c) * (s_ + 16), gy = y + i / columns(c) * (s_ + 16) - (int)c->scroll; if (gy + s_ < y) continue; if (gy >= y + h) break; int lit = i == c->selected || (press && item_at(c, hx, hy) == i); if (lit) draw_box(gx, gy, s_, s_, ink); else frame_box(gx, gy, s_, s_, 2, ink); int sc = fit(size, c->items[i], s_ - 40); words(gx + 20, gy + s_ - 8 * (sc >= 34 ? sc - 32 : sc) - 24, sc, c->items[i], lit ? black : ink); } UNSEEN; return 1; }
    case K_DRAWLIST: { SEEN(c); if (!c->on_paint || !c->count) { if (designing) { frame_box(x, y, w, h, 2, grey(80)); words(x + 20, y + 20, 4, "set_count() says how many rows; draw one in its paint event", dim); } UNSEEN; return 1; }
        double total = tall(c), at = y - c->scroll; if (!c->rows_at) { UNSEEN; return 1; } if (c->stay && total < h) at = y + h - total; int wx = org_x, wy = org_y; for (int i = row_under(c, y - at); i < c->count; i++) { int ry = (int)floor(at + c->rows_at[i]), rh = (int)(c->rows_at[i + 1] - c->rows_at[i]); if (ry >= y + h) break; int a = ry < y ? y : ry, b = ry + rh > y + h ? y + h : ry + rh; if (b <= a) continue; clip_to(x, a, w, b - a); org_x = x; org_y = ry; c->row = i; c->row_h = rh; c->touch_down = press && item_at(c, hx, hy) == i; painted(c); org_x = wx; org_y = wy; tone = 0; } c->touch_down = 0; UNSEEN; return 1; }
    case K_LYRICS: { SEEN(c); double at = y - c->scroll; for (int i = 0; i < c->count; i++) { int bh = lyric(c, i); if (at + bh > y && at < y + h) paragraph(x, (int)at, w, 9, size, 0, c->items[i], i == c->selected ? ink : grey(i < c->selected ? 70 : 110), 1); at += bh; } UNSEEN; return 1; }
    }
    return 0;
}
/* What of it the finger is on: row or key. 0: nothing. */
static int tapped_on(Control *c, int x, int y) {
    switch (c->kind) {
    case K_LIST: case K_RADIO: case K_GRID: case K_LYRICS: case K_DRAWLIST: case K_CHAT: { int i = row_here(c, x, y); if (i < 0) return 0; c->row = i; if (c->kind == K_DRAWLIST) { double over = c->stay ? c->h - tall(c) : 0; c->touch_x = x - c->x; c->touch_y = (int)(y - (over > 0 ? over : 0) - c->y + c->scroll - c->rows_at[i]); } return 1; }
    case K_BARS: { int n = c->points < c->count ? c->points : c->count; if (!n) return 0; int i = (int)((x - c->x) * (double)n / (c->w + 18.)); c->row = i >= n ? n - 1 : i; return 1; }
    case K_KEYPAD: { int i = pad_at(c, x, y); if (i < 0) return 0; c->key = c->pin && i == 9 ? 8 : c->pin && i == 11 ? 13 : pad_keys[i][0]; return 1; }
    case K_MEDIA: c->key = "<p>"[third_at(c, x)]; return 1;
    } return 1;
}
/* A tap that ended where it began. */
static void tapped(Control *c, int x, int y) {
    switch (c->kind) {
    case K_SWITCH: case K_TOGGLE: case K_CHECK: c->checked = !c->checked; call(c->on_changed, c); break;
    case K_SEEK: call(c->on_changed, c); break;   /* when it is let go: going there takes a moment */
    case K_TEXTBOX: focus_on(c); caret_tap(c, x, y); return;   /* its click is the enter key */
    case K_LIST: case K_RADIO: case K_GRID: case K_LYRICS: case K_DRAWLIST: case K_BARS: if (tapped_on(c, x, y)) { c->selected = c->row; call(c->on_changed, c); } break;
    case K_CHAT: if (!tapped_on(c, x, y)) return; break;
    case K_TABS: if (c->count) { int i = (int)((x - c->x) * (long)c->count / (c->w + 8)); i = i < 0 ? 0 : i >= c->count ? c->count - 1 : i; if (i != c->selected) { c->selected = i; call(c->on_changed, c); } } break;
    case K_CHOICE: call(c->on_open, c); if (c->count && c->form == top()) { open_choice = c; choice_scroll = 0; if (c->selected > 5) { int cx, cw, cy, ch; choice_place(&cx, &cw, &cy, &ch); double most = c->count * (double)ROW - ch; choice_scroll = fmin(most > 0 ? most : 0, (c->selected - 3.) * ROW); } } break;
    case K_STEPPER: { int go = x < c->x + c->h ? -1 : x >= c->x + c->w - c->h ? 1 : 0, was = c->value; c->value += go * (c->step > 0 ? c->step : 1); if (c->value < c->min) c->value = c->min; if (c->value > c->max) c->value = c->max; if (c->value != was) call(c->on_changed, c); break; }
    case K_KEYPAD: if (!tapped_on(c, x, y)) return; break;
    case K_MEDIA: tapped_on(c, x, y); if (c->key == 'p') c->checked = !c->checked; break;
    }
    if (c->on_click) call(c->on_click, c);
}
