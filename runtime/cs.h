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
extern const CsType cs_object;                                           /* new object(): nothing but itself */
typedef struct CsFace { const CsType *is; void *const *vt; } CsFace;
typedef struct { const CsType *is; double v[2]; } CsBox;                  /* a string, a number, a list, ... as an object */
typedef struct CsTask { int done; void *ex; CsList *waiting; double v[2]; } CsTask, CsTask_;   /* v: what it gives, as big as that is */
typedef struct CsFn { void *code, *me; struct CsFn *next; } CsFn;         /* a => or a method, with what belongs to it. next: added with += */
typedef struct { CsList l; CsFn *make; size_t size; int how; } CsLazy;    /* an IEnumerable that is worked out while somebody goes through it: l.cap is -1. how 0: make is a body with yield, 1: make gives a CsRow */
typedef struct CsGen { struct Co *c; void *ex; CsTask_ *moved; int over, stop, got; double v[2]; } CsGen;   /* a body with yield that is under way; v: what it gave last */
typedef struct CsRow { CsList *l; int i, n, out; size_t size; void *now; CsGen *g; struct CsRow *up; } CsRow;   /* where somebody is while going through something */
typedef struct CsTry { struct CsTry *up; const CsType *const *takes; int all, inside, held; CsRow *open; void *caught; jmp_buf j; } CsTry;

typedef struct { CsList *keys, *vals; int *at, room, words; CsList *real; size_t size; } CsDict;     /* at: a hash table of places in keys, -1: free. real: the keys themselves, when keys holds what is written in them */
typedef struct { CsDict *d; int i; } CsPair;
void *cs_new(size_t size, int plain);                                    /* plain: holds no pointers */
void cs_in(void); void cs_out(void);                                     /* around everything the runtime calls */
void cs_root(void *where);
_Noreturn void cs_die(int signal, const char *file, int line, const char *format, ...) __attribute__((format(printf, 4, 5)));
Str cs_str(const char *s); Str cs_cat(int n, ...); Str cs_int(long long n); Str cs_ulong(unsigned long long n); Str cs_float(float f); Str cs_num(double d); Str cs_char(int c); Str cs_enum(int v, const char *names);
Str cs_fmt(double d, const char *f); Str cs_fmt_int(long long n, const char *f); Str cs_fmt_ulong(unsigned long long n, const char *f); Str cs_sign(Str s); int cs_hashed(Str s); int cs_alike(void *a, void *b);
int cs_whole(Str s, long long *to, long long least, unsigned long long most); long long cs_wholly(Str s, long long least, unsigned long long most, const char *what, const char *file, int line); void cs_real(CsDict *d, const void *k, size_t size); Str cs_date(long long t, const char *f); int cs_date_part(long long t, int part);
int cs_length(Str s); int cs_letter(Str s, int i, const char *file, int line); Str cs_sub(Str s, int from, int n, const char *file, int line); int cs_find(Str s, Str what, int last); Str cs_case(Str s, int up); Str cs_trim(Str s, int ends); Str cs_replace(Str s, Str a, Str b);
CsList *cs_split(Str s, Str by); Str cs_join(Str by, CsList *l); int cs_ends(Str s, Str end); int cs_parse(Str s, double *to, int whole); int cs_hex(Str s, long long *to, int most); double cs_parsed(Str s, int whole, const char *file, int line);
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
CsTask *cs_go(CsFn *f, int alone, size_t size); CsTask *cs_self(void); void *cs_await(CsTask *t, const char *file, int line); CsTask *cs_task(size_t size); CsTask *cs_delay(double ms); void cs_done(CsTask *t);
void cs_on(Control *c, size_t which, CsFn *f, int how); void cs_plain(void *f, Control *c);   /* how: 1 +=, -1 -=, 0 = */
extern const char *cs_file; extern int cs_line; static inline int cs_from(const char *file, int line) { cs_file = file; cs_line = line; return 0; }   /* who called own.cs */
CsList *cs_grid(int rows, int wide, size_t size, const char *file, int line); CsList *cs_letters(Str s); CsList *cs_pairs(CsDict *d); int cs_order(Str a, Str b); Str cs_times(int c, int n); long long cs_time(int y, int mo, int d, int h, int mi, int s); long long cs_day(long long t); long long cs_today(void); Str cs_span(double s);
static inline void *cs_cell(CsList *l, int y, int x, size_t size, const char *file, int line) { cs_ok(l, file, line); if (__builtin_expect((unsigned)x >= (unsigned)l->wide || (unsigned)y >= (unsigned)(l->wide ? l->n / l->wide : 0), 0)) cs_die(5, file, line, "[%d, %d] does not exist, it is %d by %d (counted from 0)", y, x, l->wide ? l->n / l->wide : 0, l->wide); return (char *)l->v + ((size_t)y * (size_t)l->wide + (size_t)x) * size; }
static inline long long cs_nz(long long n, const char *file, int line) { if (__builtin_expect(!n, 0)) cs_die(8, file, line, "divided by zero"); return n; }
static inline void *cs_raw(CsList *l) { return l ? l->v : NULL; }
CsList *cs_lazy(CsFn *make, size_t size, int how); CsList *cs_full(CsList *l); CsList *cs_copy(CsList *l, size_t size, const char *file, int line);
void cs_begin(CsRow *r, CsList *l, size_t size, const char *file, int line); int cs_pull(CsRow *r, const char *file, int line); int cs_pull_later(CsRow *r, const char *file, int line); void cs_end(CsRow *r); CsRow *cs_row(CsList *l, size_t size, const char *file, int line); void *cs_slot(void); int cs_yield(void);
static inline int cs_next(CsRow *r, const char *file, int line) { if (r->l && r->n == r->l->n) { if (r->i >= r->n) return 0; r->now = (char *)r->l->v + (size_t)r->i++ * r->size; return 1; } return cs_pull(r, file, line); }
static inline void *cs_now(CsRow *r, const char *file, int line) { if (r->l && r->i > r->l->n) r->i = 0; return !r->now || (r->l && !r->i) ? cs_at(NULL, 0, 1, file, line) : r->l ? (char *)r->l->v + (size_t)(r->i - 1) * r->size : r->now; }
extern int cs_ticks; void cs_turn(void);                                 /* what runs beside the window makes way for it, at every round of a loop */
void cs_lock(void *o, const char *file, int line); void cs_unlock(void *o); CsTask *cs_aside(void); void cs_sleep(double ms); void *cs_wait(CsTask *t, const char *file, int line);
Str cs_text_of(CsList *b, int from, int n, const char *file, int line); CsList *cs_bytes_of(Str s); CsList *cs_piece(const void *b, int n); CsList *cs_file_bytes(Str path); int cs_file_put(Str path, CsList *b);
#define CS_THIS(T, p) ((T *)(p))
#define HERE __FILE__, __LINE__
#define OK(T, p) ((T *)cs_ok(p, HERE))
static const char *const cs_moods[] = {"calm", "closed", "curious", "focused", "happy", "smug", "bored", "surprised", "singing", "angry"};

#define CS_LENT 128
#ifdef CS_MAIN
#include <fcntl.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
extern void *(*const cs_make)(int kind, Str text); extern const struct CsEvent { size_t which; void (*f)(Control *); } cs_events[];
extern double (*o2_also)(double now);
extern Form **const cs_forms[]; extern void (*const cs_starts[])(void);
typedef struct Block { struct Block *next; size_t size; int plain, seen; } Block;
/* A method that can wait, a body with yield, something that runs beside the window: each on a small stack of its own.
 * sp: where it stopped. back: where the one stopped that runs it now, from. inner: the one it runs itself.
 * behind: started with Task.Run. When its time is up it stops in the middle, with all the ones it runs: leaf is the innermost of them. */
typedef struct Co { struct Co *next, *prev, *from, *inner, *leaf; void *sp, *back; char *stack; CsFn *f; CsTask *task; CsGen *gen; CsTry *trying; CsRow *open; int alone, over, base, inside, behind, seen; } Co;
#define CO_STACK (1 << 20)
static Co *awake, *resting, *co; typedef struct { Co **v; int n, room; } Line; static Line ready, aside; static double slice_ends;
static CsRow *open_; static struct Held { void *o; Co *who; } *held; static int held_n, held_room;
void cs_switch(void **from, void *to);   /* puts the registers on this stack, and goes on where another one stopped */
#if defined(__aarch64__)
__asm__(".text\n.align 4\n.globl cs_switch\n.hidden cs_switch\n.type cs_switch, %function\ncs_switch:\n sub sp, sp, #160\n stp x19, x20, [sp]\n stp x21, x22, [sp, #16]\n stp x23, x24, [sp, #32]\n stp x25, x26, [sp, #48]\n stp x27, x28, [sp, #64]\n stp x29, x30, [sp, #80]\n stp d8, d9, [sp, #96]\n stp d10, d11, [sp, #112]\n stp d12, d13, [sp, #128]\n stp d14, d15, [sp, #144]\n mov x9, sp\n str x9, [x0]\n mov sp, x1\n"
        " ldp x19, x20, [sp]\n ldp x21, x22, [sp, #16]\n ldp x23, x24, [sp, #32]\n ldp x25, x26, [sp, #48]\n ldp x27, x28, [sp, #64]\n ldp x29, x30, [sp, #80]\n ldp d8, d9, [sp, #96]\n ldp d10, d11, [sp, #112]\n ldp d12, d13, [sp, #128]\n ldp d14, d15, [sp, #144]\n add sp, sp, #160\n ret\n.size cs_switch, .-cs_switch\n");
enum { FIRST = 160, START_AT = 88 };
#else
__asm__(".text\n.p2align 4\n.globl cs_switch\n.hidden cs_switch\n.type cs_switch, @function\ncs_switch:\n pushq %rbp\n pushq %rbx\n pushq %r12\n pushq %r13\n pushq %r14\n pushq %r15\n movq %rsp, (%rdi)\n movq %rsi, %rsp\n popq %r15\n popq %r14\n popq %r13\n popq %r12\n popq %rbx\n popq %rbp\n ret\n.size cs_switch, .-cs_switch\n");
enum { FIRST = 80, START_AT = 48 };
#endif
static struct { double at; CsTask *t; } *waits; static int waits_n, waits_room;
static struct Lent { CsFn *f; const char *key; int once; } lent[CS_LENT];
typedef struct Event { struct Event *next; Control *c; size_t which; CsFn *f; } Event; static Event *events;
static Block *all; static size_t fresh, kept; static int inside, started; static void **roots[4096]; static int root_n;
void cs_root(void *where) { if (root_n < 4096) roots[root_n++] = where; }
void *cs_new(size_t size, int plain) { Block *b = calloc(1, sizeof *b + size + 1); if (!b) { puts("There is no memory left."); abort(); } b->size = size; b->plain = plain; b->next = all; all = b; fresh += size + sizeof *b; return b + 1; }
static Block **table, **todo; static size_t room, todo_n;
static void look(void *p) { if (!p) return; for (size_t h = ((size_t)p >> 4) * 11400714819323198485ull & (room - 1);; h = (h + 1) & (room - 1)) { Block *b = table[h]; if (!b) return; if (b + 1 == p) { if (!b->seen) { b->seen = 1; if (!b->plain) todo[todo_n++] = b; } return; } } }
static int by_place(const void *a, const void *b) { Block *x = *(Block *const *)a, *y = *(Block *const *)b; return (x > y) - (x < y); }

static void near(Block **row, size_t n, void **from, void **to) {
    if (n) for (; from < to; from++) { char *p = *from; if (p < (char *)row[0] || p > (char *)(row[n - 1] + 1) + row[n - 1]->size) continue; size_t a = 0, b = n; while (b - a > 1) { size_t m = (a + b) / 2; if ((char *)row[m] <= p) a = m; else b = m; } if (p <= (char *)(row[a] + 1) + row[a]->size) look(row[a] + 1); }
}
static void scan(Co *c, Block **row, size_t n) { c->seen = 1; look(c->f); look(c->task); look(c->gen); near(row, n, (void **)(c->inner ? c->inner->back : c->sp), (void **)(c->stack + CO_STACK)); }
static void drain(void) { while (todo_n) { Block *b = todo[--todo_n]; void **p = (void **)(b + 1); for (size_t i = 0; i < b->size / sizeof *p; i++) look(p[i]); } }
static void rest(Co *c) { if (c->prev) c->prev->next = c->next; else awake = c->next; if (c->next) c->next->prev = c->prev; if (c->gen) c->gen->c = NULL; char *s = c->stack; memset(c, 0, sizeof *c); c->stack = s; c->next = resting; resting = c; }
static struct { Str s; int n, i; const char *p; } near_;   /* a text of 32 letters or more that was just asked: how long it is, and where its letter i is */
static void clean(void) {
    near_.s = NULL;
    size_t n = 0; for (Block *b = all; b; b = b->next) n++; room = 64; while (room < n * 2) room *= 2;
    table = calloc(room, sizeof *table); todo = malloc((n + 1) * sizeof *todo); todo_n = 0; if (!table || !todo) { free(table); free(todo); return; }
    for (Block *b = all; b; b = b->next) { size_t h = ((size_t)(b + 1) >> 4) * 11400714819323198485ull & (room - 1); while (table[h]) h = (h + 1) & (room - 1); table[h] = b; }
    for (int i = 0; i < root_n; i++) look(*roots[i]);
    for (int f = 0; cs_forms[f]; f++) if (*cs_forms[f]) { Form *w = *cs_forms[f]; look(w->tag); for (int i = 0; i < w->count; i++) look(w->controls[i]->tag); }
    for (int i = 0; i < CS_LENT; i++) look(lent[i].f); for (int i = 0; i < waits_n; i++) look(waits[i].t); for (Event *e = events; e; e = e->next) look(e->f);
    if (awake) {   /* on their stacks may also be a place in the middle of something. A body with yield only counts when somebody still has it */
        Block **row = malloc((n + 1) * sizeof *row); size_t k = 0; if (!row) { free(table); free(todo); return; } for (Block *b = all; b; b = b->next) row[k++] = b; qsort(row, k, sizeof *row, by_place);
        for (Co *c = awake; c; c = c->next) if (!(c->seen = 0) && !c->gen) scan(c, row, k);
        for (int more = 1; more;) { more = 0; drain(); for (Co *c = awake; c; c = c->next) if (!c->seen && ((Block *)c->gen - 1)->seen) { scan(c, row, k); more = 1; } }
        for (Co *c = awake, *next; c; c = next) { next = c->next; if (!c->seen) rest(c); } free(row); }
    drain();
    kept = 0; for (Block **at = &all; *at;) { Block *b = *at; if (b->seen) { b->seen = 0; kept += b->size + sizeof *b; at = &b->next; } else { *at = b->next; free(b); } }
    free(table); free(todo); fresh = 0;
}
static double also(double now);
static int often;   /* for tests: clean up after every event */
void cs_in(void) { inside++; near_.s = NULL; if (!started) { started = 1; often = getenv("O2_CS_CLEAN") != NULL; o2_also = also; for (int i = 0; cs_starts[i]; i++) cs_starts[i](); } }
static void run(Co *c);
static void put(Line *l, Co *c) { if (l->n == l->room) l->v = realloc(l->v, (size_t)(l->room += 16) * sizeof *l->v); l->v[l->n++] = c; }
static Co *next_of(Line *l) { Co *c = l->v[0]; memmove(l->v, l->v + 1, (size_t)--l->n * sizeof *l->v); return c; }
void cs_out(void) { if (inside == 1) while (ready.n) run(next_of(&ready)); if (!--inside && (often || fresh > (1 << 21) + kept)) clean(); }

/* ---- throw, catch */
CsTry *cs_trying; const char *cs_file = ""; int cs_line; static const char *thrown = ""; static int thrown_at;
static Co *whose(void) { Co *c = co; if (!c || !c->behind) return NULL; while (c->from) c = c->from; return c; }   /* the window is one, every Task.Run one more */
static int holds(void) { int n = 0; if (held_n) { Co *me = whose(); for (int i = 0; i < held_n; i++) n += held[i].who == me; } return n; }
void cs_try(CsTry *t, const CsType *const *takes, int every) { t->up = cs_trying; t->takes = takes; t->all = every; t->inside = inside - (co ? co->base : 0); t->open = open_; t->held = holds(); cs_trying = t; }
int cs_isa(const void *o, const CsType *t) { if (!o) return 0; const CsType *is = *(const CsType *const *)o; for (const CsType *i = is; i; i = i->up) if (i == t) return 1; for (const CsFace *f = is->faces; f && f->is; f++) if (f->is == t) return 1; return 0; }
static int takes_it(void *ex) { for (CsTry *t = cs_trying; t; t = t->up) { if (t->all) return 1; for (const CsType *const *k = t->takes; k && *k; k++) if (!ex || cs_isa(ex, *k)) return 1; } return 0; }
static _Noreturn void stop(int sig, const char *file, int line, const char *what, const char *text) { printf("%s, line %d: %s%s\n", file, line, what, text); fflush(stdout); raise(sig == 5 || sig == 13 ? SIGTRAP : sig == 7 ? SIGBUS : sig == 8 ? SIGFPE : SIGSEGV); abort(); }
static _Noreturn void leap(void *ex) { CsTry *t = cs_trying; while (open_ != t->open) cs_end(open_); while (held_n && holds() > t->held) cs_unlock(NULL); cs_trying = t->up; t->caught = ex; inside = t->inside + (co ? co->base : 0); _longjmp(t->j, 1); }
_Noreturn void cs_throw(void *ex, const char *file, int line) { cs_ok(ex, file, line); thrown = file; thrown_at = line; if (takes_it(ex)) leap(ex); char w[300]; snprintf(w, sizeof w, "%s nobody caught: ", (*(const CsType **)ex)->name); Str text = ((Str *)ex)[1]; stop(7, file, line, w, text ? text : ""); }
_Noreturn void cs_again(void *ex) { cs_throw(ex, thrown, thrown_at); }
void cs_die(int sig, const char *file, int line, const char *f, ...) { char t[600]; va_list a; va_start(a, f); vsnprintf(t, sizeof t, f, a); va_end(a); if (cs_make && takes_it(NULL)) cs_throw(cs_make(sig, cs_str(t)), file, line); stop(sig, file, line, "", t); }

/* ---- await */

static Str object_text(void *o) { (void)o; return "object"; }
const CsType cs_object = {"object", 0, 0, 0, object_text, 0};
CsTask *cs_task(size_t size) { return cs_new(sizeof(CsTask) + (size > 16 ? size - 16 : 0), 0); }
CsTask *cs_self(void) { return co->task; }
void cs_done(CsTask *t) { if (t->done) return; t->done = 1; for (int i = 0; t->waiting && i < t->waiting->n; i++) { Co *c = ((Co **)t->waiting->v)[i]; put(c->behind ? &aside : &ready, c); } t->waiting = NULL; }
static void body(void) {
    Co *c = co; CsTry t; cs_trying = NULL; if (!c->alone) cs_try(&t, NULL, 1);   /* what an async void throws stops the app; a Task keeps it for its await */
    if (c->alone || !_setjmp(t.j)) ((void (*)(void *))c->f->code)(c->f->me); else if (c->gen) c->gen->ex = t.caught; else c->task->ex = t.caught;
    c = co; c->over = 1; CsTask *done = c->task; if (c->gen) { c->gen->over = 1; done = c->gen->moved; } if (done) cs_done(done); cs_switch(&c->sp, c->back); abort();
}
static void run(Co *c) {   /* until it waits, gives something, is over, or its time is up */
    Co *was = co, *l = c->leaf ? c->leaf : c; CsTry *t = cs_trying; CsRow *o = open_; int in = inside; if (!c->leaf) { c->from = was; c->base = inside; } if (was) was->inner = c;
    cs_trying = l->trying; open_ = l->open; if (c->leaf) inside = l->inside; c->leaf = NULL; co = l; cs_switch(&c->back, l->sp);
    if (!c->leaf) { c->trying = cs_trying; c->open = open_; } cs_trying = t; open_ = o; inside = in; co = was; if (was) was->inner = NULL; if (c->over) rest(c); else if (c->leaf) put(&aside, c);
}
static Co *begin(CsFn *f) {
    Co *c = resting; if (c) resting = c->next; else { c = calloc(1, sizeof *c); c->stack = mmap(NULL, CO_STACK, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_STACK, -1, 0); if (c->stack == MAP_FAILED) { puts("There is no memory left for another async method."); abort(); } mprotect(c->stack, 4096, PROT_NONE); }
    c->f = f; c->prev = NULL; c->next = awake; if (awake) awake->prev = c; awake = c; c->behind = co ? co->behind : 0; char *p = c->stack + CO_STACK - FIRST; memset(p, 0, FIRST); *(void (**)(void))(p + START_AT) = body; c->sp = p; return c;
}

/* ---- Task.Run: beside the window, a few thousandths of a second at a time */
int cs_ticks = 64;
static int may_stop(void) { if (!co || !co->behind || inside != co->base) return 0; for (Co *c = co; c->from; c = c->from) if (c->base != c->from->base) return 0; return 1; }   /* not in the middle of something in C */
static void make_way(void) { Co *l = co, *r = whose(); l->trying = cs_trying; l->open = open_; l->inside = inside; r->leaf = l; cs_switch(&l->sp, r->back); }
void cs_turn(void) { static double last; static int lot = 64; double now = seconds(), took = now - last; last = now; if (took > .002) lot = lot / 4 + 1; else if (took < .0005 && lot < 4096) lot *= 2; cs_ticks = lot; if (now >= slice_ends && may_stop()) make_way(); }
CsTask *cs_aside(void) { co->behind = 1; return cs_delay(0); }
void cs_sleep(double ms) { if (co && co->behind && may_stop() && co == whose()) cs_await(cs_delay(ms), "", 0); else usleep((useconds_t)(ms > 0 ? ms * 1000 : 0)); }
static void slice(double long_) { slice_ends = seconds() + long_; while (aside.n && seconds() < slice_ends) run(next_of(&aside)); }
void cs_lock(void *o, const char *file, int line) {
    cs_ok(o, file, line); Co *me = whose(); double from = seconds();
    for (;;) { Co *by = me; for (int i = 0; i < held_n; i++) if (held[i].o == o) by = held[i].who; if (by == me) break; if (me && may_stop()) make_way(); else if (me || !aside.n || seconds() > from + 10) cs_die(15, file, line, "this lock is never opened again: two wait for each other"); else slice(.002); }
    if (held_n == held_room) held = realloc(held, (size_t)(held_room += 16) * sizeof *held); held[held_n++] = (struct Held){o, me};
}
void cs_unlock(void *o) { Co *me = whose(); for (int i = held_n - 1; i >= 0; i--) if (held[i].who == me && (!o || held[i].o == o)) { memmove(held + i, held + i + 1, (size_t)(--held_n - i) * sizeof *held); return; } }

/* ---- yield, and going through what is worked out on the way */
CsList *cs_lazy(CsFn *make, size_t size, int how) { CsLazy *z = cs_new(sizeof *z, 0); z->l.cap = -1; z->make = make; z->size = size; z->how = how; return &z->l; }
void cs_begin(CsRow *r, CsList *l, size_t size, const char *file, int line) {
    cs_ok(l, file, line); *r = (CsRow){.l = l, .size = size}; if (l->cap >= 0) { r->n = l->n; return; } CsLazy *z = (CsLazy *)l;
    if (z->how) { CsRow *e = cs_ok(((CsRow *(*)(void *))z->make->code)(z->make->me), file, line); *r = *e; } else { r->l = NULL; r->g = cs_new(sizeof *r->g + (size > 16 ? size - 16 : 0), 0); Co *c = begin(z->make); c->gen = r->g; r->g->c = c; r->now = r->g->v; }
    if (r->g) { r->up = open_; open_ = r; }
}
static int came(CsRow *r) { CsGen *g = r->g; if (!g->over) return 1; r->out = 1; if (g->ex) { void *ex = g->ex; g->ex = NULL; cs_again(ex); } return 0; }
int cs_pull(CsRow *r, const char *file, int line) {
    if (r->l) cs_die(15, file, line, "the List was changed while somebody goes through it. Go through a copy: .ToList()");
    CsGen *g = r->g; if (r->out || !g || !g->c) return 0; g->got = 0; run(g->c); return came(r);
}
int cs_pull_later(CsRow *r, const char *file, int line) { CsGen *g = r->g; if (r->l) return cs_next(r, file, line); if (r->out || !g || !g->c) return 0; g->got = 0; g->moved = cs_task(0); run(g->c); if (!g->got && !g->over) cs_await(g->moved, file, line); return came(r); }
void cs_end(CsRow *r) { if (open_ == r) open_ = r->up; CsGen *g = r->g; if (!g || r->out) return; r->out = 1; if (!g->c) return; if (g->got) { g->stop = 1; g->moved = NULL; run(g->c); if (g->ex) { void *ex = g->ex; g->ex = NULL; cs_again(ex); } } if (g->c && !g->c->inner && g->c != co) rest(g->c); }
CsRow *cs_row(CsList *l, size_t size, const char *file, int line) { CsRow *r = cs_new(sizeof *r, 0); cs_begin(r, l, size, file, line); if (r->g) open_ = r->up; r->up = NULL; return r; }
void *cs_slot(void) { return co->gen->v; }
int cs_yield(void) { Co *c = co; CsGen *g = c->gen; g->got = 1; if (g->moved) cs_done(g->moved); cs_switch(&c->sp, c->back); return g->stop; }
CsList *cs_full(CsList *l) { if (!l || l->cap >= 0) return l; size_t size = ((CsLazy *)l)->size; CsList *o = cs_list(0, size, "", 0); CsRow r; cs_begin(&r, l, size, "", 0); while (cs_next(&r, "", 0)) { void *p = cs_push(o, size); memcpy(p, r.now, size); } cs_end(&r); return o; }
CsList *cs_copy(CsList *l, size_t size, const char *file, int line) { cs_ok(l, file, line); if (l->cap < 0) return cs_full(l); CsList *o = cs_list(l->n, size, file, line); if (l->n) memcpy(o->v, l->v, (size_t)l->n * size); return o; }
CsTask *cs_go(CsFn *f, int alone, size_t size) {
    Co *c = begin(f); CsTask *t = cs_task(size); c->task = t; c->alone = alone; run(c); return t;
}
void *cs_wait(CsTask *t, const char *file, int line) { cs_ok(t, file, line); if (!t->done && !(co && !co->gen && inside == co->base)) cs_die(15, file, line, "this is not done yet, and waiting here would hold up the whole window. Write await before it, in an async method"); return cs_await(t, file, line); }
void *cs_await(CsTask *t, const char *file, int line) { cs_ok(t, file, line); if (!t->done) { if (!t->waiting) t->waiting = cs_list(0, sizeof(Co *), file, line); *(Co **)cs_push(t->waiting, sizeof(Co *)) = co; cs_switch(&co->sp, co->back); } if (t->ex) cs_throw(t->ex, thrown, thrown_at); return t->v; }
CsTask *cs_delay(double ms) { CsTask *t = cs_task(0); if (waits_n == waits_room) waits = realloc(waits, (size_t)(waits_room += 16) * sizeof *waits); waits[waits_n].at = seconds() + (ms > 0 ? ms / 1000 : 0); waits[waits_n++].t = t; return t; }
static double also(double now) {   /* asked by the app's loop: what is due, and when to come again */
    double next = now + 60; int due = 0; for (int i = 0; i < waits_n; i++) due |= waits[i].at <= now;
    if (due) { cs_in(); for (int i = 0; i < waits_n;) if (waits[i].at <= now) { CsTask *t = waits[i].t; waits[i] = waits[--waits_n]; cs_done(t); } else i++; cs_out(); }
    if (aside.n) { cs_in(); slice(.006); cs_out(); if (aside.n) return now; }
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
static CsFn *lent_to(int i) { CsFn *f = lent[i].f; if (lent[i].once == 1) lent[i].f = NULL; return f; }   /* once 2: until it is called with 0 */
__attribute__((unused)) static void lent_over(int i) { if (lent[i].once == 2) lent[i].f = NULL; }
void cs_plain(void *f, Control *c) { ((void (*)(Control *))f)(c); }
static void fire(Control *c, size_t which) { cs_in(); for (Event *e = events; e; e = e->next) if (e->c == c && e->which == which) { for (CsFn *f = e->f; f; f = f->next) ((void (*)(void *, Control *))f->code)(f->me, c); break; } cs_out(); }
void cs_on(Control *c, size_t which, CsFn *f, int how) {
    void (**at)(Control *) = (void (**)(Control *))((char *)c + which); Event *e = events; while (e && !(e->c == c && e->which == which)) e = e->next;
    if (!e) { e = calloc(1, sizeof *e); e->c = c; e->which = which; if (*at) e->f = cs_bind(cs_plain, (void *)*at); e->next = events; events = e; }
    e->f = how > 0 ? cs_plus(e->f, f) : how ? cs_minus(e->f, f) : f; int i = 0; while (cs_events[i].which != which) i++; *at = e->f ? cs_events[i].f : NULL;
}

/* ---- objects */
void *cs_box(const CsType *t, const void *v, size_t size) { if (!t->plain && size == sizeof(void *) && !*(void *const *)v) return NULL; CsBox *b = cs_new(sizeof *b + size, 0); b->is = t; memcpy(b->v, v, size); return b; }
int cs_alike(void *a, void *b) { if (a == b) return 1; if (!a || !b) return 0; const CsType *t = *(const CsType **)a; return t == *(const CsType **)b && t->text && (t->plain || !strcmp(t->name, "string")) && cs_same(t->text(a), t->text(b)); }
void *cs_unbox(void *o, const CsType *t, const char *file, int line) { static double none[2]; if (!o && !t->plain) return none; cs_ok(o, file, line); if (((CsBox *)o)->is != t) cs_die(12, file, line, "this is a %s, not a %s", ((CsBox *)o)->is->name, t->name); return ((CsBox *)o)->v; }
void *cs_cast(void *o, const CsType *t, const char *file, int line) { if (o && !cs_isa(o, t)) cs_die(12, file, line, "this is a %s, not a %s", (*(const CsType **)o)->name, t->name); return o; }
Str cs_text(void *o) { if (!o) return ""; const CsType *t = *(const CsType **)o; Str s = t->text ? t->text(o) : t->name; return s ? s : ""; }
void *cs_some(const void *v, size_t size) { void *p = cs_new(size < 8 ? 8 : size, 0); memcpy(p, v, size); return p; }
void *const *cs_face(void *o, const CsType *t, const char *file, int line) { cs_ok(o, file, line); for (const CsFace *f = (*(const CsType **)o)->faces; f && f->is; f++) if (f->is == t) return f->vt; cs_die(12, file, line, "this is not a %s", t->name); }

static Str keep(const char *s, size_t n) { char *o = cs_new(n, 1); memcpy(o, s, n); return o; }
Str cs_str(const char *s) { return s ? keep(s, strlen(s)) : NULL; }
/* \ud83d and \udc33 are the two halves of one emoji, as JSON and .NET write it: side by side they become one letter */
static Str whole(char *o) {
    unsigned char *r = (unsigned char *)strchr(o, 0xed), *w = r; if (!r) return o;
    while (*r) if (r[0] == 0xed && r[1] >= 0xa0 && r[1] < 0xb0 && r[2] && r[3] == 0xed && r[4] >= 0xb0 && r[5]) { int c = 0x10000 + (((r[1] & 15) << 6 | (r[2] & 63)) << 10 | (r[4] & 15) << 6 | (r[5] & 63)); *w++ = (unsigned char)(0xf0 | c >> 18); *w++ = (unsigned char)(0x80 | (c >> 12 & 63)); *w++ = (unsigned char)(0x80 | (c >> 6 & 63)); *w++ = (unsigned char)(0x80 | (c & 63)); r += 6; } else *w++ = *r++;
    *w = 0; return o;
}
Str cs_cat(int n, ...) { va_list a, b; va_start(a, n); va_copy(b, a); size_t all_ = 0; for (int i = 0; i < n; i++) { Str s = va_arg(a, Str); if (s) all_ += strlen(s); } char *o = cs_new(all_, 1), *w = o; for (int i = 0; i < n; i++) { Str s = va_arg(b, Str); if (s) { size_t k = strlen(s); memcpy(w, s, k); w += k; } } va_end(a); va_end(b); return whole(o); }
Str cs_int(long long n) { char t[32]; return keep(t, (size_t)snprintf(t, sizeof t, "%lld", n)); }
Str cs_text_of(CsList *b, int from, int n, const char *file, int line) { cs_ok(b, file, line); if (from < 0 || n < 0 || from + n > b->n) cs_die(5, file, line, "bytes %d to %d do not exist, there are %d", from, from + n, b->n); char *o = cs_new((size_t)n, 1), *w = o; const char *p = (const char *)b->v + from; for (int i = 0; i < n; i++) if (p[i]) *w++ = p[i]; return o; }   /* a text has no zeros in it */
CsList *cs_piece(const void *b, int n) { CsList *l = cs_list(n > 0 ? n : 0, 1, "", 0); if (n > 0) memcpy(l->v, b, (size_t)n); return l; }
CsList *cs_bytes_of(Str s) { return cs_piece(s, s ? (int)strlen(s) : 0); }
CsList *cs_file_bytes(Str path) { int fd = path ? open(path, O_RDONLY | O_CLOEXEC) : -1; struct stat st; if (fd < 0) return NULL; CsList *l = NULL; if (!fstat(fd, &st) && st.st_size < 1 << 28) { l = cs_list((int)st.st_size, 1, "", 0); int k = 0; ssize_t n; while (k < l->n && (n = read(fd, (char *)l->v + k, (size_t)(l->n - k))) > 0) k += (int)n; l->n = k; } close(fd); return l; }
int cs_file_put(Str path, CsList *b) { int fd = path && b ? open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600) : -1; if (fd < 0) return 0; int k = 0; ssize_t n; while (k < b->n && (n = write(fd, (char *)b->v + k, (size_t)(b->n - k))) > 0) k += (int)n; return !close(fd) && k == b->n; }
Str cs_ulong(unsigned long long n) { char t[32]; return keep(t, (size_t)snprintf(t, sizeof t, "%llu", n)); }
Str cs_float(float d) { if (isnan(d)) return "NaN"; if (isinf(d)) return d > 0 ? "∞" : "-∞"; char t[40]; for (int p = 6; p < 10; p++) { snprintf(t, sizeof t, "%.*g", p, (double)d); if (strtof(t, NULL) == d) break; } char *e = strchr(t, 'e'); if (e && d == floorf(d) && fabsf(d) < 1e9f) snprintf(t, sizeof t, "%.0f", (double)d); else if (e) *e = 'E'; return cs_str(!strcmp(t, "-0") ? "0" : t); }
Str cs_sign(Str s) { return s ? cs_cat(3, cs_int((long long)strlen(s)), ":", s) : "-"; }
int cs_hashed(Str s) { unsigned h = 2166136261u; for (; *s; s++) h = (h ^ (unsigned char)*s) * 16777619u; return (int)h; }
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
Str cs_fmt_ulong(unsigned long long n, const char *f) { char t[64], k = (char)(f[0] & ~32); int p = f[0] && f[1] ? atoi(f + 1) : 0; if (p > 40) p = 40; if (k == 'D') { snprintf(t, sizeof t, "%0*llu", p, n); return cs_str(t); } if (k == 'X') { snprintf(t, sizeof t, f[0] == 'X' ? "%0*llX" : "%0*llx", p, n); return cs_str(t); } return n <= LLONG_MAX ? cs_fmt_int((long long)n, f) : cs_fmt((double)n, f); }
int cs_date_part(long long t, int part) { time_t s = (time_t)t; struct tm m; localtime_r(&s, &m); int v[] = {m.tm_year + 1900, m.tm_mon + 1, m.tm_mday, m.tm_hour, m.tm_min, m.tm_sec, m.tm_wday, m.tm_yday + 1}; return v[part]; }
Str cs_date(long long t, const char *f) {   /* yyyy MM dd HH mm ss ddd dddd MMM MMMM */
    char o[300]; size_t w = 0; time_t s = (time_t)t; struct tm m; localtime_r(&s, &m);
    while (*f && w < 250) { size_t n = 1; while (f[n] == *f) n++; const char *how = NULL; int v = -1; switch (*f) { case 'y': v = m.tm_year + 1900; if (n < 3) v %= 100; break; case 'M': if (n > 2) how = n == 3 ? "%b" : "%B"; else v = m.tm_mon + 1; break; case 'd': if (n > 2) how = n == 3 ? "%a" : "%A"; else v = m.tm_mday; break; case 'H': v = m.tm_hour; break; case 'h': v = (m.tm_hour + 11) % 12 + 1; break; case 'm': v = m.tm_min; break; case 's': v = m.tm_sec; break; }
        if (how) w += strftime(o + w, sizeof o - w, how, &m); else if (v >= 0) w += (size_t)snprintf(o + w, sizeof o - w, "%0*d", (int)(n > 4 ? 4 : n), v); else for (size_t i = 0; i < n && w < 250; i++) o[w++] = *f; f += n; }
    return keep(o, w);
}
static const char *step(const char *s) { s++; while (((unsigned char)*s & 0xc0) == 0x80) s++; return s; }
int cs_length(Str s) { if (!s) return 0; if (s == near_.s) return near_.n; int n = 0; const char *p = s; for (; *p; p++) n += ((unsigned char)*p & 0xc0) != 0x80; if (n >= 32 && inside) near_.s = near_.p = s, near_.n = n, near_.i = 0; return n; }
int cs_letter(Str s, int i, const char *file, int line) {
    cs_ok(s, file, line); int n = 0; const char *p = s; if (s == near_.s && i >= near_.i) n = near_.i, p = near_.p; for (; *p && n < i; n++) p = step(p); if (s == near_.s && *p) near_.i = n, near_.p = p; if (i < 0 || !*p) cs_die(5, file, line, "letter %d does not exist, there are %d (counted from 0)", i, cs_length(s));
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
Str cs_join(Str by, CsList *l) { if (!l) return ""; size_t n = 0, k = by ? strlen(by) : 0; Str *v = l->v; for (int i = 0; i < l->n; i++) n += (v[i] ? strlen(v[i]) : 0) + k; char *o = cs_new(n, 1), *w = o; for (int i = 0; i < l->n; i++) { if (i && k) w = stpcpy(w, by); if (v[i]) w = stpcpy(w, v[i]); } return whole(o); }
int cs_parse(Str s, double *to, int whole) { *to = 0; if (!s) return 0; while (*s == ' ') s++; if (!*s) return 0; char *e; double d = strtod(s, &e); if (strpbrk(s, "xXnN")) return 0; while (*e == ' ') e++; if (*e || (whole && (d != floor(d) || strpbrk(s, ".eE") || (whole == 1 && fabs(d) > 2147483648.)))) return 0; *to = d; return 1; }
int cs_hex(Str s, long long *to, int most) { *to = 0; if (!s) return 0; while (*s == ' ') s++; int n = (int)strspn(s, "0123456789abcdefABCDEF"), z = (int)strspn(s, "0"); if (!n || n - (z < n ? z : n) > most || s[n + (int)strspn(s + n, " ")]) return 0; *to = (long long)strtoull(s, NULL, 16); return 1; }
int cs_whole(Str s, long long *to, long long least, unsigned long long most) { *to = 0; if (!s) return 0; while (*s == ' ') s++; int minus = *s == '-'; if (*s == '-' || *s == '+') s++; if (*s < '0' || *s > '9') return 0; unsigned long long n = 0; for (; *s >= '0' && *s <= '9'; s++) if (__builtin_mul_overflow(n, 10ull, &n) || __builtin_add_overflow(n, (unsigned long long)(*s - '0'), &n)) return 0; while (*s == ' ') s++; if (*s || (minus ? n > 0ull - (unsigned long long)least : n > most)) return 0; *to = (long long)(minus ? 0ull - n : n); return 1; }
long long cs_wholly(Str s, long long least, unsigned long long most, const char *what, const char *file, int line) { long long n; if (!cs_whole(s, &n, least, most)) cs_die(14, file, line, "\"%s\" does not go into %s", s ? s : "", what); return n; }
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
void cs_reverse(CsList *l, size_t size) { for (int i = 0, j = l ? l->n - 1 : 0; i < j; i++, j--) { char *a = (char *)l->v + (size_t)i * size, *b = (char *)l->v + (size_t)j * size; for (size_t k = 0; k < size; k++) { char t = a[k]; a[k] = b[k]; b[k] = t; } } }
CsDict *cs_dict(int words) { CsDict *d = cs_new(sizeof *d, 0); d->words = words; d->keys = cs_list(0, 8, "", 0); d->vals = cs_list(0, 8, "", 0); return d; }
static size_t hash(CsDict *d, Str s, long long k) { size_t h = 1469598103934665603ull; if (!d->words) return (size_t)k * 11400714819323198485ull >> 20; for (; s && *s; s++) h = (h ^ (unsigned char)*s) * 1099511628211ull; return h ^ h >> 29; }
static int same_key(CsDict *d, int i, Str s, long long k) { return d->words ? cs_same(((Str *)d->keys->v)[i], s) : ((long long *)d->keys->v)[i] == k; }
int cs_key(CsDict *d, Str s, long long k) { if (!d->room) return -1; for (size_t h = hash(d, s, k) & (size_t)(d->room - 1);; h = (h + 1) & (size_t)(d->room - 1)) { int i = d->at[h]; if (i < 0) return -1; if (same_key(d, i, s, k)) return i; } }
static void rehash(CsDict *d) { d->room = 8; while (d->room < d->keys->n * 2 + 2) d->room *= 2; d->at = cs_new((size_t)d->room * sizeof(int), 1); memset(d->at, 255, (size_t)d->room * sizeof(int)); for (int i = 0; i < d->keys->n; i++) { size_t h = hash(d, d->words ? ((Str *)d->keys->v)[i] : NULL, d->words ? 0 : ((long long *)d->keys->v)[i]) & (size_t)(d->room - 1); while (d->at[h] >= 0) h = (h + 1) & (size_t)(d->room - 1); d->at[h] = i; } }
void *cs_val(CsDict *d, Str s, long long k, size_t size, int add, const char *file, int line) {
    cs_ok(d, file, line); if (d->words && !s) cs_die(11, file, line, "the key is null"); int i = cs_key(d, s, k); if (i < 0 && !add) { if (d->words) cs_die(13, file, line, "there is no \"%s\" in it", s); cs_die(13, file, line, "there is no %lld in it", k); } if (i >= 0 && add == 2) cs_die(5, file, line, "it is in there already"); if (i >= 0) return (char *)d->vals->v + (size_t)i * size;
    if (d->words) *(Str *)cs_push(d->keys, 8) = s; else *(long long *)cs_push(d->keys, 8) = k; void *v = cs_push(d->vals, size); memset(v, 0, size); if (d->keys->n * 2 > d->room) rehash(d); else { size_t h = hash(d, s, k) & (size_t)(d->room - 1); while (d->at[h] >= 0) h = (h + 1) & (size_t)(d->room - 1); d->at[h] = d->keys->n - 1; } return v;
}
void cs_real(CsDict *d, const void *k, size_t size) { if (!d->real) d->real = cs_list(0, size, "", 0); d->size = size; if (d->real->n < d->keys->n) memcpy(cs_push(d->real, size), k, size); }
CsList *cs_grid(int rows, int wide, size_t size, const char *file, int line) { if (rows < 0 || wide < 0) cs_die(5, file, line, "an array cannot be %d by %d", rows, wide); CsList *l = cs_list(rows * wide, size, file, line); l->wide = wide; return l; }
CsList *cs_letters(Str s) { int n = cs_length(s), i = 0; CsList *l = cs_list(n, sizeof(int), "", 0); for (const char *p = s; p && *p; p = step(p)) ((int *)l->v)[i++] = cs_letter(p, 0, "", 0); return l; }
CsList *cs_pairs(CsDict *d) { CsList *l = cs_list(d->keys->n, sizeof(CsPair), "", 0); for (int i = 0; i < l->n; i++) ((CsPair *)l->v)[i] = (CsPair){d, i}; return l; }
int cs_order(Str a, Str b) { return by_word(&a, &b); }
Str cs_times(int c, int n) { if (n < 1) return ""; Str o = cs_char(c); size_t k = strlen(o); char *w = cs_new(k * (size_t)n, 1); for (int i = 0; i < n; i++) memcpy(w + (size_t)i * k, o, k); return w; }
long long cs_time(int y, int mo, int d, int h, int mi, int s) { struct tm t = {.tm_year = y - 1900, .tm_mon = mo - 1, .tm_mday = d, .tm_hour = h, .tm_min = mi, .tm_sec = s, .tm_isdst = -1}; return (long long)mktime(&t); }
long long cs_day(long long t) { return cs_time(cs_date_part(t, 0), cs_date_part(t, 1), cs_date_part(t, 2), 0, 0, 0); }
long long cs_today(void) { return cs_day((long long)time(NULL)); }
Str cs_span(double s) { char t[60], *p = t; if (s < 0) *p++ = '-', s = -s; long long n = (long long)s; if (n >= 86400) p += sprintf(p, "%lld.", n / 86400); p += sprintf(p, "%02d:%02d:%02d", (int)(n / 3600 % 24), (int)(n / 60 % 60), (int)(n % 60)); if (s - (double)n >= .001) sprintf(p, ".%03d", (int)((s - (double)n) * 1000)); return cs_str(t); }
int cs_undict(CsDict *d, Str s, long long k, size_t size) { int i = cs_key(d, s, k); if (i < 0) return 0; cs_drop(d->keys, i, 8, "", 0); cs_drop(d->vals, i, size, "", 0); if (d->real) cs_drop(d->real, i, d->size, "", 0); rehash(d); return 1; }
void cs_dict_clear(CsDict *d) { d->keys->n = d->vals->n = 0; d->room = 0; if (d->real) d->real->n = 0; }
void cs_print(Str s, int line) { fputs(s ? s : "", stdout); if (line) putchar('\n'); fflush(stdout); }
CsList *cs_controls(Form *f) { CsList *l = cs_list(0, sizeof(Control *), "", 0); for (int i = 0; i < f->count; i++) *(Control **)cs_push(l, sizeof(Control *)) = f->controls[i]; return l; }
int cs_random(int from, int to) { static int seeded; if (!seeded) { seeded = 1; srandom((unsigned)time(NULL) ^ (unsigned)clock()); } return to <= from ? from : from + (int)(random() % ((long)to - from)); }
#endif
#endif
