/* A text box: where its cursor is, on which line and at what x, what a tap or an arrow does to it. The cursor is a place in the bytes of
 * the text, always between two signs; only the box that is being typed into has one. Included by o2app.c. */
static size_t caret; static int box_up;      /* how far that box is pushed: up when it has many lines, to the left when it has one */

/* The end of the line that begins at s, and in *next where the one after it begins: words stay whole where they can. */
static const char *line_end(const char *s, int w, int size, const char **next) {
    const char *at = s, *cut = NULL, *end; while (*at && *at != '\n') { const char *was = at; utf8_next(&at); if (letters(0, 0, size, s, (size_t)(at - s), 0, 0) > w && was > s) { at = was; break; } if (*was == ' ') cut = was; }
    end = at; if (*at && *at != '\n' && cut) end = cut; *next = end + (*end == '\n' || (*end == ' ' && end == cut)); return end;
}
/* One sign on: a face with its colour, a flag or a letter with its accent is one, not several. */
static size_t caret_next(const char *s, size_t i) {
    if (!s[i]) return i; const char *p = s + i; unsigned c = utf8_next(&p); int flag = c >= 0x1f1e6 && c <= 0x1f1ff;
    for (;;) { const char *q = p; unsigned d = *q ? utf8_next(&q) : 0; if (!d) break;
        if (d == 0x200d) { p = q; if (*p) utf8_next(&p); } else if (d == 0xfe0f || d == 0x20e3 || (d >= 0x300 && d <= 0x36f) || (d >= 0x1f3fb && d <= 0x1f3ff)) p = q; else if (flag && d >= 0x1f1e6 && d <= 0x1f1ff) { p = q; flag = 0; } else break; }
    return (size_t)(p - s);
}
static size_t caret_prev(const char *s, size_t i) {
    size_t a = i > 160 ? i - 160 : 0, b; while (a && ((unsigned char)s[a] & 192) == 128) a--; if (a) while (a && s[a] != ' ' && s[a] != '\n' && i - a < 400) a--;   /* from a place that is no middle of a sign */
    while ((b = caret_next(s, a)) < i) a = b; return a;
}
static int box_size(const Control *c) { return c->size + (c->heading ? 32 : 0); }
static int box_step(int size) { return (size >= 34 ? size - 32 : size) * 8 + 6; }
/* What stands in the box: the text, or a dot for each of its letters. */
static const char *box_text(const Control *c, char *dots, size_t room) {
    if (!c->password) return c->text; size_t n = utf8_length(c->text); if (n * 3 + 1 > room) n = room / 3 - 1; dots[0] = 0; for (size_t i = 0; i < n; i++) memcpy(dots + 3 * i, "\xe2\x80\xa2", 4); return dots;
}
static size_t box_caret(const Control *c) { if (!c->password) return caret; size_t n = 0; for (const char *p = c->text; *p && p < c->text + caret; n++) utf8_next(&p); return n * 3; }
/* The line the cursor is on, and its x. */
static int caret_line(const Control *c, const char *s, size_t at, double *x) {
    int size = box_size(c), line = 0; const char *next, *end, *want = s + at; if (!c->multiline) { *x = letters(0, 0, size, s, at, 0, 0); return 0; }
    for (;; line++) { end = line_end(s, c->w - 48, size, &next); if (want < next || (!*next && !(next > end && *end == '\n')) || next == s) break; s = next; }
    *x = letters(0, 0, size, s, (size_t)((want < end ? want : end) - s), 0, 0); return line;
}
/* The place in s that is nearest to x on that line. */
static size_t caret_on(const Control *c, const char *s, int line, double x) {
    int size = box_size(c); const char *from = s, *next, *end = s + strlen(s); if (c->multiline) for (end = line_end(s, c->w - 48, size, &next); line-- > 0 && next > s && (*next || *end == '\n'); end = line_end(s, c->w - 48, size, &next)) s = next;
    size_t i = 0, n = (size_t)(end - s); double was = 0; while (i < n) { size_t k = caret_next(s, i); if (k > n) break; double now = letters(0, 0, size, s, k, 0, 0); if (x < (was + now) / 2) break; was = now; i = k; } return (size_t)(s - from) + i;
}
static int box_lines(const Control *c, const char *s) { double x; return caret_line(c, s, strlen(s), &x) + 1; }
/* Pushes the box so that the cursor is in it. */
static void box_push(const Control *c, const char *s) {
    double x; int line = caret_line(c, s, box_caret(c), &x), at = c->multiline ? line * box_step(c->size) : (int)x, more = c->multiline ? box_step(c->size) : 8, room = c->multiline ? c->h - 40 : c->w - 60, all = c->multiline ? box_lines(c, s) * box_step(c->size) : (int)letters(0, 0, c->size, s, strlen(s), 0, 0) + 8;
    if (at < box_up) box_up = at; if (at + more > box_up + room) box_up = at + more - room; if (box_up > all - room) box_up = all - room; if (box_up < 0) box_up = 0;
}
/* A finger on the box, x and y as on the form. */
static void caret_tap(const Control *c, int x, int y) {
    char dots[600]; const char *s = box_text(c, dots, sizeof dots); size_t to = caret_on(c, s, c->multiline ? (y - c->y - 20 + box_up < 0 ? 0 : (y - c->y - 20 + box_up) / box_step(c->size)) : 0, x - c->x - 24 + (c->multiline ? 0 : box_up));
    if (c->password) { const char *p = c->text; for (size_t n = to / 3; n && *p; n--) utf8_next(&p); to = (size_t)(p - c->text); } caret = to; dirty = 1;
}
/* An arrow: the slide on the space bar, or a real keyboard. 1: it was one. */
static int caret_key(const Control *c, const char *k) {
    size_t n = strlen(c->text); char dots[600]; const char *s = box_text(c, dots, sizeof dots); double x; int line;
    if (!strcmp(k, "left")) caret = caret_prev(c->text, caret); else if (!strcmp(k, "right")) caret = caret_next(c->text, caret);
    else if (!strcmp(k, "up") || !strcmp(k, "down")) { int by = *k == 'u' ? -1 : 1; if (!c->multiline) { caret = by < 0 ? 0 : n; } else { line = caret_line(c, s, caret, &x) + by; caret = line < 0 ? 0 : line >= box_lines(c, s) ? n : caret_on(c, s, line, x); } }
    else if (!strcmp(k, "home") || !strcmp(k, "end")) { if (!c->multiline) caret = *k == 'h' ? 0 : n; else { line = caret_line(c, s, caret, &x); caret = caret_on(c, s, line, *k == 'h' ? -1 : 1e9); } }
    else return 0;
    dirty = 1; return 1;
}
static void caret_cut(Control *c, size_t a, size_t b) { memmove(c->text + a, c->text + b, strlen(c->text + b) + 1); caret = a; }
