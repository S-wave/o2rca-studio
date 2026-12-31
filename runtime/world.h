/* The world outside an app: the internet, other programs, sound, pictures, what is kept. Part of o2app.c.
 * Everything slow happens in threads; what they bring is handed over on the app's own thread. */
typedef struct Ev { struct Ev *next; void (*f)(struct Ev *); Answer done; Link *link; char *text; int ok, code; char *heads; size_t n; } Ev;
static pthread_mutex_t world = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t work = PTHREAD_COND_INITIALIZER; static Ev *ev_first, *ev_last; static int bell = -1;
static void ring(Ev *e) { pthread_mutex_lock(&world); e->next = NULL; if (ev_last) ev_last->next = e; else ev_first = e; ev_last = e; pthread_mutex_unlock(&world); uint64_t one = 1; if (write(bell, &one, 8) < 0) {} }
static void post(void (*f)(Ev *), Answer done, Link *l, int ok, int code, char *text) { Ev *e = calloc(1, sizeof *e); if (!e) { free(text); return; } e->f = f; e->done = done; e->link = l; e->ok = ok; e->code = code; e->text = text; ring(e); }
static void world_begins(void) { if (bell < 0) bell = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK); }
static void world_said(void) { uint64_t n; if (read(bell, &n, 8) < 0) {} for (int i = 0; i < 200 && !leaving; i++) { pthread_mutex_lock(&world); Ev *e = ev_first; if (e && !(ev_first = e->next)) ev_last = NULL; int more = ev_first != NULL; pthread_mutex_unlock(&world); if (!e) return; e->f(e); free(e->text); free(e->heads); free(e); dirty = 1; if (i == 199 && more) { n = 1; if (write(bell, &n, 8) < 0) {} } } }
static void thread(void *(*f)(void *), void *a) { world_begins(); pthread_t t; pthread_attr_t at; pthread_attr_init(&at); pthread_attr_setdetachstate(&at, PTHREAD_CREATE_DETACHED); if (pthread_create(&t, &at, f, a)) fprintf(stderr, "no more threads\n"); pthread_attr_destroy(&at); }

/* ---- texts ---- */
static char **lent_all; static int lent_count, lent_room;   /* good until the function that asked is done: the loop throws them away */
static const char *lent(char *s) { if (!s) return ""; if (lent_count >= lent_room) { int n = lent_room ? lent_room * 2 : 256; char **q = realloc(lent_all, (size_t)n * sizeof *q); if (!q) return s; lent_all = q; lent_room = n; } return lent_all[lent_count++] = s; }
static void lent_back(void) { while (lent_count) free(lent_all[--lent_count]); }
const char *format_text(const char *f, ...) { va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); return lent(s); }
const char *url_text(const char *s) { char *o = malloc(strlen(s) * 3 + 1), *w = o; if (!o) return ""; for (; *s; s++) if (isalnum((unsigned char)*s) || strchr("-_.~", *s)) *w++ = *s; else w += sprintf(w, "%%%02X", (unsigned char)*s); *w = 0; return lent(o); }
const char *json_quoted(const char *s) { char *o = malloc(strlen(s) * 6 + 3), *w = o; if (!o) return "\"\""; *w++ = '"'; for (; *s; s++) if (*s == '"' || *s == '\\') { *w++ = '\\'; *w++ = *s; } else if ((unsigned char)*s < 32) w += sprintf(w, "\\u%04x", *s); else *w++ = *s; *w++ = '"'; *w = 0; return lent(o); }
static const char *js_blank(const char *s) { while (*s == ' ' || *s == '\n' || *s == '\r' || *s == '\t') s++; return s; }
static const char *js_str(const char *s) { for (s++; *s && *s != '"'; s++) if (*s == '\\' && s[1]) s++; return *s ? s + 1 : s; }
static const char *js_over(const char *s) {   /* past one value */
    s = js_blank(s); if (*s == '"') return js_str(s); if (*s != '{' && *s != '[') { while (*s && !strchr(",]} \n\r\t", *s)) s++; return s; }
    int deep = 0; while (*s) { if (*s == '"') { s = js_str(s); continue; } if (*s == '{' || *s == '[') deep++; else if ((*s == '}' || *s == ']') && !--deep) return s + 1; s++; } return s;
}
static size_t js_hex(const char *s, unsigned *u) { *u = 0; for (int i = 0; i < 4; i++) { int c = tolower((unsigned char)s[i]); if (!isxdigit(c)) return 0; *u = *u * 16 + (unsigned)(c > '9' ? c - 'a' + 10 : c - '0'); } return 4; }
static char *js_plain(const char *s) {
    const char *end = js_over(s); if (*s != '"') { char *o = strndup(s, (size_t)(end - s)); if (o && !strcmp(o, "null")) *o = 0; return o; }
    char *o = malloc((size_t)(end - s) + 1), *w = o; if (!o) return NULL;
    for (s++; s < end && *s && *s != '"'; s++) { if (*s != '\\' || !s[1]) { *w++ = *s; continue; } s++; unsigned u, v; if (*s == 'n') *w++ = '\n'; else if (*s == 't') *w++ = '\t'; else if (*s == 'r' || *s == 'b' || *s == 'f') {} else if (*s == 'u' && js_hex(s + 1, &u)) { s += 4; if (u >> 10 == 0x36 && s[1] == '\\' && s[2] == 'u' && js_hex(s + 3, &v) && v >> 10 == 0x37) { u = 0x10000 + ((u & 1023) << 10 | (v & 1023)); s += 6; }
            if (u < 0x80) { if (u) *w++ = (char)u; } else if (u < 0x800) { *w++ = (char)(0xc0 | u >> 6); *w++ = (char)(0x80 | (u & 63)); } else if (u < 0x10000) { *w++ = (char)(0xe0 | u >> 12); *w++ = (char)(0x80 | (u >> 6 & 63)); *w++ = (char)(0x80 | (u & 63)); } else { *w++ = (char)(0xf0 | u >> 18); *w++ = (char)(0x80 | (u >> 12 & 63)); *w++ = (char)(0x80 | (u >> 6 & 63)); *w++ = (char)(0x80 | (u & 63)); } } else *w++ = *s; }
    *w = 0; return o;
}
static const char *js_find(const char *s, const char *path) {   /* "songs.3.name"; an empty path is the whole */
    if (!s) return NULL; s = js_blank(s);
    while (*path) { char want[200]; size_t n = 0; for (; *path && *path != '.'; path++) { if (*path == '\\' && path[1]) path++; if (n < sizeof want - 1) want[n++] = *path; } want[n] = 0; if (*path) path++;
        if (*s == '[') { int i = atoi(want), k = 0; if (!isdigit((unsigned char)*want)) return NULL; s = js_blank(s + 1); for (; *s && *s != ']' && k < i; k++) { s = js_blank(js_over(s)); if (*s == ',') s = js_blank(s + 1); else if (*s != ']') return NULL; } if (!*s || *s == ']') return NULL; }
        else if (*s == '{') { int found = 0; s = js_blank(s + 1); while (*s == '"') { char *key = js_plain(s); int same = key && !strcmp(key, want); free(key); s = js_blank(js_str(s)); if (*s != ':') return NULL; s = js_blank(s + 1); if (same) { found = 1; break; } s = js_blank(js_over(s)); if (*s == ',') s = js_blank(s + 1); } if (!found) return NULL; }
        else return NULL; }
    return s;
}
const char *json_text(const char *json, const char *path) { const char *s = js_find(json, path); return s ? lent(js_plain(s)) : ""; }
double json_number(const char *json, const char *path) { const char *s = json_text(json, path); return !strcmp(s, "true") ? 1 : atof(s); }
int json_count(const char *json, const char *path) { const char *s = js_find(json, path); if (!s || (*s != '[' && *s != '{')) return 0; int thing = *s == '{', n = 0; char end = thing ? '}' : ']'; s = js_blank(s + 1); while (*s && *s != end) { if (thing) { if (*s != '"') break; s = js_blank(js_str(s)); if (*s == ':') s++; } const char *was = s; s = js_blank(js_over(s)); n++; if (*s == ',') s = js_blank(s + 1); else if (s == was) break; } return n; }

static const char *js_nth(const char *json, const char *path, int i, int key) {
    const char *s = js_find(json, path); if (!s || (*s != '{' && *s != '[')) return NULL; int thing = *s == '{'; s = js_blank(s + 1); for (int k = 0; *s && *s != '}' && *s != ']'; k++) { const char *name = s; if (thing) { if (*s != '"') return NULL; s = js_blank(js_str(s)); if (*s == ':') s = js_blank(s + 1); } if (k == i) return key ? thing ? name : NULL : s; const char *was = s; s = js_blank(js_over(s)); if (*s == ',') s = js_blank(s + 1); else if (s == was) return NULL; } return NULL;
}
const char *json_key(const char *json, const char *path, int i) { const char *s = js_nth(json, path, i, 1); return s ? lent(js_plain(s)) : ""; }
const char *json_value(const char *json, const char *path, int i) { const char *s = js_nth(json, path, i, 0); return s ? lent(js_plain(s)) : ""; }

/* ---- places ---- */
static const char *exe_folder(void) { static char at[700]; if (!*at) { ssize_t n = readlink("/proc/self/exe", at, sizeof at - 1); at[n > 0 ? n : 0] = 0; char *q = strrchr(at, '/'); if (q) *q = 0; } return at; }
const char *app_file(const char *name) {   /* what lies in the project's files folder */
    static char at[720]; struct stat st; if (!*at) { snprintf(at, sizeof at, "%s/files", exe_folder()); if (stat(at, &st)) snprintf(at, sizeof at, "%s/../files", exe_folder()); } return *name == '/' ? name : format_text("%s/%s", at, name);
}
static const char *app_id(void) { const char *e = getenv("O2APP_ID"); static char id[100]; if (e && *e) return e; if (!*id) { char at[700]; snprintf(at, sizeof at, "%s", exe_folder()); char *q = strrchr(at, '/'); if (q && !strcmp(q, "/build")) *q = 0; q = strrchr(at, '/'); snprintf(id, sizeof id, "%s", q ? q + 1 : "app"); } return id; }
static void make_folders(char *at) { for (char *q = at + 1; *q; q++) if (*q == '/') { *q = 0; mkdir(at, 0700); *q = '/'; } mkdir(at, 0700); }
const char *data_file(const char *name) { static char at[800]; if (!*at) { const char *d = getenv("O2APP_DATA"), *home = getenv("HOME"); if (d) snprintf(at, sizeof at, "%s", d); else snprintf(at, sizeof at, "%s/.local/share/o2rca-apps/%s", home ? home : "/tmp", app_id()); make_folders(at); } return format_text("%s/%s", at, name); }
static char *read_whole(const char *path, size_t most, size_t *size) { int fd = open(path, O_RDONLY | O_CLOEXEC); struct stat st; if (fd < 0) return NULL; char *b = NULL; size_t n = 0; if (!fstat(fd, &st) && st.st_size >= 0 && (size_t)st.st_size <= most && (b = malloc((size_t)st.st_size + 1))) { ssize_t k; while (n < (size_t)st.st_size && (k = read(fd, b + n, (size_t)st.st_size - n)) > 0) n += (size_t)k; b[n] = 0; } close(fd); if (size) *size = n; return b; }
const char *read_file(const char *path) { char *b = read_whole(path, 32 << 20, NULL); return lent(b); }
int write_file(const char *path, const char *text) { char at[1300]; snprintf(at, sizeof at, "%s.new", path); int fd = open(at, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600); if (fd < 0) return 0; size_t n = strlen(text), k = 0; ssize_t w; while (k < n && (w = write(fd, text + k, n - k)) > 0) k += (size_t)w; int ok = k == n && !fsync(fd); close(fd); if (!ok || rename(at, path)) { unlink(at); return 0; } return 1; }
/* One object of texts in a file of the app's own. */
static char *kept_values; static void kept_read(void) { if (!kept_values) { kept_values = read_whole(data_file("saved.json"), 8 << 20, NULL); if (!kept_values || *js_blank(kept_values) != '{') { free(kept_values); kept_values = strdup("{}"); } } }
const char *saved_value(const char *key, const char *usual) { kept_read(); const char *s = js_blank(kept_values) + 1; s = js_blank(s); while (*s == '"') { char *k = js_plain(s); int same = k && !strcmp(k, key); free(k); s = js_blank(js_str(s)); if (*s != ':') break; s = js_blank(s + 1); if (same) return lent(js_plain(s)); s = js_blank(js_over(s)); if (*s == ',') s = js_blank(s + 1); } return usual; }
void save_value(const char *key, const char *f, ...) {
    va_list a; va_start(a, f); char *v = formatted(f, a); va_end(a); kept_read(); char *out = NULL; size_t n = 0; FILE *m = open_memstream(&out, &n); if (!m) { free(v); return; } fprintf(m, "{%s: %s", json_quoted(key), json_quoted(v)); const char *s = js_blank(js_blank(kept_values) + 1);
    while (*s == '"') { const char *k0 = s; char *k = js_plain(s); int same = k && !strcmp(k, key); free(k); s = js_blank(js_str(s)); if (*s != ':') break; s = js_over(s + 1); if (!same) fprintf(m, ",\n%.*s", (int)(s - k0), k0); s = js_blank(s); if (*s == ',') s = js_blank(s + 1); }
    fputs("}\n", m); fclose(m); free(v); free(kept_values); kept_values = out; if (!write_file(data_file("saved.json"), out)) fprintf(stderr, "%s could not be saved\n", key);
}

/* ---- the internet, through the system's libcurl ---- */
static struct { void *(*init)(void); int (*set)(void *, int, ...); int (*go)(void *); void (*end)(void *); int (*info)(void *, int, ...); const char *(*why)(int); void *(*add)(void *, const char *); void (*drop)(void *); int (*hear)(void *, void *, size_t, size_t *, const void **); int (*say)(void *, const void *, size_t, size_t *, int64_t, unsigned); } cu;
static int curl_there(void) {
    static pthread_mutex_t one = PTHREAD_MUTEX_INITIALIZER; static int is; pthread_mutex_lock(&one); if (!is) { void *l = dlopen("libcurl.so.4", RTLD_NOW); is = -1; int (*all)(long) = NULL; if (l) { *(void **)&all = dlsym(l, "curl_global_init"); *(void **)&cu.init = dlsym(l, "curl_easy_init"); *(void **)&cu.set = dlsym(l, "curl_easy_setopt"); *(void **)&cu.go = dlsym(l, "curl_easy_perform"); *(void **)&cu.end = dlsym(l, "curl_easy_cleanup"); *(void **)&cu.info = dlsym(l, "curl_easy_getinfo"); *(void **)&cu.why = dlsym(l, "curl_easy_strerror"); *(void **)&cu.add = dlsym(l, "curl_slist_append"); *(void **)&cu.drop = dlsym(l, "curl_slist_free_all"); *(void **)&cu.hear = dlsym(l, "curl_ws_recv"); *(void **)&cu.say = dlsym(l, "curl_ws_send"); if (all && !all(3) && cu.init && cu.set && cu.go && cu.end && cu.info && cu.why && cu.add && cu.drop) is = 1; } }
    pthread_mutex_unlock(&one); return is > 0;
}
typedef struct Job { struct Job *next; char *method, *url, *headers, *body, *file; Answer done; double most; int number, live; _Atomic int stop; } Job;   /* live: done() gets every piece as it comes */
typedef struct { char *b; size_t n, most; FILE *to; Job *job; void *c; char *heads; size_t heads_n; int said; double until; } Gather;
static int now_code; static const char *now_heads; static const void *now_piece; static size_t now_bytes;
static void answered(Ev *e) { now_code = e->code; now_heads = e->heads; now_piece = e->text; now_bytes = e->n; if (e->done) e->done(e->ok, e->text ? e->text : ""); now_heads = NULL; now_piece = NULL; now_bytes = 0; }
static void post_answer(Job *j, int ok, int code, char *text, size_t n, char *heads) { Ev *e = calloc(1, sizeof *e); if (!e) { free(text); free(heads); return; } e->f = answered; e->done = j->done; e->ok = ok; e->code = code; e->text = text; e->n = n; e->heads = heads; ring(e); }
static size_t head(char *d, size_t a, size_t b, void *p) {   /* one line of what the server says before its answer */
    Gather *g = p; size_t n = a * b, k = n; while (k && (d[k - 1] == '\r' || d[k - 1] == '\n')) k--;
    if (k > 5 && !strncasecmp(d, "HTTP/", 5)) { free(g->heads); g->heads = NULL; g->heads_n = 0; return n; }   /* after a redirect they come again */
    if (!k) { long code = 0; cu.info(g->c, 0x200000 + 2, &code); if (g->job && g->job->live && !g->said && code >= 200 && !(code / 100 == 3 && g->heads && strcasestr(g->heads, "location:"))) { g->said = 1; post_answer(g->job, 2, (int)code, NULL, 0, g->heads ? strdup(g->heads) : NULL); } return n; }
    if (g->heads_n + k + 2 > 1 << 20) return 0; char *q = realloc(g->heads, g->heads_n + k + 2); if (!q) return 0; g->heads = q; memcpy(q + g->heads_n, d, k); g->heads_n += k; q[g->heads_n++] = '\n'; q[g->heads_n] = 0; return n;
}
static int still(void *p, int64_t a, int64_t b, int64_t c, int64_t d) { Gather *g = p; (void)a; (void)b; (void)c; (void)d; return g->job->stop || (g->until && !g->said && seconds() > g->until); }
static size_t gather(char *d, size_t a, size_t b, void *p) { Gather *g = p; size_t n = a * b; if (g->job && g->job->live) { char *t = malloc(n + 1); if (!t) return 0; memcpy(t, d, n); t[n] = 0; if (!n) { free(t); return n; } long code = 0; cu.info(g->c, 0x200000 + 2, &code); post_answer(g->job, 1, (int)code, t, n, g->heads ? strdup(g->heads) : NULL); return n; } if (g->to) return fwrite(d, 1, n, g->to); if (g->n + n > g->most) return 0; char *q = realloc(g->b, g->n + n + 1); if (!q) return 0; g->b = q; memcpy(q + g->n, d, n); g->n += n; q[g->n] = 0; return n; }
static void *header_lines(const char *h) { void *l = NULL; while (h && *h) { size_t n = strcspn(h, "\n"); char *one = strndup(h, n); if (one && n) l = cu.add(l, one); free(one); h += n; if (*h) h++; } return l; }
static void curl_usual(void *c, const char *url) { cu.set(c, 10002, url); cu.set(c, 99, 1L); cu.set(c, 78, 15L); cu.set(c, 52, 1L); cu.set(c, 68, 8L); cu.set(c, 10018, "O2RCA-app/1.0"); }
/* 1: it came. Without a file it is in g. */
static int get(const char *method, const char *url, const char *headers, const char *body, double most, Gather *g, int *code, char *why, size_t room) {
    if (!curl_there()) { snprintf(why, room, "libcurl is not here"); return 0; } void *c = cu.init(), *h = header_lines(headers); long status = 0; if (!c) return 0; curl_usual(c, url); cu.set(c, 10318, "http,https"); cu.set(c, 20011, gather); cu.set(c, 10001, g); cu.set(c, 10102, ""); cu.set(c, 19, 1L); cu.set(c, 20, 60L); if (h) cu.set(c, 10023, h);
    g->c = c; cu.set(c, 20079, head); cu.set(c, 10029, g); if (g->job) { cu.set(c, 43, 0L); cu.set(c, 20219, still); cu.set(c, 10057, g); if (g->job->live) { if (most > 0) g->until = seconds() + most; most = 0; cu.set(c, 20, 900L); } }
    if (body) { cu.set(c, 30120, (int64_t)strlen(body)); cu.set(c, 10015, body); } if (method && *method) cu.set(c, 10036, method); if (method && !strcmp(method, "HEAD")) cu.set(c, 44, 1L); if (most > 0) cu.set(c, 155, (long)(most * 1000 + 1)); int r = cu.go(c); cu.info(c, 0x200000 + 2, &status); cu.end(c); cu.drop(h); *code = r ? 0 : (int)status; if (r) { snprintf(why, room, "%s", g->job && g->job->stop ? "stopped" : r == 28 || (r == 42 && g->until && !g->said) ? "it took too long" : cu.why(r)); free(g->b); g->b = NULL; } if (!g->job) { free(g->heads); g->heads = NULL; } return !r && status >= 200 && status < 300;
}
static Job *job_first, *job_last, *on_way[8]; static int workers, idle; static double most_next; static int jobs_n;
void fetch_timeout(double seconds) { most_next = seconds; }
int fetch_status(void) { return now_code; }
int fetch_number(void) { return jobs_n; }
void fetch_stop(int number) { pthread_mutex_lock(&world); for (Job *j = job_first; j; j = j->next) if (j->number == number) j->stop = 1; for (int i = 0; i < 8; i++) if (on_way[i] && on_way[i]->number == number) on_way[i]->stop = 1; pthread_mutex_unlock(&world); }
const void *fetch_piece(int *bytes) { *bytes = (int)now_bytes; return now_piece; }
const char *fetch_header(const char *name) {
    if (!now_heads || !name) return NULL; if (!*name) return now_heads; size_t n = strlen(name); char *out = NULL;
    for (const char *h = now_heads; *h;) { size_t k = strcspn(h, "\n"); if (k > n && h[n] == ':' && !strncasecmp(h, name, n)) { const char *v = h + n + 1, *e = h + k; while (v < e && *v == ' ') v++; char *more = NULL; if (asprintf(&more, "%s%s%.*s", out ? out : "", out ? ", " : "", (int)(e - v), v) > 0) { free(out); out = more; } } h += k; if (*h) h++; } return out ? lent(out) : NULL;
}
static void picture_job(Job *j);
static void *worker(void *u) {
    (void)u; for (;;) { pthread_mutex_lock(&world); idle++; while (!job_first) pthread_cond_wait(&work, &world); idle--; Job *j = job_first; if (!(job_first = j->next)) job_last = NULL; int at = 0; while (at < 7 && on_way[at]) at++; on_way[at] = j; pthread_mutex_unlock(&world);
        if (!j->url[0]) picture_job(j); else { Gather g = {.most = 64 << 20, .job = j}; char why[200] = "", part_[1300]; int code = 0, ok; if (j->file) { snprintf(part_, sizeof part_, "%s.part", j->file); g.to = fopen(part_, "we"); } if (j->file && !g.to) { ok = 0; snprintf(why, sizeof why, "%s cannot be written", j->file); } else if (j->stop) { ok = 0; snprintf(why, sizeof why, "stopped"); } else ok = get(j->method, j->url, j->headers, j->body, j->most, &g, &code, why, sizeof why);
            if (g.to) { if (fclose(g.to)) ok = 0; if (ok ? rename(part_, j->file) : unlink(part_)) ok = 0; } if (j->live) { post_answer(j, 0, code, strdup(code ? "" : why), 0, g.heads); free(g.b); } else { int text = j->file || !(ok || g.b); post_answer(j, ok, code, j->file ? strdup(ok ? j->file : why) : text ? strdup(why) : g.b, text ? 0 : g.n, g.heads); if (j->file) free(g.b); } }
        pthread_mutex_lock(&world); on_way[at] = NULL; pthread_mutex_unlock(&world);
        free(j->method); free(j->url); free(j->headers); free(j->body); free(j->file); free(j); } return NULL;
}
static char *copy(const char *s) { return s ? strdup(s) : NULL; }
static void queue_job(const char *method, const char *url, const char *headers, const char *body, const char *file, Answer done, int live) { Job *j = calloc(1, sizeof *j); if (!j) return; *j = (Job){NULL, copy(method), strdup(url), copy(headers), copy(body), copy(file), done, most_next, ++jobs_n, live, 0}; most_next = 0; pthread_mutex_lock(&world); if (job_last) job_last->next = j; else job_first = j; job_last = j; int more = !idle && workers < 8; if (more) workers++; pthread_cond_signal(&work); pthread_mutex_unlock(&world); if (more) thread(worker, NULL); }
void fetch(const char *url, Answer done) { queue_job(NULL, url, NULL, NULL, NULL, done, 0); }
void fetch_with(const char *method, const char *url, const char *headers, const char *body, Answer done) { queue_job(method, url, headers, body, NULL, done, 0); }
void fetch_stream(const char *method, const char *url, const char *headers, const char *body, void (*part)(int more, const char *text)) { queue_job(method, url, headers, body, NULL, part, 1); }
void download(const char *url, const char *file, Answer done) { queue_job(NULL, url, NULL, NULL, file, done, 0); }

/* ---- other programs, and connections that stay open: a line in, a line out ---- */
struct Link { void (*heard)(Link *, const char *); void (*ended)(Link *); int to, from, closed, wake; pid_t pid; char *url, *headers; struct Out { struct Out *next; char *s; } *out_first, *out_last; void *data; };
static Link *links[64];   /* programs to take along when the app goes */
static pid_t spawn(char *const argv[], int *in, int *out, int *err) {   /* pipes for those that are asked for */
    int a[2] = {-1, -1}, b[2] = {-1, -1}, c[2] = {-1, -1}; if ((in && pipe2(a, O_CLOEXEC)) || (out && pipe2(b, O_CLOEXEC)) || (err && pipe2(c, O_CLOEXEC))) return -1; pid_t me = getpid(), p = fork();
    if (!p) { setpgid(0, 0); prctl(PR_SET_PDEATHSIG, SIGTERM); if (getppid() != me) _exit(1); signal(SIGPIPE, SIG_DFL); if (in) dup2(a[0], 0); else { int n = open("/dev/null", O_RDONLY); dup2(n, 0); } if (out) dup2(b[1], 1); if (err) dup2(c[1], 2); execvp(argv[0], argv); fprintf(stderr, "%s does not start: %s\n", argv[0], strerror(errno)); _exit(127); }
    if (p > 0) setpgid(p, p); if (in) { close(a[0]); *in = a[1]; } if (out) { close(b[1]); *out = b[0]; } if (err) { close(c[1]); *err = c[0]; } return p;
}
static void link_heard(Ev *e) { if (!e->link->closed && e->link->heard) e->link->heard(e->link, e->text); }
static void link_ended(Ev *e) { Link *l = e->link; int was = l->closed; l->closed = 1; for (int i = 0; i < 64; i++) if (links[i] == l) links[i] = NULL; if (l->to >= 0) { close(l->to); l->to = -1; } if (!was && l->ended) l->ended(l); }
static void *read_lines(void *p) { Link *l = p; FILE *f = fdopen(l->from, "re"); char *s = NULL; size_t room = 0; ssize_t n; if (f) { while ((n = getline(&s, &room, f)) >= 0) { while (n && (s[n - 1] == '\n' || s[n - 1] == '\r')) s[--n] = 0; post(link_heard, NULL, l, 1, 0, strdup(s)); } fclose(f); } free(s); int st = 0; waitpid(l->pid, &st, 0); post(link_ended, NULL, l, 1, st, NULL); return NULL; }
static Link *begin(char *const argv[], void (*heard)(Link *, const char *), void (*ended)(Link *)) { Link *l = calloc(1, sizeof *l); if (!l) return NULL; l->heard = heard; l->ended = ended; l->to = l->wake = -1; l->pid = spawn(argv, &l->to, &l->from, NULL); if (l->pid < 0) { l->closed = 1; return l; } fcntl(l->to, F_SETFL, O_NONBLOCK); fcntl(l->to, F_SETPIPE_SZ, 1 << 20); for (int i = 0; i < 64; i++) if (!links[i]) { links[i] = l; break; } thread(read_lines, l); return l; }
Link *start_program(const char *command, void (*heard)(Link *, const char *), void (*ended)(Link *)) { char *argv[] = {"sh", "-c", (char *)command, NULL}; return begin(argv, heard, ended); }
Link *start_python(const char *file, void (*heard)(Link *, const char *), void (*ended)(Link *)) { char *argv[] = {"python3", "-u", (char *)app_file(file), NULL}; return begin(argv, heard, ended); }
static void *read_all(void *p) { Link *l = p; Gather g = {.most = 64 << 20}; char b[16384]; ssize_t n; while ((n = read(l->from, b, sizeof b)) > 0) gather(b, 1, (size_t)n, &g); close(l->from); int st = 0; waitpid(l->pid, &st, 0); post(answered, (Answer)l->data, NULL, WIFEXITED(st) && !WEXITSTATUS(st), WIFEXITED(st) ? WEXITSTATUS(st) : 255, g.b); free(l); return NULL; }
void run_command(const char *command, Answer done) { char *argv[] = {"sh", "-c", (char *)command, NULL}; Link *l = calloc(1, sizeof *l); if (!l) return; l->data = (void *)done; l->pid = spawn(argv, NULL, &l->from, NULL); if (l->pid < 0) { free(l); post(answered, done, NULL, 0, 255, strdup("no more programs")); return; } thread(read_all, l); }
/* WebSocket: one thread per connection, for both ways. */
typedef struct { int age, flags; int64_t offset, bytesleft; size_t len; } Frame;
static void *socket_life(void *p) {
    Link *l = p; void *c = curl_there() && cu.hear && cu.say ? cu.init() : NULL, *h = NULL; int fd = -1, r = -1; if (c) { h = header_lines(l->headers); curl_usual(c, l->url); cu.set(c, 10318, "ws,wss"); cu.set(c, 141, 2L); if (h) cu.set(c, 10023, h); r = cu.go(c); if (r) fprintf(stderr, "no connection: %s\n", cu.why(r)); else cu.info(c, 0x500000 + 44, &fd); } else fprintf(stderr, "this libcurl has no live connections\n");
    Gather g = {.most = 64 << 20}; int alive = !r && fd >= 0, block[2] = {fd, l->from};
    while (alive) { struct Out *o; for (;;) { pthread_mutex_lock(&world); o = l->out_first; if (o && !(l->out_first = o->next)) l->out_last = NULL; int closed = l->closed; pthread_mutex_unlock(&world); if (closed) alive = 0; if (!o || !alive) { if (o) free(o->s), free(o); break; } size_t n = strlen(o->s), k = 0, sent; while (k < n || !n) { sent = 0; r = cu.say(c, o->s + k, n - k, &sent, 0, 1); k += sent; if (r == 81) { struct pollfd q = {fd, POLLOUT, 0}; poll(&q, 1, 1000); if (l->closed) break; } else if (r) { alive = 0; break; } else if (!n) break; } free(o->s); free(o); }
        while (alive) { char b[16384]; size_t n = 0; const Frame *m = NULL; r = cu.hear(c, b, sizeof b, &n, (const void **)&m); if (r == 81) break; if (r || !m || m->flags & 8) { alive = 0; break; } if (m->flags & 48) continue; gather(b, 1, n, &g); if (!m->bytesleft && !(m->flags & 4)) { post(link_heard, NULL, l, 1, 0, g.b ? g.b : strdup("")); g.b = NULL; g.n = 0; } }
        if (alive) { struct pollfd q[2] = {{block[0], POLLIN, 0}, {block[1], POLLIN, 0}}; poll(q, 2, 30000); if (q[1].revents) { char b[64]; if (read(l->from, b, sizeof b) < 0) {} } } }
    free(g.b); if (c) { if (fd >= 0 && l->closed) { size_t sent; cu.say(c, "", 0, &sent, 0, 8); } cu.end(c); } if (h) cu.drop(h); post(link_ended, NULL, l, 1, 0, NULL); return NULL;
}
Link *open_socket(const char *url, const char *headers, void (*heard)(Link *, const char *), void (*ended)(Link *)) { Link *l = calloc(1, sizeof *l); int a[2]; if (!l || pipe2(a, O_CLOEXEC | O_NONBLOCK)) return NULL; l->heard = heard; l->ended = ended; l->url = strdup(url); l->headers = copy(headers); l->to = -1; l->from = a[0]; l->wake = a[1]; thread(socket_life, l); return l; }
void send_line(Link *l, const char *f, ...) {
    if (!l || l->closed) return; va_list a; va_start(a, f); char *s = formatted(f, a); va_end(a); if (!s) return;
    if (l->url) { struct Out *o = calloc(1, sizeof *o); if (!o) { free(s); return; } o->s = s; pthread_mutex_lock(&world); if (l->out_last) l->out_last->next = o; else l->out_first = o; l->out_last = o; pthread_mutex_unlock(&world); if (write(l->wake, "x", 1) < 0) {} return; }
    size_t n = strlen(s), k = 0; s[n++] = '\n'; int tries = 0; while (k < n) { ssize_t w = write(l->to, s + k, n - k); if (w > 0) k += (size_t)w; else if (w < 0 && errno == EAGAIN && tries++ < 20) { struct pollfd q = {l->to, POLLOUT, 0}; poll(&q, 1, 50); } else { fprintf(stderr, "a line was not taken\n"); break; } } free(s);
}
void close_link(Link *l) { if (!l || l->closed) return; l->closed = 1; if (l->url) { if (write(l->wake, "x", 1) < 0) {} } else if (l->pid > 0) kill(-l->pid, SIGTERM); }
int link_open(Link *l) { return l && !l->closed; }

/* ---- sound: ffmpeg opens whatever it is, PipeWire plays it, and between them we listen ---- */
static struct { int gen, playing, level, loud, volume, live; double at, length; char *what; pid_t reader, player; void (*ended)(int); } snd = {.volume = 100};
typedef struct { int gen, from, to, err; pid_t reader, player; double start; } Playing;
static void sound_over(Ev *e) { if (e->code != snd.gen) return; snd.playing = 0; snd.level = 0; if (e->ok) snd.at = snd.length; if (snd.ended) snd.ended(e->ok); }
static void *play_through(void *p) {
    Playing *s = p; int16_t b[2048]; size_t bytes = 0; ssize_t n; char err[4096]; size_t have = 0; int known = 0; fcntl(s->err, F_SETFL, O_NONBLOCK); fcntl(s->to, F_SETPIPE_SZ, 8192);
    while ((n = read(s->from, b, sizeof b)) > 0) { double sum = 0, loud = 0; int v = snd.volume, k = (int)n / 2; for (int i = 0; i < k; i++) { sum += (double)b[i] * b[i]; loud += abs(b[i]); if (v != 100) b[i] = (int16_t)(b[i] * v / 100); } char *at = (char *)b; ssize_t left = n, w; while (left > 0 && (w = write(s->to, at, (size_t)left)) > 0) at += w, left -= w; if (left > 0) break; bytes += (size_t)n;
        ssize_t q = have < sizeof err - 1 ? read(s->err, err + have, sizeof err - 1 - have) : read(s->err, err + 2048, 2047); if (q > 0 && have < sizeof err - 1) have += (size_t)q; err[have] = 0; double len = 0; if (!known && have) { char *d = strstr(err, "Duration: "); int hh, mm; double ss; if (d && strchr(d, '\n')) { known = 1; if (sscanf(d + 10, "%d:%d:%lf", &hh, &mm, &ss) == 3) len = hh * 3600 + mm * 60 + ss; } }
        pthread_mutex_lock(&world); int mine = snd.gen == s->gen; if (mine) { if (len > 0) snd.length = len; double at_ = s->start + bytes / 192000. - .14; snd.at = at_ < s->start ? s->start : at_; int l = (int)(100 + 20 * log10(sqrt(sum / (k ? k : 1)) / 32768 + 1e-9) * 2); snd.level = l < 0 ? 0 : l > 100 ? 100 : l; l = (int)(loud / (k ? k : 1) / 20000 * 255); snd.loud = l > 255 ? 255 : l; } pthread_mutex_unlock(&world); if (!mine) break; }
    close(s->to); close(s->from); int st; if (snd.gen != s->gen) kill(-s->player, SIGTERM); waitpid(s->player, &st, 0); kill(-s->reader, SIGTERM); if (!bytes && snd.gen == s->gen) { ssize_t q; while (have < sizeof err - 1 && (q = read(s->err, err + have, sizeof err - 1 - have)) > 0) have += (size_t)q; err[have] = 0; char *last = err; for (char *c = err; *c; c++) if (*c == '\n' && c[1]) last = c + 1; fprintf(stderr, "this cannot be played: %s\n", last); } close(s->err); waitpid(s->reader, &st, 0); post(sound_over, NULL, NULL, bytes > 0, s->gen, NULL); free(s); return NULL;
}
static void sound_quiet(void) { pthread_mutex_lock(&world); snd.gen++; pthread_mutex_unlock(&world); if (snd.playing) { kill(-snd.player, SIGTERM); kill(-snd.reader, SIGTERM); } snd.playing = snd.level = 0; }
static void sound_from(double at) {
    sound_quiet(); if (!snd.what) return; Playing *s = calloc(1, sizeof *s); if (!s) return; char start[40]; snprintf(start, sizeof start, "%.2f", at); int online = !strncmp(snd.what, "http", 4); char *a[24]; int n = 0; a[n++] = "ffmpeg"; a[n++] = "-hide_banner"; a[n++] = "-nostdin"; a[n++] = "-nostats"; if (online) { a[n++] = "-reconnect"; a[n++] = "1"; a[n++] = "-reconnect_streamed"; a[n++] = "1"; } if (at > 0) { a[n++] = "-ss"; a[n++] = start; } a[n++] = "-i"; a[n++] = snd.what; a[n++] = "-vn"; a[n++] = "-f"; a[n++] = "s16le"; a[n++] = "-ar"; a[n++] = "48000"; a[n++] = "-ac"; a[n++] = "2"; a[n++] = "-"; a[n] = NULL;
    const char *own_player = getenv("O2APP_PLAYER"); char *pw[] = {"pw-play", "-a", "--rate", "48000", "--channels", "2", "--format", "s16", "-", NULL}, *mine[] = {"sh", "-c", (char *)own_player, NULL}; s->gen = snd.gen; s->start = at; s->reader = spawn(a, NULL, &s->from, &s->err); s->player = spawn(own_player ? mine : pw, &s->to, NULL, NULL); if (s->reader < 0 || s->player < 0) { free(s); return; } snd.reader = s->reader; snd.player = s->player; snd.at = at; snd.playing = 1; thread(play_through, s);
}
void sound_play(const char *what) { sound_quiet(); char *w = strdup(what); free(snd.what); snd.what = w; snd.length = 0; sound_from(0); }
void sound_pause(void) { if (snd.playing) { sound_quiet(); dirty = 1; } }
void sound_resume(void) { if (!snd.playing && snd.what) sound_from(snd.length > 0 && snd.at < snd.length - .3 ? snd.at : 0); }
void sound_seek(double s) { if (!snd.what || snd.length <= 0) return; s = s < 0 ? 0 : s > snd.length ? snd.length : s; if (snd.playing) sound_from(s); else snd.at = s; }
void sound_stop(void) { sound_quiet(); free(snd.what); snd.what = NULL; snd.at = snd.length = 0; }
void sound_volume(int v) { snd.volume = v < 0 ? 0 : v > 100 ? 100 : v; }
int sound_playing(void) { return snd.playing; } int sound_level(void) { return snd.playing ? snd.level : 0; } double sound_at(void) { return snd.at; } double sound_length(void) { return snd.length; }
void on_sound_end(void (*f)(int ok)) { snd.ended = f; }
static void world_ends(void) { sound_quiet(); for (int i = 0; i < 64; i++) if (links[i] && !links[i]->closed && links[i]->pid > 0) kill(-links[i]->pid, SIGTERM); }

/* ---- pictures: the app's own, files, addresses. PNG through libpng; the rest is made one by ffmpeg first ---- */
typedef struct { void *opaque; uint32_t version, width, height, format, flags, colours, bad; char message[64]; } PngImage;
typedef struct { uint32_t *px; int w, h, tone; unsigned used; } Fitted;
typedef struct Picture { Fitted fit[2]; struct Picture *next; char *name; uint32_t *px; int w, h, state, solid; unsigned made, used; double again; struct timespec at; } Picture;   /* state 0 on its way, 1 here, -1 there is none */
static Picture *pictures; static size_t pictures_size; static unsigned frame_no; static const O2Picture *own_pictures; static char picture_folder[600]; static int tone;
void o2_pictures_are(const O2Picture *p) { own_pictures = p; }
static int png(Picture *p, const void *data, size_t size, const char *file) {
    static int (*from_file)(PngImage *, const char *), (*from_memory)(PngImage *, const void *, size_t), (*finish)(PngImage *, const void *, void *, int32_t, void *); static void (*drop)(PngImage *); static pthread_mutex_t one = PTHREAD_MUTEX_INITIALIZER;
    pthread_mutex_lock(&one); if (!finish) { void *l = dlopen("libpng16.so.16", RTLD_NOW); if (l) { *(void **)&from_file = dlsym(l, "png_image_begin_read_from_file"); *(void **)&from_memory = dlsym(l, "png_image_begin_read_from_memory"); *(void **)&drop = dlsym(l, "png_image_free"); *(void **)&finish = dlsym(l, "png_image_finish_read"); } } int there = from_file && from_memory && drop && finish; pthread_mutex_unlock(&one); if (!there) return 0;
    PngImage g = {.version = 1}; if (!(data ? from_memory(&g, data, size) : from_file(&g, file))) return 0; if (!g.width || !g.height || g.width > 8000 || g.height > 8000) { drop(&g); return 0; } g.format = 0x13;   /* blue, green, red, how solid */
    uint32_t *b = malloc((size_t)g.width * g.height * 4); if (!b || !finish(&g, NULL, b, 0, NULL)) { drop(&g); free(b); return 0; } p->px = b; p->w = (int)g.width; p->h = (int)g.height; p->solid = 1; for (size_t i = 0; i < (size_t)p->w * p->h; i++) if (b[i] >> 24 != 255) { p->solid = 0; break; } return 1;
}
static uint64_t hash_of(const char *s) { uint64_t h = 14695981039346656037u; for (; *s; s++) h = (h ^ (unsigned char)*s) * 1099511628211u; return h; }
static void picture_come(Ev *e) { Picture *n = (Picture *)e->link; Picture *p = pictures; while (p && strcmp(p->name, n->name)) p = p->next; if (p && !p->state) { p->state = n->px ? 1 : -1; p->px = n->px; p->w = n->w; p->h = n->h; p->solid = n->solid; pictures_size += (size_t)p->w * p->h * 4; } else free(n->px); if (p && p->state < 0) p->again = seconds() + 20; if (!n->px && e->code != 1) fprintf(stderr, "there is no picture %s\n", n->name); free(n->name); free(n); }
static void tidy(const char *folder) { DIR *d = opendir(folder); struct dirent *e; time_t old = time(NULL) - 14 * 86400; if (!d) return; while ((e = readdir(d))) { struct stat st; if (strlen(e->d_name) == 20 && !strcmp(e->d_name + 16, ".png") && !fstatat(dirfd(d), e->d_name, &st, AT_SYMLINK_NOFOLLOW) && S_ISREG(st.st_mode) && st.st_mtime < old) unlinkat(dirfd(d), e->d_name, 0); } closedir(d); }
static void picture_job(Job *j) {   /* its name is in file: an address, or a file that is not a PNG */
    static int tidied; char folder[700], kept[760], raw[800]; const char *home = getenv("HOME"), *base = getenv("O2APP_CACHE"); if (base) snprintf(folder, sizeof folder, "%s", base); else snprintf(folder, sizeof folder, "%s/.cache/o2rca-apps", home ? home : "/tmp"); make_folders(folder); if (!__sync_lock_test_and_set(&tidied, 1)) tidy(folder);
    snprintf(kept, sizeof kept, "%s/%016llx.png", folder, (unsigned long long)hash_of(j->file)); snprintf(raw, sizeof raw, "%s.%d.%lx", kept, (int)getpid(), (unsigned long)pthread_self()); int online = !strncmp(j->file, "http", 4), code = 0; Picture *p = calloc(1, sizeof *p); if (!p) return; p->name = strdup(j->body ? j->body : j->file);
    if (!online || !png(p, NULL, 0, kept)) { char why[200] = ""; int ok = 1; if (online) { Gather g = {.to = fopen(raw, "we")}; ok = g.to && get(NULL, j->file, NULL, NULL, 0, &g, &code, why, sizeof why); if (g.to) fclose(g.to); }
        if (ok && !(online && png(p, NULL, 0, raw))) { char made[840]; snprintf(made, sizeof made, "%s.png", raw); char *a[] = {"ffmpeg", "-loglevel", "quiet", "-nostdin", "-y", "-i", online ? raw : (char *)j->file, "-frames:v", "1", "-vf", "scale='min(1440,iw)':-1", "-f", "image2", "-c:v", "png", made, NULL}; int st; pid_t c = spawn(a, NULL, NULL, NULL); if (c > 0) waitpid(c, &st, 0); if (png(p, NULL, 0, made) && online) rename(made, kept); else unlink(made); if (online) unlink(raw); }
        else if (online) { if (ok) rename(raw, kept); else unlink(raw); } }
    post(picture_come, NULL, (Link *)p, 1, 0, NULL);
}
static void unfit(Picture *p) { for (int i = 0; i < 2; i++) if (p->fit[i].px) { pictures_size -= (size_t)p->fit[i].w * p->fit[i].h * 4; free(p->fit[i].px); p->fit[i] = (Fitted){0}; } }
static void spare_room(void) { while (pictures_size > 160u << 20) { Picture *old = NULL; for (Picture *p = pictures; p; p = p->next) if (p->state == 1 && p->used + 2 < frame_no && (!old || p->used < old->used)) old = p; if (!old) return; Picture **at = &pictures; while (*at != old) at = &(*at)->next; *at = old->next; unfit(old); pictures_size -= (size_t)old->w * old->h * 4; free(old->px); free(old->name); free(old); } }
static Picture *picture_of(const char *name) {
    struct stat st; char at[1300]; int online = !strncmp(name, "http://", 7) || !strncmp(name, "https://", 8); const O2Picture *o = NULL; Picture *p = pictures; while (p && strcmp(p->name, name)) p = p->next;
    if (p && designing && p->state) { snprintf(at, sizeof at, "%s/%s", picture_folder, name); if (!stat(at, &st) && memcmp(&st.st_mtim, &p->at, sizeof p->at)) { unfit(p); if (p->state == 1) pictures_size -= (size_t)p->w * p->h * 4; free(p->px); p->px = NULL; p->state = -2; } }
    if (p && p->state == -1 && p->again > 0 && seconds() > p->again) p->state = -2, p->again = 0;
    if (p && p->state != -2) { p->used = frame_no; return p->state == 1 ? p : NULL; } if (!p) { spare_room(); p = calloc(1, sizeof *p); if (!p) return NULL; p->name = strdup(name); p->next = pictures; pictures = p; } p->used = frame_no; p->state = 0;
    if (!online) { for (o = own_pictures; o && o->name && strcmp(o->name, name); o++); if (o && !o->name) o = NULL; int here_ = 0; if (o) here_ = png(p, o->data, o->size, NULL); else { if (*name == '/') snprintf(at, sizeof at, "%s", name); else if (designing) snprintf(at, sizeof at, "%s/%s", picture_folder, name); else snprintf(at, sizeof at, "%s", app_file(name)); if (!stat(at, &st)) p->at = st.st_mtim; else { fprintf(stderr, "there is no picture %s\n", name); p->state = -1; return NULL; } char sig[8] = ""; int fd = open(at, O_RDONLY | O_CLOEXEC); if (fd >= 0) { if (read(fd, sig, 8) < 0) {} close(fd); } if (memcmp(sig, "\211PNG", 4)) { queue_job(NULL, "", NULL, name, at, NULL, 0); return NULL; } here_ = png(p, NULL, 0, at); }
        p->state = here_ ? 1 : -1; static unsigned made; p->made = ++made; if (here_) pictures_size += (size_t)p->w * p->h * 4; else fprintf(stderr, "%s cannot be shown\n", name); return here_ ? p : NULL; }
    if (designing) { p->state = -1; return NULL; } queue_job(NULL, "", NULL, NULL, name, NULL, 0); return NULL;
}
void draw_tone(int t) { tone = t; }
static uint32_t toned(uint32_t q) { if (!tone) return q; unsigned l = ((q >> 16 & 255) * 77 + (q >> 8 & 255) * 150 + (q & 255) * 29) >> 8; if (tone == 2) { l = 255 - l; } return (q & 0xff000000u) | l << 16 | l << 8 | l; }
/* On the phone a picture is handed to the shell once, about as big as it is shown, and after that only named. */
#define HANDED 191   /* the last one is a face, calls.h */
static struct { unsigned made, used; int level, tone; size_t size; } handed[HANDED];
static int hand_over(Picture *p, int level) {
    int best = 0; size_t all = 0; for (int i = 0; i < HANDED; i++) { if (handed[i].made == p->made && handed[i].level == level && handed[i].tone == tone) { handed[i].used = frame_no; return i; } if (handed[i].used < handed[best].used) best = i; all += handed[i].size; }
    int m = 1 << level, w = (p->w + m - 1) / m, h = (p->h + m - 1) / m; size_t n = (size_t)w * h * 4;
    while (all + n > (96u << 20)) { int old = -1; for (int i = 0; i < HANDED; i++) if (handed[i].size && handed[i].used + 2 <= frame_no && (old < 0 || handed[i].used < handed[old].used)) old = i; if (old < 0) return -1; all -= handed[old].size; handed[old].size = handed[old].made = handed[old].used = 0; say("pic %d 0 0\n", old); best = old; }
    if (handed[best].made && handed[best].used + 2 > frame_no) return -1;   /* all in use */
    uint8_t *b = malloc(n); int fd = b ? memfd_create("picture", MFD_CLOEXEC) : -1; if (fd < 0) { free(b); return -1; }
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { unsigned r = 0, g = 0, bl = 0, a = 0, k = 0; for (int v = j * m; v < (j + 1) * m && v < p->h; v++) for (int u = i * m; u < (i + 1) * m && u < p->w; u++) { uint32_t q = p->px[(size_t)v * p->w + u]; unsigned t = q >> 24; r += (q >> 16 & 255) * t; g += (q >> 8 & 255) * t; bl += (q & 255) * t; a += t; k++; }
        uint32_t q = a ? toned((a / k) << 24 | (r / a) << 16 | (g / a) << 8 | bl / a) : 0; uint8_t *o = b + ((size_t)j * w + i) * 4; o[0] = q >> 16; o[1] = q >> 8; o[2] = q; o[3] = q >> 24; }
    size_t k = 0; ssize_t g; while (k < n && (g = write(fd, b + k, n - k)) > 0) k += (size_t)g; free(b);
    char s[60]; struct iovec v = {s, (size_t)snprintf(s, sizeof s, "pic %d %d %d", best, w, h)}; union { struct cmsghdr h; char b[CMSG_SPACE(sizeof fd)]; } c = {0}; struct msghdr q = {.msg_iov = &v, .msg_iovlen = 1, .msg_control = c.b, .msg_controllen = sizeof c.b};
    struct cmsghdr *e = CMSG_FIRSTHDR(&q); e->cmsg_level = SOL_SOCKET; e->cmsg_type = SCM_RIGHTS; e->cmsg_len = CMSG_LEN(sizeof fd); memcpy(CMSG_DATA(e), &fd, sizeof fd); int ok = k == n && sendmsg(out_fd, &q, MSG_NOSIGNAL) > 0; close(fd); if (!ok) return -1;
    handed[best].made = p->made; handed[best].level = level; handed[best].tone = tone; handed[best].size = n; handed[best].used = frame_no; return best;
}
/* Fills the place and is cut, or fits wholly inside. 0: it is not here (yet). */
int draw_picture(const char *name, double x, double y, double w, double h, int cut) {
    if (!name || !*name) return 0; Picture *p = picture_of(name); if (!p) return 0; x += org_x; y += org_y; double k = cut ? fmax(w / p->w, h / p->h) : fmin(w / p->w, h / p->h); if (!cut) { x += (w - p->w * k) / 2; y += (h - p->h * k) / 2; w = p->w * k; h = p->h * k; }
    if (phone) { double s = 1 / (k * Z); int level = 0; while (s >= 2 || (p->w >> level) > 2048 || (p->h >> level) > 2048) s /= 2, level++; int x0 = (int)lround(x - VX), y0 = (int)lround(y - VY), x1 = (int)lround(x + w - VX), y1 = (int)lround(y + h - VY);
        if (cut) { double pw = p->w * k, ph = p->h * k; x0 = (int)lround(x + (w - pw) / 2 - VX); x1 = (int)lround(x + (w + pw) / 2 - VX); y0 = (int)lround(y + (h - ph) / 2 - VY); y1 = (int)lround(y + (h + ph) / 2 - VY); }
        if (x1 * Z <= clip_x0 || x0 * Z >= clip_x1 || y1 * Z <= clip_y0 || y0 * Z >= clip_y1) return 1; int id = hand_over(p, level); if (id < 0) return 1;
        int keep[4] = {clip_x0, clip_y0, clip_x1, clip_y1}; if (cut) { int a = (int)lround((x - VX) * Z), b = (int)lround((y - VY) * Z), c = (int)lround((x + w - VX) * Z), d = (int)lround((y + h - VY) * Z); if (a > clip_x0) clip_x0 = a; if (b > clip_y0) clip_y0 = b; if (c < clip_x1) clip_x1 = c; if (d < clip_y1) clip_y1 = d; }
        PUT(UD_PICTURE, (uint32_t)(id | (tone ? 1 << 16 : 0)), NULL, x0, y0, x1 - x0, y1 - y0); clip_x0 = keep[0]; clip_y0 = keep[1]; clip_x1 = keep[2]; clip_y1 = keep[3]; return 1; }
    int tw = (int)ceil(w * Z - .01), th = (int)ceil(h * Z - .01), ax = (int)floor((x - VX) * Z + .5), ay = (int)floor((y - VY) * Z + .5); if (tw < 1 || th < 1 || tw > 6000 || th > 6000) return 1;
    Fitted *f = NULL, *old = &p->fit[0]; for (int i = 0; i < 2; i++) { if (p->fit[i].px && p->fit[i].w == tw && p->fit[i].h == th && p->fit[i].tone == tone) f = &p->fit[i]; if (p->fit[i].used < old->used) old = &p->fit[i]; }
    if (!f) {   /* made once in this size, and after that only copied */
        f = old; uint32_t *b = malloc((size_t)tw * th * 4); if (!b) return 0; pictures_size -= f->px ? (size_t)f->w * f->h * 4 : 0; free(f->px); *f = (Fitted){b, tw, th, tone, 0}; pictures_size += (size_t)tw * th * 4;
        double s = 1 / (k * Z), x0 = (tw - p->w / s) / 2, y0 = (th - p->h / s) / 2; int n = s > 1.5 ? s > 3 ? 4 : 2 : 1;
        for (int j = 0; j < th; j++) for (int i = 0; i < tw; i++) { unsigned r = 0, g = 0, bl = 0, a = 0; for (int m = 0; m < n * n; m++) { int u = (int)((i - x0 + (m % n + .5) / n) * s), v = (int)((j - y0 + (m / n + .5) / n) * s); u = u < 0 ? 0 : u >= p->w ? p->w - 1 : u; v = v < 0 ? 0 : v >= p->h ? p->h - 1 : v; uint32_t q = p->px[(size_t)v * p->w + u]; unsigned t = q >> 24; bl += (q & 255) * t; g += (q >> 8 & 255) * t; r += (q >> 16 & 255) * t; a += t; }
            b[(size_t)j * tw + i] = a ? toned((a / (n * n)) << 24 | (r / a) << 16 | (g / a) << 8 | bl / a) : 0; } }
    f->used = frame_no; int l = ax < clip_x0 ? clip_x0 : ax, r = ax + tw > clip_x1 ? clip_x1 : ax + tw; if (r <= l) return 1;
    for (int j = ay < clip_y0 ? clip_y0 : ay; j < ay + th && j < clip_y1; j++) { const uint32_t *from = f->px + (size_t)(j - ay) * tw + (l - ax); uint32_t *to = px + (size_t)j * PW + l; if (p->solid) memcpy(to, from, (size_t)(r - l) * 4); else for (int i = 0; i < r - l; i++) if (from[i] >> 24) blend(l + i, j, from[i] | 0xff000000u, (from[i] >> 24) / 255.); }
    return 1;
}

/* ---- while it is not on the screen ---- */
static void (*note_opened)(const char *);
int app_visible(void) { return !unseen; }
void on_notification(void (*f)(const char *)) { note_opened = f; }
void notify(const char *title, const char *f, ...) {
    char t[400], h[81]; va_list l; va_start(l, f); vsnprintf(t, sizeof t, f, l); va_end(l); snprintf(h, sizeof h, "%s", title ? title : ""); for (char *c = h; *c; c++) if ((unsigned char)*c < 32) *c = ' '; for (char *c = t; *c; c++) if ((unsigned char)*c < 32) *c = ' ';
    if (phone) say("note %s\t%s\n", h, t); else { printf("notification: %s%s%s\n", h, *h ? ": " : "", t); toast("%s%s%s", h, *h ? ": " : "", t); }
}

/* ---- where the phone is: what the receiver says (NMEA), read as long as the app wants to know ---- */
static void (*gps_moved)(const Place *); static Place here_now = {.course = -1}; static volatile int gps_run;   /* the run that counts; an older thread ends */
double metres_between(double a, double b, double c, double d) { double r = M_PI / 180, x = sin((c - a) * r / 2), y = sin((d - b) * r / 2); return 12742000 * asin(fmin(1, sqrt(x * x + cos(a * r) * cos(c * r) * y * y))); }
static void gps_said(Ev *e) { if (e->code != gps_run || !gps_moved) return; Place p = here_now; int n = sscanf(e->text, "%lf %lf %lf %lf %lf %lf %d %d", &p.lat, &p.lon, &p.height, &p.accuracy, &p.speed, &p.course, &p.sure, &p.satellites); if (n == 8) { here_now = p; gps_moved(&here_now); } }
static void gps_refused(void) { if (!gps_moved) return; void (*f)(const Place *) = gps_moved; here_now.sure = 0; here_now.refused = 1; gps_run++; gps_moved = NULL; f(&here_now); dirty = 1; }
static void gps_tell(int run, const Place *p) { char *t = NULL; if (asprintf(&t, "%.8f %.8f %.1f %.1f %.2f %.1f %d %d", p->lat, p->lon, p->height, p->accuracy, p->speed, p->course, p->sure, p->satellites) > 0) post(gps_said, NULL, NULL, 1, run, t); }
static double nmea_deg(const char *v, const char *h) { double q = atof(v), d = floor(q / 100); d += (q - d * 100) / 60; return *h == 'S' || *h == 'W' ? -d : d; }
static void nmea(char *l, Place *p, double *fixed, int run) {
    l[strcspn(l, "\r")] = 0; char *star = strrchr(l, '*'); if (*l != '$' || !star) return; unsigned x = 0; for (char *c = l + 1; c < star; c++) x ^= (unsigned char)*c; if (strlen(star) < 3 || x != strtoul(star + 1, NULL, 16)) return; *star = 0;
    char *f[24] = {0}, *s = l; int n = 0; while (n < 24 && (f[n] = strsep(&s, ","))) n++; if (strlen(f[0]) < 6) return; const char *k = f[0] + 3;
    if (!strcmp(k, "GGA") && n > 9) { p->satellites = atoi(f[7]); if (atoi(f[6])) { p->accuracy = fmax(4, (*f[8] ? atof(f[8]) : 9) * 5); p->height = atof(f[9]); } }
    else if (!strcmp(k, "RMC") && n > 8) { p->sure = *f[2] == 'A' && *f[3] && *f[5]; if (p->sure) { p->lat = nmea_deg(f[3], f[4]); p->lon = nmea_deg(f[5], f[6]); p->speed = atof(f[7]) * .514444; if (*f[8] && p->speed > .7) p->course = atof(f[8]); *fixed = seconds(); } gps_tell(run, p); }
}
static void *gps_listens(void *arg) {
    int run = (int)(intptr_t)arg; const char *way = getenv("O2APP_NMEA"); Place p = {.course = -1}; double fixed = 0;
    if (!phone && !way) {   /* a computer has no receiver: a walk around Red Square */
        printf("pretend GPS: a walk in Moscow (this computer has none)\n"); for (double t = 0; run == gps_run; t += .01) { p = (Place){55.7539 + .002 * sin(t), 37.6208 + .0035 * cos(t), 150, 5, 2.2, fmod(720 - t * 180 / M_PI, 360), 1, 9, 0}; gps_tell(run, &p); usleep(1000000); } return NULL; }
    while (run == gps_run) {
        struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons((uint16_t)(way ? atoi(way) : 10110)), .sin_addr.s_addr = htonl(INADDR_LOOPBACK)}; int s = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0); struct timeval wait = {1, 0}; if (s >= 0) setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &wait, sizeof wait);
        if (s >= 0 && !connect(s, (void *)&a, sizeof a)) { char b[4096]; size_t have_ = 0; ssize_t n = 1; while (run == gps_run && n) { n = recv(s, b + have_, sizeof b - 1 - have_, 0); if (n < 0) { if (errno != EAGAIN && errno != EINTR) break; n = 1; } else have_ += (size_t)n; b[have_] = 0; char *q = b, *e; while ((e = strchr(q, '\n'))) { *e = 0; nmea(q, &p, &fixed, run); q = e + 1; } have_ = strlen(q); memmove(b, q, have_ + 1); if (have_ > sizeof b - 2) have_ = 0; } }
        if (s >= 0) close(s); if (run != gps_run) break; p.sure = 0; p.satellites = 0; gps_tell(run, &p); usleep(1000000); }
    return NULL;
}
void gps_start(void (*moved_)(const Place *)) { if (gps_moved) { gps_moved = moved_; return; } if (!moved_) return; gps_moved = moved_; here_now = (Place){.course = -1}; int run = ++gps_run; if (phone) say("gps 1\n"); thread(gps_listens, (void *)(intptr_t)run); }
void gps_stop(void) { if (!gps_moved) return; gps_moved = NULL; gps_run++; if (phone) say("gps 0\n"); }
