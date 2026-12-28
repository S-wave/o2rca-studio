/* What C# needs and C does not have: texts that clean up after themselves, lists, dictionaries. Used only by the C that cs.py writes.
 * Memory: everything comes from cs_new() and is never given back by hand. Between two events, when no C# is running, what can no longer
 * be reached from the fields and from the controls' Tag is freed. So nothing has to be looked for on the stack.
 * An async method runs on a small stack of its own: await puts it aside, and the window goes on. Those stacks are looked through. */
#ifndef CS_H
#define CS_H
#include "o2app.h"
#include <limits.h>
#include <math.h>
#include <setjmp.h>
#include <stddef.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef const char *Str;
typedef struct { int n, cap; void *v; int wide; } CsList;                /* List<T>, T[] and T[,], where wide is how many are in a row */
typedef struct CsType { const char *name; const struct CsType *up; const struct CsFace *faces; void *const *vt; Str (*text)(void *o); int plain; } CsType;   /* what a class is; faces: its interfaces; vt: its virtual methods */
typedef struct CsFace { const CsType *is; void *const *vt; } CsFace;
typedef struct { const CsType *is; double v[2]; } CsBox;                  /* a string, a number, a list, ... as an object */
typedef struct CsFn { void *code, *me; struct CsFn *next; } CsFn;         /* a => or a method, with what belongs to it. next: added with += */
typedef struct CsTry { struct CsTry *up; const CsType *const *takes; int all, inside; void *caught; jmp_buf j; } CsTry;
typedef struct CsTask { int done; void *ex; double v[2]; CsList *waiting; } CsTask;
typedef struct { CsList *keys, *vals; int *at, room, words; } CsDict;     /* at: a hash table of places in keys, -1: free */
typedef struct { CsDict *d; int i; } CsPair;
void *cs_new(size_t size, int plain);                                    /* plain: holds no pointers */
void cs_in(void); void cs_out(void);                                     /* around everything the runtime calls */
void cs_root(void *where);
_Noreturn void cs_die(int signal, const char *file, int line, const char *format, ...) __attribute__((format(printf, 4, 5)));
Str cs_str(const char *s); Str cs_cat(int n, ...); Str cs_int(long long n); Str cs_num(double d); Str cs_char(int c); Str cs_enum(int v, const char *names);
Str cs_fmt(double d, const char *f); Str cs_fmt_int(long long n, const char *f); Str cs_date(long long t, const char *f); int cs_date_part(long long t, int part);
int cs_length(Str s); int cs_letter(Str s, int i, const char *file, int line); Str cs_sub(Str s, int from, int n, const char *file, int line); int cs_find(Str s, Str what, int last); Str cs_case(Str s, int up); Str cs_trim(Str s, int ends); Str cs_replace(Str s, Str a, Str b);
CsList *cs_split(Str s, Str by); Str cs_join(Str by, CsList *l); int cs_ends(Str s, Str end); int cs_parse(Str s, double *to, int whole); double cs_parsed(Str s, int whole, const char *file, int line);
CsList *cs_list(int n, size_t size, const char *file, int line); void *cs_push(CsList *l, size_t size); void *cs_insert(CsList *l, int i, size_t size, const char *file, int line); void cs_drop(CsList *l, int i, size_t size, const char *file, int line);
int cs_where(CsList *l, const void *what, size_t size, int words); void cs_sort(CsList *l, size_t size, int how); void cs_reverse(CsList *l, size_t size);
CsDict *cs_dict(int words); int cs_key(CsDict *d, Str s, long long k); void *cs_val(CsDict *d, Str s, long long k, size_t size, int add, const char *file, int line); int cs_undict(CsDict *d, Str s, long long k, size_t size); void cs_dict_clear(CsDict *d);
void cs_print(Str s, int line); int cs_random(int from, int to); CsList *cs_controls(Form *f);
static inline int cs_same(Str a, Str b) { return a == b || (a && b && !strcmp(a, b)); }
static inline void *cs_ok(const void *p, const char *file, int line) { if (__builtin_expect(!p, 0)) cs_die(11, file, line, "this is null, there is nothing in it"); return (void *)p; }
static inline void *cs_at(CsList *l, int i, size_t size, const char *file, int line) { cs_ok(l, file, line); if (__builtin_expect((unsigned)i >= (unsigned)l->n, 0)) cs_die(5, file, line, "row %d does not exist, there are %d (counted from 0)", i, l->n); return (char *)l->v + (size_t)i * size; }
static inline int cs_len(CsList *l, const char *file, int line) { return ((CsList *)cs_ok(l, file, line))->n; }
void *cs_box(const CsType *t, const void *v, size_t size); void *cs_unbox(void *o, const CsType *t, const char *file, int line); int cs_isa(const void *o, const CsType *t); void *cs_cast(void *o, const CsType *t, const char *file, int line); Str cs_text(void *o); void *cs_some(const void *v, size_t size);
void *const *cs_face(void *o, const CsType *t, const char *file, int line);
CsFn *cs_fn(void *code, int n, ...); CsFn *cs_bind(void *code, void *me); CsFn *cs_plus(CsFn *a, CsFn *b); CsFn *cs_minus(CsFn *a, CsFn *b);
extern CsTry *cs_trying; void cs_try(CsTry *t, const CsType *const *takes, int all); _Noreturn void cs_throw(void *ex, const char *file, int line); _Noreturn void cs_again(void *ex);
CsTask *cs_go(CsFn *f, int alone); CsTask *cs_self(void); void *cs_await(CsTask *t, const char *file, int line); CsTask *cs_task(void); CsTask *cs_delay(double ms); void cs_done(CsTask *t);
void cs_on(Control *c, size_t which, CsFn *f, int how); void cs_plain(void *f, Control *c);   /* how: 1 +=, -1 -=, 0 = */
extern const char *cs_file; extern int cs_line; static inline int cs_from(const char *file, int line) { cs_file = file; cs_line = line; return 0; }   /* who called own.cs */
CsList *cs_grid(int rows, int wide, size_t size, const char *file, int line); CsList *cs_letters(Str s); CsList *cs_pairs(CsDict *d); int cs_order(Str a, Str b); Str cs_times(int c, int n); long long cs_time(int y, int mo, int d, int h, int mi, int s); long long cs_day(long long t); long long cs_today(void); Str cs_span(double s);
static inline void *cs_cell(CsList *l, int y, int x, size_t size, const char *file, int line) { cs_ok(l, file, line); if (__builtin_expect((unsigned)x >= (unsigned)l->wide || (unsigned)y >= (unsigned)(l->wide ? l->n / l->wide : 0), 0)) cs_die(5, file, line, "[%d, %d] does not exist, it is %d by %d (counted from 0)", y, x, l->wide ? l->n / l->wide : 0, l->wide); return (char *)l->v + ((size_t)y * (size_t)l->wide + (size_t)x) * size; }
static inline long long cs_nz(long long n, const char *file, int line) { if (__builtin_expect(!n, 0)) cs_die(8, file, line, "divided by zero"); return n; }
static inline void *cs_raw(CsList *l) { return l ? l->v : NULL; }
#define CS_THIS(T, p) ((T *)(p))
#define HERE __FILE__, __LINE__
#define OK(T, p) ((T *)cs_ok(p, HERE))
static const char *const cs_moods[] = {"calm", "closed", "curious", "focused", "happy", "smug", "bored", "surprised", "singing", "angry"};

#define CS_LENT 128
#ifdef CS_MAIN
#include <signal.h>
#include <sys/mman.h>
#include <ucontext.h>
extern void *(*const cs_make)(int kind, Str text); extern const struct CsEvent { size_t which; void (*f)(Control *); } cs_events[];
extern double (*o2_also)(double now);
extern Form **const cs_forms[]; extern void (*const cs_starts[])(void);
typedef struct Block { struct Block *next; size_t size; int plain, seen; } Block;
typedef struct Co { struct Co *next; ucontext_t here, back; char *stack; CsFn *f; CsTask *task; CsTry *trying; int alone, over, base; } Co;
#define CO_STACK (1 << 20)
static Co *awake, *resting, *co; static Co **ready; static int ready_n, ready_room;
static struct { double at; CsTask *t; } *waits; static int waits_n, waits_room;
static struct Lent { CsFn *f; const char *key; int once; } lent[CS_LENT];
typedef struct Event { struct Event *next; Control *c; size_t which; CsFn *f; } Event; static Event *events;
static Block *all; static size_t fresh, kept; static int inside, started; static void **roots[4096]; static int root_n;
void cs_root(void *where) { if (root_n < 4096) roots[root_n++] = where; }
void *cs_new(size_t size, int plain) { Block *b = calloc(1, sizeof *b + size + 1); if (!b) { puts("There is no memory left."); abort(); } b->size = size; b->plain = plain; b->next = all; all = b; fresh += size + sizeof *b; return b + 1; }
static Block **table, **todo; static size_t room, todo_n;
static void look(void *p) { if (!p) return; for (size_t h = ((size_t)p >> 4) * 11400714819323198485ull & (room - 1);; h = (h + 1) & (room - 1)) { Block *b = table[h]; if (!b) return; if (b + 1 == p) { if (!b->seen) { b->seen = 1; if (!b->plain) todo[todo_n++] = b; } return; } } }
static int by_place(const void *a, const void *b) { Block *x = *(Block *const *)a, *y = *(Block *const *)b; return (x > y) - (x < y); }
static uintptr_t sp_of(Co *c) {
#if defined(__aarch64__)
    return c->here.uc_mcontext.sp;
#else
    return (uintptr_t)c->here.uc_mcontext.gregs[REG_RSP];
#endif
}
static void near(Block **row, size_t n, void **from, void **to) {
    if (n) for (; from < to; from++) { char *p = *from; if (p < (char *)row[0] || p > (char *)(row[n - 1] + 1) + row[n - 1]->size) continue; size_t a = 0, b = n; while (b - a > 1) { size_t m = (a + b) / 2; if ((char *)row[m] <= p) a = m; else b = m; } if (p <= (char *)(row[a] + 1) + row[a]->size) look(row[a] + 1); }
}
static void clean(void) {
    size_t n = 0; for (Block *b = all; b; b = b->next) n++; room = 64; while (room < n * 2) room *= 2;
    table = calloc(room, sizeof *table); todo = malloc((n + 1) * sizeof *todo); todo_n = 0; if (!table || !todo) { free(table); free(todo); return; }
    for (Block *b = all; b; b = b->next) { size_t h = ((size_t)(b + 1) >> 4) * 11400714819323198485ull & (room - 1); while (table[h]) h = (h + 1) & (room - 1); table[h] = b; }
    for (int i = 0; i < root_n; i++) look(*roots[i]);
    for (int f = 0; cs_forms[f]; f++) if (*cs_forms[f]) { Form *w = *cs_forms[f]; look(w->tag); for (int i = 0; i < w->count; i++) look(w->controls[i]->tag); }
    for (int i = 0; i < CS_LENT; i++) look(lent[i].f); for (int i = 0; i < waits_n; i++) look(waits[i].t); for (Event *e = events; e; e = e->next) look(e->f);
    if (awake) {   /* on their stacks may also be a place in the middle of something */
        Block **row = malloc((n + 1) * sizeof *row); size_t k = 0; if (!row) { free(table); free(todo); return; } for (Block *b = all; b; b = b->next) row[k++] = b; qsort(row, k, sizeof *row, by_place);
        for (Co *c = awake; c; c = c->next) { look(c->f); look(c->task); near(row, k, (void **)&c->here, (void **)(&c->here + 1)); near(row, k, (void **)(sp_of(c) & ~7ul), (void **)(c->stack + CO_STACK)); } free(row); }
    while (todo_n) { Block *b = todo[--todo_n]; void **p = (void **)(b + 1); for (size_t i = 0; i < b->size / sizeof *p; i++) look(p[i]); }
    kept = 0; for (Block **at = &all; *at;) { Block *b = *at; if (b->seen) { b->seen = 0; kept += b->size + sizeof *b; at = &b->next; } else { *at = b->next; free(b); } }
    free(table); free(todo); fresh = 0;
}
static double also(double now);
static int often;   /* for tests: clean up after every event */
void cs_in(void) { inside++; if (!started) { started = 1; often = getenv("O2_CS_CLEAN") != NULL; o2_also = also; for (int i = 0; cs_starts[i]; i++) cs_starts[i](); } }
static void run(Co *c);
void cs_out(void) { if (inside == 1) while (ready_n) { Co *c = ready[0]; memmove(ready, ready + 1, (size_t)--ready_n * sizeof *ready); run(c); } if (!--inside && (often || fresh > (1 << 21) + kept)) clean(); }

/* ---- throw, catch */
CsTry *cs_trying; const char *cs_file = ""; int cs_line; static const char *thrown = ""; static int thrown_at;
void cs_try(CsTry *t, const CsType *const *takes, int every) { t->up = cs_trying; t->takes = takes; t->all = every; t->inside = inside - (co ? co->base : 0); cs_trying = t; }
int cs_isa(const void *o, const CsType *t) { if (!o) return 0; const CsType *is = *(const CsType *const *)o; for (const CsType *i = is; i; i = i->up) if (i == t) return 1; for (const CsFace *f = is->faces; f && f->is; f++) if (f->is == t) return 1; return 0; }
static int takes_it(void *ex) { for (CsTry *t = cs_trying; t; t = t->up) { if (t->all) return 1; for (const CsType *const *k = t->takes; k && *k; k++) if (!ex || cs_isa(ex, *k)) return 1; } return 0; }
static _Noreturn void stop(int sig, const char *file, int line, const char *what, const char *text) { printf("%s, line %d: %s%s\n", file, line, what, text); fflush(stdout); raise(sig == 5 || sig == 13 ? SIGTRAP : sig == 7 ? SIGBUS : sig == 8 ? SIGFPE : SIGSEGV); abort(); }
static _Noreturn void leap(void *ex) { CsTry *t = cs_trying; cs_trying = t->up; t->caught = ex; inside = t->inside + (co ? co->base : 0); _longjmp(t->j, 1); }
_Noreturn void cs_throw(void *ex, const char *file, int line) { cs_ok(ex, file, line); thrown = file; thrown_at = line; if (takes_it(ex)) leap(ex); char w[300]; snprintf(w, sizeof w, "%s nobody caught: ", (*(const CsType **)ex)->name); Str text = ((Str *)ex)[1]; stop(7, file, line, w, text ? text : ""); }
_Noreturn void cs_again(void *ex) { cs_throw(ex, thrown, thrown_at); }
void cs_die(int sig, const char *file, int line, const char *f, ...) { char t[600]; va_list a; va_start(a, f); vsnprintf(t, sizeof t, f, a); va_end(a); if (cs_make && takes_it(NULL)) cs_throw(cs_make(sig, cs_str(t)), file, line); stop(sig, file, line, "", t); }

/* ---- await */
static void put_ready(Co *c) { if (ready_n == ready_room) ready = realloc(ready, (size_t)(ready_room += 16) * sizeof *ready); ready[ready_n++] = c; }
CsTask *cs_task(void) { return cs_new(sizeof(CsTask), 0); }
CsTask *cs_self(void) { return co->task; }
void cs_done(CsTask *t) { if (t->done) return; t->done = 1; for (int i = 0; t->waiting && i < t->waiting->n; i++) put_ready(((Co **)t->waiting->v)[i]); t->waiting = NULL; }
static void body(void) {
    Co *c = co; CsTry t; cs_trying = NULL; if (!c->alone) cs_try(&t, NULL, 1);   /* what an async void throws stops the app; a Task keeps it for its await */
    if (c->alone || !_setjmp(t.j)) ((void (*)(void *))c->f->code)(c->f->me); else c->task->ex = t.caught;
    c = co; cs_done(c->task); c->over = 1; swapcontext(&c->here, &c->back); abort();
}
static void run(Co *c) {
    Co *was = co; CsTry *t = cs_trying; co = c; cs_trying = c->trying; c->base = inside; swapcontext(&c->back, &c->here); c->trying = cs_trying; cs_trying = t; co = was;
    if (c->over) { Co **at = &awake; while (*at != c) at = &(*at)->next; *at = c->next; c->next = resting; resting = c; c->f = NULL; c->task = NULL; }
}
CsTask *cs_go(CsFn *f, int alone) {
    Co *c = resting; if (c) resting = c->next; else { c = calloc(1, sizeof *c); c->stack = mmap(NULL, CO_STACK, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_STACK, -1, 0); if (c->stack == MAP_FAILED) { puts("There is no memory left for another async method."); abort(); } mprotect(c->stack, 4096, PROT_NONE); }
    CsTask *t = cs_task(); c->f = f; c->task = t; c->trying = NULL; c->alone = alone; c->over = 0; c->next = awake; awake = c; getcontext(&c->here); c->here.uc_stack.ss_sp = c->stack; c->here.uc_stack.ss_size = CO_STACK; c->here.uc_link = NULL; makecontext(&c->here, body, 0); run(c); return t;
}
void *cs_await(CsTask *t, const char *file, int line) { cs_ok(t, file, line); if (!t->done) { if (!t->waiting) t->waiting = cs_list(0, sizeof(Co *), file, line); *(Co **)cs_push(t->waiting, sizeof(Co *)) = co; swapcontext(&co->here, &co->back); } if (t->ex) cs_throw(t->ex, thrown, thrown_at); return t->v; }
CsTask *cs_delay(double ms) { CsTask *t = cs_task(); if (waits_n == waits_room) waits = realloc(waits, (size_t)(waits_room += 16) * sizeof *waits); waits[waits_n].at = seconds() + (ms > 0 ? ms / 1000 : 0); waits[waits_n++].t = t; return t; }
static double also(double now) {   /* asked by the app's loop: what is due, and when to come again */
    double next = now + 60; int due = 0; for (int i = 0; i < waits_n; i++) due |= waits[i].at <= now;
    if (due) { cs_in(); for (int i = 0; i < waits_n;) if (waits[i].at <= now) { CsTask *t = waits[i].t; waits[i] = waits[--waits_n]; cs_done(t); } else i++; cs_out(); }
    for (int i = 0; i < waits_n; i++) if (waits[i].at < next) next = waits[i].at; return next;
}
void cs_told(void **e, int ok, Str text) { CsTask *t = e[1]; if (ok) *(Str *)t->v = text; else t->ex = cs_make ? cs_make(7, text) : cs_box(&(const CsType){0}, "", 0); cs_done(t); }
void cs_told_int(void **e, int n) { CsTask *t = e[1]; *(int *)t->v = n; cs_done(t); }

/* ---- => and methods as values */
CsFn *cs_fn(void *code, int n, ...) { CsFn *f = cs_new(sizeof *f, 0); f->code = code; if (n) { void **e = cs_new((size_t)n * sizeof *e, 0); va_list a; va_start(a, n); for (int i = 0; i < n; i++) e[i] = va_arg(a, void *); va_end(a); f->me = e; } return f; }
CsFn *cs_bind(void *code, void *me) { CsFn *f = cs_new(sizeof *f, 0); f->code = code; f->me = me; return f; }
CsFn *cs_plus(CsFn *a, CsFn *b) { if (!a) return b; CsFn *f = cs_new(sizeof *f, 0); *f = *a; f->next = cs_plus(a->next, b); return f; }
CsFn *cs_minus(CsFn *a, CsFn *b) { if (!a || !b) return a; if (a->code == b->code && a->me == b->me) return a->next; CsFn *f = cs_new(sizeof *f, 0); *f = *a; f->next = cs_minus(a->next, b); return f; }
static int lend(CsFn *f, const char *key, int once) { int i = 0; if (key) for (; i < CS_LENT && !(lent[i].f && lent[i].key && !strcmp(lent[i].key, key)); i++); if (!key || i == CS_LENT) for (i = 0; i < CS_LENT && lent[i].f; i++); if (i == CS_LENT) { puts("More than " "128 => are still waiting to be called back."); abort(); } lent[i] = (struct Lent){f, key, once}; return i; }
static CsFn *lent_to(int i) { CsFn *f = lent[i].f; if (lent[i].once) lent[i].f = NULL; return f; }
void cs_plain(void *f, Control *c) { ((void (*)(Control *))f)(c); }
static void fire(Control *c, size_t which) { cs_in(); for (Event *e = events; e; e = e->next) if (e->c == c && e->which == which) { for (CsFn *f = e->f; f; f = f->next) ((void (*)(void *, Control *))f->code)(f->me, c); break; } cs_out(); }
void cs_on(Control *c, size_t which, CsFn *f, int how) {
    void (**at)(Control *) = (void (**)(Control *))((char *)c + which); Event *e = events; while (e && !(e->c == c && e->which == which)) e = e->next;
    if (!e) { e = calloc(1, sizeof *e); e->c = c; e->which = which; if (*at) e->f = cs_bind(cs_plain, (void *)*at); e->next = events; events = e; }
    e->f = how > 0 ? cs_plus(e->f, f) : how ? cs_minus(e->f, f) : f; int i = 0; while (cs_events[i].which != which) i++; *at = e->f ? cs_events[i].f : NULL;
}

/* ---- objects */
void *cs_box(const CsType *t, const void *v, size_t size) { if (!t->plain && size == sizeof(void *) && !*(void *const *)v) return NULL; CsBox *b = cs_new(sizeof *b, 0); b->is = t; memcpy(b->v, v, size); return b; }
void *cs_unbox(void *o, const CsType *t, const char *file, int line) { static double none[2]; if (!o && !t->plain) return none; cs_ok(o, file, line); if (((CsBox *)o)->is != t) cs_die(12, file, line, "this is a %s, not a %s", ((CsBox *)o)->is->name, t->name); return ((CsBox *)o)->v; }
void *cs_cast(void *o, const CsType *t, const char *file, int line) { if (o && !cs_isa(o, t)) cs_die(12, file, line, "this is a %s, not a %s", (*(const CsType **)o)->name, t->name); return o; }
Str cs_text(void *o) { if (!o) return ""; const CsType *t = *(const CsType **)o; Str s = t->text ? t->text(o) : t->name; return s ? s : ""; }
void *cs_some(const void *v, size_t size) { void *p = cs_new(size < 8 ? 8 : size, 1); memcpy(p, v, size); return p; }
void *const *cs_face(void *o, const CsType *t, const char *file, int line) { cs_ok(o, file, line); for (const CsFace *f = (*(const CsType **)o)->faces; f && f->is; f++) if (f->is == t) return f->vt; cs_die(12, file, line, "this is not a %s", t->name); }

static Str keep(const char *s, size_t n) { char *o = cs_new(n, 1); memcpy(o, s, n); return o; }
Str cs_str(const char *s) { return s ? keep(s, strlen(s)) : NULL; }
Str cs_cat(int n, ...) { va_list a, b; va_start(a, n); va_copy(b, a); size_t all_ = 0; for (int i = 0; i < n; i++) { Str s = va_arg(a, Str); if (s) all_ += strlen(s); } char *o = cs_new(all_, 1), *w = o; for (int i = 0; i < n; i++) { Str s = va_arg(b, Str); if (s) { size_t k = strlen(s); memcpy(w, s, k); w += k; } } va_end(a); va_end(b); return o; }
Str cs_int(long long n) { char t[32]; return keep(t, (size_t)snprintf(t, sizeof t, "%lld", n)); }
Str cs_num(double d) { if (isnan(d)) return "NaN"; if (isinf(d)) return d > 0 ? "∞" : "-∞"; char t[40]; for (int p = 15; p < 18; p++) { snprintf(t, sizeof t, "%.*g", p, d); if (strtod(t, NULL) == d) break; } char *e = strchr(t, 'e'); if (e) *e = 'E'; return cs_str(!strcmp(t, "-0") ? "0" : t); }
Str cs_char(int c) { char t[4]; size_t n; if (c < 0x80) t[0] = (char)c, n = 1; else if (c < 0x800) t[0] = (char)(0xc0 | c >> 6), t[1] = (char)(0x80 | (c & 63)), n = 2; else if (c < 0x10000) t[0] = (char)(0xe0 | c >> 12), t[1] = (char)(0x80 | (c >> 6 & 63)), t[2] = (char)(0x80 | (c & 63)), n = 3; else t[0] = (char)(0xf0 | c >> 18), t[1] = (char)(0x80 | (c >> 12 & 63)), t[2] = (char)(0x80 | (c >> 6 & 63)), t[3] = (char)(0x80 | (c & 63)), n = 4; return keep(t, n); }
Str cs_enum(int v, const char *names) {   /* "3=Red\n4=Blue\n" */
    for (const char *p = names; *p;) { char *e; long n = strtol(p, &e, 10); const char *nl = strchr(e, '\n'); if (n == v) return keep(e + 1, (size_t)(nl - e - 1)); p = nl + 1; } return cs_int(v); }
static Str thousands(const char *t) { const char *s = t + (*t == '-'), *dot = strchr(s, '.'); size_t n = dot ? (size_t)(dot - s) : strlen(s); char o[500]; size_t w = 0; if (*t == '-') o[w++] = '-'; for (size_t i = 0; i < n && w < 480; i++) { if (i && !((n - i) % 3)) o[w++] = ','; o[w++] = s[i]; } if (dot) while (*dot && w < 499) o[w++] = *dot++; return keep(o, w); }
Str cs_fmt(double d, const char *f) {   /* F1 N0 P0, and patterns: 0.00 00.0 #.## */
    char t[400]; int p = f[0] && f[1] ? atoi(f + 1) : 2; if (p > 20) p = 20; char k = (char)(f[0] & ~32);
    if (k == 'F') { snprintf(t, sizeof t, "%.*f", p, d); return cs_str(t); } if (k == 'N') { snprintf(t, sizeof t, "%.*f", p, d); return thousands(t); } if (k == 'P') { snprintf(t, sizeof t, "%.*f%%", p, d * 100); return cs_str(t); }
    if (*f != '0' && *f != '#') return cs_num(d); const char *dot = strchr(f, '.'); int least = 0, most = 0, whole = 0; for (const char *s = f; *s && *s != '.'; s++) whole += *s == '0'; if (dot) for (const char *s = dot + 1; *s; s++) { most += *s == '0' || *s == '#'; if (*s == '0') least = most; }
    snprintf(t, sizeof t, "%0*.*f", whole + (most ? most + 1 : 0) + (d < 0), most, d); char *end = t + strlen(t); for (int i = most; i > least && end[-1] == '0'; i--) *--end = 0; if (end > t && end[-1] == '.') *--end = 0; return cs_str(t);
}
Str cs_fmt_int(long long n, const char *f) { char t[64]; int p = f[0] && f[1] ? atoi(f + 1) : 0; if (p > 40) p = 40; char k = (char)(f[0] & ~32); if (k == 'D') { snprintf(t, sizeof t, "%s%0*lld", n < 0 ? "-" : "", p, n < 0 ? -n : n); return cs_str(t); } if (k == 'X') { snprintf(t, sizeof t, f[0] == 'X' ? "%0*llX" : "%0*llx", p, n < 0 && n >= INT_MIN ? (long long)(unsigned)n : n); return cs_str(t); } return cs_fmt((double)n, f); }
int cs_date_part(long long t, int part) { time_t s = (time_t)t; struct tm m; localtime_r(&s, &m); int v[] = {m.tm_year + 1900, m.tm_mon + 1, m.tm_mday, m.tm_hour, m.tm_min, m.tm_sec, m.tm_wday, m.tm_yday + 1}; return v[part]; }
Str cs_date(long long t, const char *f) {   /* yyyy MM dd HH mm ss ddd dddd MMM MMMM */
    char o[300]; size_t w = 0; time_t s = (time_t)t; struct tm m; localtime_r(&s, &m);
    while (*f && w < 250) { size_t n = 1; while (f[n] == *f) n++; const char *how = NULL; int v = -1; switch (*f) { case 'y': v = m.tm_year + 1900; if (n < 3) v %= 100; break; case 'M': if (n > 2) how = n == 3 ? "%b" : "%B"; else v = m.tm_mon + 1; break; case 'd': if (n > 2) how = n == 3 ? "%a" : "%A"; else v = m.tm_mday; break; case 'H': v = m.tm_hour; break; case 'h': v = (m.tm_hour + 11) % 12 + 1; break; case 'm': v = m.tm_min; break; case 's': v = m.tm_sec; break; }
        if (how) w += strftime(o + w, sizeof o - w, how, &m); else if (v >= 0) w += (size_t)snprintf(o + w, sizeof o - w, "%0*d", (int)(n > 4 ? 4 : n), v); else for (size_t i = 0; i < n && w < 250; i++) o[w++] = *f; f += n; }
    return keep(o, w);
}
static const char *step(const char *s) { s++; while (((unsigned char)*s & 0xc0) == 0x80) s++; return s; }
int cs_length(Str s) { int n = 0; if (!s) return 0; for (; *s; s++) n += ((unsigned char)*s & 0xc0) != 0x80; return n; }
int cs_letter(Str s, int i, const char *file, int line) {
    cs_ok(s, file, line); int n = 0; const char *p = s; for (; *p && n < i; n++) p = step(p); if (i < 0 || !*p) cs_die(5, file, line, "letter %d does not exist, there are %d (counted from 0)", i, cs_length(s));
    const unsigned char *u = (const unsigned char *)p; return *u < 0x80 ? *u : *u < 0xe0 ? (*u & 31) << 6 | (u[1] & 63) : *u < 0xf0 ? (*u & 15) << 12 | (u[1] & 63) << 6 | (u[2] & 63) : (*u & 7) << 18 | (u[1] & 63) << 12 | (u[2] & 63) << 6 | (u[3] & 63);
}
Str cs_sub(Str s, int from, int n, const char *file, int line) { cs_ok(s, file, line); int all_ = cs_length(s); if (n == INT_MIN) n = all_ - from; if (from < 0 || n < 0 || from + n > all_) cs_die(5, file, line, "Substring(%d, %d) goes past the end: there are %d letters", from, n, all_); const char *a = s; while (from--) a = step(a); const char *b = a; while (n--) b = step(b); return keep(a, (size_t)(b - a)); }
int cs_find(Str s, Str what, int last) { if (!s || !what) return -1; const char *p = strstr(s, what), *q; if (!p) return -1; if (last) while (*p && (q = strstr(p + 1, what))) p = q; int n = 0; for (const char *c = s; c < p; c++) n += ((unsigned char)*c & 0xc0) != 0x80; return n; }
int cs_ends(Str s, Str e) { size_t a = s ? strlen(s) : 0, b = e ? strlen(e) : 0; return a >= b && !memcmp(s + a - b, e, b); }
Str cs_case(Str s, int up) {   /* Latin, Greek and Cyrillic; no locale needed */
    if (!s) return NULL; char *o = (char *)keep(s, strlen(s)); for (unsigned char *p = (unsigned char *)o; *p; p++) {
        if (*p < 0x80) { if (up ? *p >= 'a' && *p <= 'z' : *p >= 'A' && *p <= 'Z') *p ^= 32; } else if (*p >= 0xc3 && *p < 0xe0 && p[1]) { int c = (*p & 31) << 6 | (p[1] & 63), d = c;
            if (up) d = (c >= 0xe0 && c <= 0xfe && c != 0xf7) || (c >= 0x3b1 && c <= 0x3c9 && c != 0x3c2) || (c >= 0x430 && c <= 0x44f) ? c - 32 : c >= 0x450 && c <= 0x45f ? c - 80 : c >= 0x561 && c <= 0x586 ? c - 48 : c;
            else d = (c >= 0xc0 && c <= 0xde && c != 0xd7) || (c >= 0x391 && c <= 0x3a9) || (c >= 0x410 && c <= 0x42f) ? c + 32 : c >= 0x400 && c <= 0x40f ? c + 80 : c >= 0x531 && c <= 0x556 ? c + 48 : c;
            *p = (unsigned char)(0xc0 | d >> 6); *++p = (unsigned char)(0x80 | (d & 63)); } }
    return o;
}
Str cs_trim(Str s, int ends) { if (!s) return NULL; const char *e = s + strlen(s); if (ends & 1) while (*s && strchr(" \t\r\n", *s)) s++; if (ends & 2) while (e > s && strchr(" \t\r\n", e[-1])) e--; return keep(s, (size_t)(e - s)); }
Str cs_replace(Str s, Str a, Str b) { if (!s || !a || !*a) return s; if (!b) b = ""; size_t n = 0, la = strlen(a), lb = strlen(b); for (const char *p = s; (p = strstr(p, a)); p += la) n++; char *o = cs_new(strlen(s) + n * lb - n * la, 1), *w = o; const char *q; while ((q = strstr(s, a))) { memcpy(w, s, (size_t)(q - s)); w += q - s; memcpy(w, b, lb); w += lb; s = q + la; } strcpy(w, s); return o; }
CsList *cs_split(Str s, Str by) { CsList *l = cs_list(0, sizeof(Str), "", 0); if (!s) return l; size_t n = by ? strlen(by) : 0; for (const char *q; n && (q = strstr(s, by)); s = q + n) *(Str *)cs_push(l, sizeof(Str)) = keep(s, (size_t)(q - s)); *(Str *)cs_push(l, sizeof(Str)) = cs_str(s); return l; }
Str cs_join(Str by, CsList *l) { if (!l) return ""; size_t n = 0, k = by ? strlen(by) : 0; Str *v = l->v; for (int i = 0; i < l->n; i++) n += (v[i] ? strlen(v[i]) : 0) + k; char *o = cs_new(n, 1), *w = o; for (int i = 0; i < l->n; i++) { if (i && k) w = stpcpy(w, by); if (v[i]) w = stpcpy(w, v[i]); } return o; }
int cs_parse(Str s, double *to, int whole) { *to = 0; if (!s) return 0; while (*s == ' ') s++; if (!*s) return 0; char *e; double d = strtod(s, &e); if (strpbrk(s, "xXnN")) return 0; while (*e == ' ') e++; if (*e || (whole && (d != floor(d) || strpbrk(s, ".eE") || (whole == 1 && fabs(d) > 2147483648.)))) return 0; *to = d; return 1; }
double cs_parsed(Str s, int whole, const char *file, int line) { double d; if (!cs_parse(s, &d, whole)) cs_die(14, file, line, "\"%s\" is not a %snumber", s ? s : "", whole ? "whole " : ""); return d; }

static void widen(CsList *l, size_t size) { if (l->n < l->cap) return; int cap = l->cap ? l->cap * 2 : 4; void *v = cs_new((size_t)cap * size, 0); if (l->n) memcpy(v, l->v, (size_t)l->n * size); l->v = v; l->cap = cap; }
CsList *cs_list(int n, size_t size, const char *file, int line) { if (n < 0) cs_die(5, file, line, "an array cannot have %d places", n); CsList *l = cs_new(sizeof *l, 0); l->n = l->cap = n; if (n) l->v = cs_new((size_t)n * size, 0); return l; }
void *cs_push(CsList *l, size_t size) { widen(l, size); return (char *)l->v + (size_t)l->n++ * size; }
void *cs_insert(CsList *l, int i, size_t size, const char *file, int line) { cs_ok(l, file, line); if (i < 0 || i > l->n) cs_die(5, file, line, "Insert at %d: there are only %d rows", i, l->n); widen(l, size); char *p = (char *)l->v + (size_t)i * size; memmove(p + size, p, (size_t)(l->n++ - i) * size); return p; }
void cs_drop(CsList *l, int i, size_t size, const char *file, int line) { char *p = cs_at(l, i, size, file, line); memmove(p, p + size, (size_t)(--l->n - i) * size); memset((char *)l->v + (size_t)l->n * size, 0, size); }
int cs_where(CsList *l, const void *what, size_t size, int words) { for (int i = 0; l && i < l->n; i++) { const char *p = (const char *)l->v + (size_t)i * size; if (words ? cs_same(*(const Str *)p, *(const Str *)what) : !memcmp(p, what, size)) return i; } return -1; }
static int by_int(const void *a, const void *b) { int x = *(const int *)a, y = *(const int *)b; return (x > y) - (x < y); }
static int by_long(const void *a, const void *b) { long long x = *(const long long *)a, y = *(const long long *)b; return (x > y) - (x < y); }
static int by_num(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return (x > y) - (x < y); }
static int by_word(const void *a, const void *b) { Str x = *(const Str *)a, y = *(const Str *)b; if (!x || !y) return !!x - !!y; int k = strcasecmp(x, y); return k ? k : strcmp(x, y); }
void cs_sort(CsList *l, size_t size, int how) { if (l && l->n > 1) qsort(l->v, (size_t)l->n, size, how == 3 ? by_word : how == 2 ? by_num : how ? by_long : by_int); }
void cs_reverse(CsList *l, size_t size) { char t[16]; for (int i = 0, j = l ? l->n - 1 : 0; i < j; i++, j--) { char *a = (char *)l->v + (size_t)i * size, *b = (char *)l->v + (size_t)j * size; memcpy(t, a, size); memcpy(a, b, size); memcpy(b, t, size); } }
CsDict *cs_dict(int words) { CsDict *d = cs_new(sizeof *d, 0); d->words = words; d->keys = cs_list(0, 8, "", 0); d->vals = cs_list(0, 8, "", 0); return d; }
static size_t hash(CsDict *d, Str s, long long k) { size_t h = 1469598103934665603ull; if (!d->words) return (size_t)k * 11400714819323198485ull >> 20; for (; s && *s; s++) h = (h ^ (unsigned char)*s) * 1099511628211ull; return h ^ h >> 29; }
static int same_key(CsDict *d, int i, Str s, long long k) { return d->words ? cs_same(((Str *)d->keys->v)[i], s) : ((long long *)d->keys->v)[i] == k; }
int cs_key(CsDict *d, Str s, long long k) { if (!d->room) return -1; for (size_t h = hash(d, s, k) & (size_t)(d->room - 1);; h = (h + 1) & (size_t)(d->room - 1)) { int i = d->at[h]; if (i < 0) return -1; if (same_key(d, i, s, k)) return i; } }
static void rehash(CsDict *d) { d->room = 8; while (d->room < d->keys->n * 2 + 2) d->room *= 2; d->at = cs_new((size_t)d->room * sizeof(int), 1); memset(d->at, 255, (size_t)d->room * sizeof(int)); for (int i = 0; i < d->keys->n; i++) { size_t h = hash(d, d->words ? ((Str *)d->keys->v)[i] : NULL, d->words ? 0 : ((long long *)d->keys->v)[i]) & (size_t)(d->room - 1); while (d->at[h] >= 0) h = (h + 1) & (size_t)(d->room - 1); d->at[h] = i; } }
void *cs_val(CsDict *d, Str s, long long k, size_t size, int add, const char *file, int line) {
    cs_ok(d, file, line); if (d->words && !s) cs_die(11, file, line, "the key is null"); int i = cs_key(d, s, k); if (i < 0 && !add) { if (d->words) cs_die(13, file, line, "there is no \"%s\" in it", s); cs_die(13, file, line, "there is no %lld in it", k); } if (i >= 0 && add == 2) cs_die(5, file, line, "it is in there already"); if (i >= 0) return (char *)d->vals->v + (size_t)i * size;
    if (d->words) *(Str *)cs_push(d->keys, 8) = s; else *(long long *)cs_push(d->keys, 8) = k; void *v = cs_push(d->vals, size); memset(v, 0, size); if (d->keys->n * 2 > d->room) rehash(d); else { size_t h = hash(d, s, k) & (size_t)(d->room - 1); while (d->at[h] >= 0) h = (h + 1) & (size_t)(d->room - 1); d->at[h] = d->keys->n - 1; } return v;
}
CsList *cs_grid(int rows, int wide, size_t size, const char *file, int line) { if (rows < 0 || wide < 0) cs_die(5, file, line, "an array cannot be %d by %d", rows, wide); CsList *l = cs_list(rows * wide, size, file, line); l->wide = wide; return l; }
CsList *cs_letters(Str s) { int n = cs_length(s), i = 0; CsList *l = cs_list(n, sizeof(int), "", 0); for (const char *p = s; p && *p; p = step(p)) ((int *)l->v)[i++] = cs_letter(p, 0, "", 0); return l; }
CsList *cs_pairs(CsDict *d) { CsList *l = cs_list(d->keys->n, sizeof(CsPair), "", 0); for (int i = 0; i < l->n; i++) ((CsPair *)l->v)[i] = (CsPair){d, i}; return l; }
int cs_order(Str a, Str b) { return by_word(&a, &b); }
Str cs_times(int c, int n) { if (n < 1) return ""; Str o = cs_char(c); size_t k = strlen(o); char *w = cs_new(k * (size_t)n, 1); for (int i = 0; i < n; i++) memcpy(w + (size_t)i * k, o, k); return w; }
long long cs_time(int y, int mo, int d, int h, int mi, int s) { struct tm t = {.tm_year = y - 1900, .tm_mon = mo - 1, .tm_mday = d, .tm_hour = h, .tm_min = mi, .tm_sec = s, .tm_isdst = -1}; return (long long)mktime(&t); }
long long cs_day(long long t) { return cs_time(cs_date_part(t, 0), cs_date_part(t, 1), cs_date_part(t, 2), 0, 0, 0); }
long long cs_today(void) { return cs_day((long long)time(NULL)); }
Str cs_span(double s) { char t[60], *p = t; if (s < 0) *p++ = '-', s = -s; long long n = (long long)s; if (n >= 86400) p += sprintf(p, "%lld.", n / 86400); p += sprintf(p, "%02d:%02d:%02d", (int)(n / 3600 % 24), (int)(n / 60 % 60), (int)(n % 60)); if (s - (double)n >= .001) sprintf(p, ".%03d", (int)((s - (double)n) * 1000)); return cs_str(t); }
int cs_undict(CsDict *d, Str s, long long k, size_t size) { int i = cs_key(d, s, k); if (i < 0) return 0; cs_drop(d->keys, i, 8, "", 0); cs_drop(d->vals, i, size, "", 0); rehash(d); return 1; }
void cs_dict_clear(CsDict *d) { d->keys->n = d->vals->n = 0; d->room = 0; }
void cs_print(Str s, int line) { fputs(s ? s : "", stdout); if (line) putchar('\n'); fflush(stdout); }
CsList *cs_controls(Form *f) { CsList *l = cs_list(0, sizeof(Control *), "", 0); for (int i = 0; i < f->count; i++) *(Control **)cs_push(l, sizeof(Control *)) = f->controls[i]; return l; }
int cs_random(int from, int to) { static int seeded; if (!seeded) { seeded = 1; srandom((unsigned)time(NULL) ^ (unsigned)clock()); } return to <= from ? from : from + (int)(random() % ((long)to - from)); }
#endif
#endif
