/* The media activity: what the app plays, for the phone's own player to show (media-app.h in the shell).
 * The control holds it all: text is the title, sub the artist, picture the cover, checked whether it plays, value and max the seconds.
 * With sound_play() it follows that sound by itself; an app with an engine of its own says so with those fields. */
static struct { Control *c; int owned, looked, followed, value, playing, cover_due; double pos, at, sent_pos, sent_at, length; char *song, *buttons, *cover, *words; int words_due; char *album; signed char mark[128]; unsigned cover_made; } med;
static const struct { const char *name; char key; } med_buttons[] = {{"previous", '<'}, {"play", 'p'}, {"next", '>'}, {"seek", 'k'}, {"like", 'l'}, {"shuffle", 's'}, {"repeat", 'r'}, {"lyrics", 'w'}, {"artist", 'a'}, {"album", 'b'}, {"keep", 'd'}, {"dislike", 'n'}};
static int med_key(const char *name) { for (size_t i = 0; i < sizeof med_buttons / sizeof *med_buttons; i++) if (!strcmp(name, med_buttons[i].name)) return med_buttons[i].key; return 0; }
static Control *med_control(void) { Control *off = NULL; for (int i = depth; i-- > 0;) for (int j = 0; j < stack[i]->count; j++) { Control *c = stack[i]->controls[j]; if (c->kind == K_ACTIVITY) { if (c->enabled) return c; off = c; } } return off; }
void set_buttons(Control *c, const char *which) { char *s = strdup(which ? which : ""); free(c->hint); c->hint = s; dirty = 1; }
void set_mark(Control *c, const char *button, int on) { (void)c; int k = med_key(button); if (k) med.mark[k] = (signed char)(on < 0 ? 0 : on > 2 ? 2 : on); else fprintf(stderr, "there is no button %s\n", button); dirty = 1; }
int mark_of(Control *c, const char *button) { (void)c; int k = med_key(button); return k ? med.mark[k] : 0; }
void set_album(Control *c, const char *f, ...) { (void)c; va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); free(med.album); med.album = s; dirty = 1; }
/* The words of a song, as the shell reads them: "synced", then milliseconds, a tab and the line. From LRC, or just lines. */
typedef struct { int ms, n; const char *s; int len; } WordLine;
static int by_time(const void *a, const void *b) { const WordLine *p = a, *q = b; return p->ms != q->ms ? (p->ms > q->ms) - (p->ms < q->ms) : p->n - q->n; }
void set_words(Control *c, const char *text) {
    (void)c; free(med.words); med.words = NULL; med.words_due = 1; dirty = 1; if (!text || !*text) return;
    int room = 1, n = 0, timed = 0; for (const char *s = text; *s; s++) room += *s == '\n' || *s == '['; WordLine *w = calloc((size_t)room + 1, sizeof *w); if (!w) return;
    for (const char *s = text; *s;) { const char *e = strchrnul(s, '\n'), *at = s; int m, k, first = n; double sec;
        while (*at == '[' && sscanf(at, "[%d:%lf]%n", &m, &sec, &(int){0}) == 2) { k = (int)(strchr(at, ']') - at) + 1; if (at + k > e) break; w[n++] = (WordLine){(int)((m * 60 + sec) * 1000), n, NULL, 0}; at += k; timed = 1; }
        int len = (int)(e - at); while (len && (at[len - 1] == '\r' || at[len - 1] == ' ')) len--; while (len && *at == ' ') at++, len--;
        if (n > first) for (int i = first; i < n; i++) { w[i].s = at; w[i].len = len; } else if (!(len && *at == '[' && at[len - 1] == ']')) w[n++] = (WordLine){-1, n, at, len};   /* [ar: ...] and the like are not sung */
        s = *e ? e + 1 : e; }
    if (timed) { int k = 0; for (int i = 0; i < n; i++) if (w[i].ms >= 0) w[k++] = w[i]; n = k; qsort(w, (size_t)n, sizeof *w, by_time); }
    char *out = NULL; size_t size = 0; FILE *f = open_memstream(&out, &size); if (f) { fprintf(f, "%s\t\n", timed ? "synced" : "plain");
        for (int i = 0; i < n; i++) { fprintf(f, "%d\t", w[i].ms < 0 ? 0 : w[i].ms); for (int k = 0; k < w[i].len; k++) { char q = w[i].s[k]; if (q == '<' && timed) { const char *z = memchr(w[i].s + k, '>', (size_t)(w[i].len - k)); if (z && k + 1 < w[i].len && w[i].s[k + 1] >= '0' && w[i].s[k + 1] <= '9') { k = (int)(z - w[i].s); continue; } } if (q == '\\') fputs("\\\\", f); else fputc(q == '\t' ? ' ' : q, f); } fputc('\n', f); }
        fclose(f); if (size < 1 << 20) med.words = out; else free(out); }
    free(w);
}
static void med_line(char *to, size_t n, const char *from) { size_t k = 0; for (; from && *from && k + 1 < n; from++) to[k++] = (unsigned char)*from < 32 ? ' ' : *from; to[k] = 0; }
static void med_file(const char *what, const void *b, size_t n) {   /* a message with a file along */
    int fd = memfd_create("media", MFD_CLOEXEC); size_t k = 0; ssize_t g; if (fd < 0) return; while (k < n && (g = write(fd, (const char *)b + k, n - k)) > 0) k += (size_t)g;
    struct iovec v = {(void *)what, strlen(what)}; union { struct cmsghdr h; char b[CMSG_SPACE(sizeof fd)]; } c = {0}; struct msghdr q = {.msg_iov = &v, .msg_iovlen = 1, .msg_control = c.b, .msg_controllen = sizeof c.b};
    struct cmsghdr *e = CMSG_FIRSTHDR(&q); e->cmsg_level = SOL_SOCKET; e->cmsg_type = SCM_RIGHTS; e->cmsg_len = CMSG_LEN(sizeof fd); memcpy(CMSG_DATA(e), &fd, sizeof fd); if (k == n && sendmsg(out_fd, &q, MSG_NOSIGNAL) < 0) {} close(fd);
}
#define COVER 800
static void med_cover(const Picture *p, const char *what) {   /* its middle, square: every dot the mean of what lies under it */
    int s = p->w < p->h ? p->w : p->h, x0 = (p->w - s) / 2, y0 = (p->h - s) / 2; uint8_t *b = malloc(COVER * COVER * 4), *o = b; if (!b) return; double k = (double)s / COVER, r = fmax(k, 1) / 2;
    for (int j = 0; j < COVER; j++) for (int i = 0; i < COVER; i++, o += 4) { double cx = (i + .5) * k, cy = (j + .5) * k, all = 0, q[3] = {0};
        for (int y = (int)floor(cy - r); y < cy + r; y++) for (int x = (int)floor(cx - r); x < cx + r; x++) { double wx = fmin(x + 1, cx + r) - fmax(x, cx - r), wy = fmin(y + 1, cy + r) - fmax(y, cy - r); if (wx <= 0 || wy <= 0) continue; int u = x < 0 ? 0 : x >= s ? s - 1 : x, v = y < 0 ? 0 : y >= s ? s - 1 : y;
            uint32_t c = p->px[(size_t)(y0 + v) * p->w + x0 + u]; double t = wx * wy, a = t * (c >> 24) / 255; q[0] += (c >> 16 & 255) * a; q[1] += (c >> 8 & 255) * a; q[2] += (c & 255) * a; all += t; }
        for (int n = 0; n < 3; n++) o[n] = (uint8_t)(all > 0 ? q[n] / all + .5 : 0); o[3] = 255; }
    med_file(what, b, COVER * COVER * 4); free(b);
}
static void med_forget(void) { free(med.song); free(med.buttons); free(med.cover); med.song = med.buttons = med.cover = NULL; med.owned = med.looked = 0; med.length = -1; }
static void med_off(void) { if (med.owned) say("media off\n"); med_forget(); }
/* Each round of the main loop: tells the phone what is new, and nothing when nothing is. Gives back when to look again. */
static double med_tick(double now, double next) {
    Control *c = designing ? NULL : med_control(); if (c != med.c) { if (med.c) med_off(); med.c = c; if (c) { med.value = c->value; med.pos = c->value; med.at = now; } } if (!c) return next;
    int follow = snd.what != NULL; if (follow) { c->checked = snd.playing; med.pos = snd.at; med.at = now; if (snd.length > 0) c->max = (int)(snd.length + .5); }
    else if (med.followed) { c->checked = 0; med_off(); c->value = med.value = 0; med.pos = 0; }   /* sound_stop(): nothing to show any more */
    med.followed = follow; if (!c->enabled) { med_off(); return next; }
    if (!follow) { if (c->value != med.value) { med.pos = c->value; med.at = now; } else if (med.playing && c->checked) { med.pos += now - med.at; med.at = now; } else med.at = now; }
    if (c->max > 0 && med.pos > c->max && !follow) med.pos = c->max; med.playing = c->checked != 0; c->value = med.value = (int)med.pos;
    if (!med.owned) { if (!c->checked) return next; med.owned = 1; med.words_due = med.words != NULL; med.sent_at = -1; }
    if (med.sent_at < 0 || med.playing != (med.sent_at > 0) || fabs(med.pos - med.sent_pos - (med.playing ? now - med.sent_at : 0)) > .4) { say("media at %d %.2f\n", med.playing, med.pos); med.sent_pos = med.pos; med.sent_at = med.playing ? now : 0; }
    char b[60] = "", t[500], a[400], m[400], s[1360]; int n = 0; for (const char *w = c->hint ? c->hint : ""; *w;) { char one[20] = ""; int k = 0; sscanf(w, "%19[a-z]%n", one, &k); if (!k) { w++; continue; } w += k; int key = med_key(one); if (key && n < 50 && !strchr(b, key)) n += snprintf(b + n, sizeof b - (size_t)n, "%c%d", key, med.mark[key]); }
    if (!med.buttons || strcmp(b, med.buttons)) { free(med.buttons); med.buttons = strdup(b); say("media buttons %s\n", b); }
    const char *name = c->text && *c->text ? c->text : ""; if (!*name && follow) { name = strrchr(snd.what, '/'); name = name ? name + 1 : snd.what; } med_line(t, sizeof t, name); if (!(c->text && *c->text)) { char *dot = strrchr(t, '.'); if (dot && dot != t) *dot = 0; }
    med_line(a, sizeof a, c->sub); med_line(m, sizeof m, med.album); const char *pic = c->picture && *c->picture ? c->picture : NULL; double length = follow && snd.length > 0 ? snd.length : c->max;
    snprintf(s, sizeof s, "%d\t%s\t%s\t%s", pic != NULL, t, a, m);
    if (!med.song || strcmp(s, med.song) || (pic ? !med.cover || strcmp(pic, med.cover) : med.cover != NULL)) { free(med.song); med.song = strdup(s); free(med.cover); med.cover = pic ? strdup(pic) : NULL; med.cover_due = pic != NULL; med.words_due = med.words_due || med.words; say("media song %.2f %s\n", length, s); med.length = length; }
    if (fabs(length - med.length) > .3) { med.length = length; say("media length %.2f\n", length); }
    if (phone && med.cover_due && pic) { int was = tone; tone = 0; const Picture *p = picture_of(pic); tone = was; if (p) { med_cover(p, "media cover"); med.cover_due = 0; } }
    if (phone && med.words_due) { char q[40]; snprintf(q, sizeof q, "media words %zu", med.words ? strlen(med.words) : 0); med_file(q, med.words ? med.words : "", med.words ? strlen(med.words) : 0); med.words_due = 0; }
    if (!med.playing) return next; if (med.looked && follow) { say("media level %d\n", snd.loud); return fmin(next, now + .05); } return fmin(next, now + 1);
}
static void med_heard(const char *m) {   /* what was tapped, wherever: the start or lock screen, the panel, the player, headphones; or a call came */
    Control *c = med.c; double to; int k; if (!c) return;
    if (!strcmp(m, "play") || !strcmp(m, "pause")) { int on = m[1] == 'l'; if (snd.what) { if (on) sound_resume(); else sound_pause(); } c->checked = med.playing = on; med.at = seconds(); med.sent_pos = med.pos; med.sent_at = on ? seconds() : 0; c->key = 'p'; call(c->on_click, c); }
    else if (sscanf(m, "seek %lf", &to) == 1) { if (snd.what) sound_seek(to); c->value = med.value = (int)to; med.pos = med.sent_pos = to; med.at = seconds(); if (med.playing) med.sent_at = med.at; call(c->on_changed, c); }
    else if (!strncmp(m, "tap ", 4)) { k = m[4] & 127; if (k == 'l' || k == 's') med.mark[k] = !med.mark[k]; else if (k == 'r') med.mark[k] = (signed char)((med.mark[k] + 1) % 3); c->key = k; call(c->on_click, c); }
    else if (!strcmp(m, "stop")) { if (snd.what) sound_stop(); med.followed = 0; c->checked = med.playing = 0; med_forget(); c->key = 'x'; call(c->on_click, c); }
    else if (!strcmp(m, "lost")) { int was = c->checked; if (snd.what) sound_pause(); c->checked = med.playing = 0; med_forget(); if (was) { c->key = 'p'; call(c->on_click, c); } }
    else if (sscanf(m, "look %d", &k) == 1) med.looked = k;
}
