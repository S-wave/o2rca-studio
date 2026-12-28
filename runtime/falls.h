/* Crash reports. An app that falls over, or that does not come back to its loop for 5 seconds, writes down by itself where it was
 * and what it was doing: crashes/<time>-<process>.txt next to the program, where Studio can read it (what an app on the phone saves belongs
 * to root). Studio collects them, from the phone too. Nobody has to watch. */
#include <time.h>
#ifndef sigev_notify_thread_id
#define sigev_notify_thread_id _sigev_un._tid
#endif
#define LATE_AFTER 5
#define KEEP_REPORTS 20
extern const char o2_code[] __attribute__((weak));   /* which code it was built from */
extern char __executable_start[], etext[];
static struct { char folder[760], file[820], names[24][16]; uid_t uid; gid_t gid; timer_t late; int watching, on; double began, stuck; pid_t main; uintptr_t top; } fall;

static long memory_now(void) { char b[80]; int f = open("/proc/self/statm", O_RDONLY | O_CLOEXEC); ssize_t n = f < 0 ? 0 : read(f, b, sizeof b - 1); if (f >= 0) close(f); if (n <= 0) return 0; b[n] = 0; char *s = strchr(b, ' '); return s ? strtol(s, NULL, 10) * sysconf(_SC_PAGESIZE) >> 20 : 0; }

/* From inside a signal: only plain calls, nothing that may wait for what the app was just holding. */
static int inside(void **at, int n) { int k = 0; for (int i = 0; i < n; i++) k += (uintptr_t)at[i] >= (uintptr_t)__executable_start && (uintptr_t)at[i] < (uintptr_t)etext; return k; }
/* The way back. Out of the kernel's clock the usual way finds nothing on ARM: there every function leaves its caller's place on the stack. */
static int way_back(void **at, int most, void *u) {
    int n = backtrace(at, most);
#if defined(__aarch64__)
    ucontext_t *c = u; uintptr_t pc = c->uc_mcontext.pc, sp = c->uc_mcontext.sp, fp = c->uc_mcontext.regs[29]; void *mine[60]; int k = 0; if (gettid() != fall.main) return n;
    mine[k++] = (void *)pc; if (!inside(mine, 1)) mine[k++] = (void *)c->uc_mcontext.regs[30];
    while (k < 60 && k < most && fp >= sp && fp + 16 <= fall.top && !(fp & 15)) { uintptr_t *f = (uintptr_t *)fp; mine[k++] = (void *)f[1]; if (f[0] <= fp) break; fp = f[0]; }
    int from = 0; for (int j = 0; j < n; j++) if ((uintptr_t)at[j] == pc) { from = j; break; }
    if (inside(mine, k) > (from || n == 0 ? inside(at + from, n - from) : 0)) { memcpy(at, mine, (size_t)k * sizeof *mine); n = k; }
#else
    (void)u;
#endif
    return n;
}
static void report(const char *kind, int sig, uintptr_t pc, void *u) {
    void *at[60]; char s[2400], hex[60][20], *argv[70] = {"addr2line", "-a", "-f", "-i", "-e", s + 2300}; int argc = 6, n = way_back(at, 60, u), k; uintptr_t lo = (uintptr_t)__executable_start, hi = (uintptr_t)etext;
    k = snprintf(s, 700, "o2-%s %d", !strcmp(kind, "fell") ? "fell" : "late", sig);
    int from = 0; for (int j = 0; j < n; j++) if ((uintptr_t)at[j] == pc) { from = j + 1; break; }   /* the ones before are this report itself */
    for (int j = from - 1; j < n; j++) { uintptr_t a = j < from ? pc : (uintptr_t)at[j] - 1; if (a < lo || a >= hi) continue; if (k < 860) k += snprintf(s + k, 40, " %lx", (unsigned long)(a - lo)); snprintf(hex[argc - 6], 20, "%lx", (unsigned long)(a - lo)); argv[argc] = hex[argc - 6]; if (++argc == 66) break; }
    argv[argc] = NULL; s[k++] = '\n'; if (write(1, s, (size_t)k) < 0) {}
    if (!fall.folder[0]) return;
    if (!mkdir(fall.folder, 0755) && chown(fall.folder, fall.uid, fall.gid)) {}
    struct timespec now; clock_gettime(CLOCK_REALTIME, &now); snprintf(fall.file, sizeof fall.file, "%s/%ld-%d.txt", fall.folder, (long)now.tv_sec, (int)getpid());
    int f = open(fall.file, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644); if (f < 0) { fall.file[0] = 0; return; } if (fchown(f, fall.uid, fall.gid)) {}
    const char *name = getenv("O2APP_NAME"), *try = getenv("O2APP_TRY"); Form *form = depth ? stack[depth - 1] : NULL; const char *volatile code = o2_code;
    k = snprintf(s, 2200, "kind %s\nsignal %d\ntime %ld\nafter %.1f\nmemory %ld\nplace %s\ncode %s\n", kind, sig, (long)now.tv_sec, seconds() - fall.began, memory_now(), !phone ? "pc" : try && *try == '1' ? "try" : "tile", code ? code : "-");
    if (name) k += snprintf(s + k, 200, "name %.150s\n", name); if (form && form->name) k += snprintf(s + k, 200, "form %.100s\n", form->name);
    if (doing && doing->name) k += snprintf(s + k, 200, "control %.100s\n", doing->name); if (doing && doing->kind == K_DRAWLIST) k += snprintf(s + k, 40, "row %d\n", doing->row);
    k += snprintf(s + k, 20, "stack\n"); if (write(f, s, (size_t)k) < 0) {}
    snprintf(s + 2300, 90, "/proc/%d/exe", (int)getpid()); pid_t p = argc > 6 ? _Fork() : -1;
    if (!p) { dup2(f, 1); int no = open("/dev/null", O_RDWR); dup2(no, 0); dup2(no, 2); execv("/usr/bin/addr2line", argv); _exit(1); }
    if (p > 0) { int st; while (waitpid(p, &st, 0) < 0 && errno == EINTR) {} }
    if (write(f, "end\n", 4) < 0) {} close(f); k = snprintf(s, 900, "o2-report %s\n", fall.file); if (write(1, s, (size_t)k) < 0) {}
}
static uintptr_t place_of(void *u) {
    ucontext_t *c = u;
#if defined(__aarch64__)
    return c->uc_mcontext.pc;
#else
    return (uintptr_t)c->uc_mcontext.gregs[REG_RIP];
#endif
}
static void fell(int sig, siginfo_t *i, void *u) {
    ucontext_t *c = u;
#if defined(__aarch64__)
    uintptr_t sp = c->uc_mcontext.sp;
#else
    uintptr_t sp = (uintptr_t)c->uc_mcontext.gregs[REG_RSP];
#endif
    if (sig == SIGSEGV && (uintptr_t)i->si_addr + 65536 > sp && (uintptr_t)i->si_addr < sp + 65536) sig = 99;   /* 99: the stack is full */
    report("fell", sig, place_of(u), u); if (phone) { char s[40]; int k = snprintf(s, sizeof s, "fell %d", sig); if (send(out_fd, s, (size_t)k, MSG_NOSIGNAL) < 0) {} }
    sig = i->si_signo; signal(sig, SIG_DFL); raise(sig);
}
static void late(int sig, siginfo_t *i, void *u) { (void)i; int e = errno; if (!fall.stuck) { fall.stuck = seconds() - LATE_AFTER; report("late", sig, place_of(u), u); } errno = e; }

/* on: from here on it has 5 seconds to come back. off: it waits for something to happen, as long as that takes */
static void watched(int on) {
    if (!fall.watching || (fall.on == on && !on)) return;
    fall.on = on; timer_settime(fall.late, 0, &(struct itimerspec){.it_value.tv_sec = on ? LATE_AFTER : 0}, NULL);
    if (fall.stuck) { if (fall.file[0]) { char s[60]; int k = snprintf(s, sizeof s, "again %.1f\n", seconds() - fall.stuck), f = open(fall.file, O_WRONLY | O_APPEND | O_CLOEXEC); if (f >= 0) { if (write(f, s, (size_t)k) < 0) {} close(f); } } fall.stuck = 0; }
}
/* Started for the debugger, it stands still here, before any of the app's own code, until the debugger lets it go.
 * On the phone it is root's, so it brings a gdbserver of its own, behind a socket that only the user can open. */
volatile int o2_go; static int held_by_debugger;
static void hold_for_debugger(void) {
    char how[200] = ""; const char *e = getenv("O2APP_DEBUG"); if (e) snprintf(how, sizeof how, "%s", e); else if (getenv("O2APP_TRY")) { int f = open("debug", O_RDONLY | O_CLOEXEC | O_NOFOLLOW); if (f < 0) return; ssize_t n = read(f, how, sizeof how - 1); close(f); unlink("debug"); how[n > 0 ? n : 0] = 0; how[strcspn(how, "\n")] = 0; }
    if (!how[0]) return; held_by_debugger = 1; prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY); pid_t me = getpid();
    if (strcmp(how, "here")) {
        struct sockaddr_un a = {.sun_family = AF_UNIX}; snprintf(a.sun_path, sizeof a.sun_path, "%s", how); unlink(a.sun_path); int s = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0); struct stat h; const char *home = getenv("HOME");
        if (bind(s, (void *)&a, sizeof a) || chmod(a.sun_path, 0600) || (home && !stat(home, &h) && !getuid() && chown(a.sun_path, h.st_uid, h.st_gid)) || listen(s, 1)) { printf("the debugger's socket: %s\n", strerror(errno)); return; }
        setpgid(0, 0);   /* Pause goes to the whole group: the app is one of its own, and the gdbserver not in it */
        if (!fork()) { setsid(); alarm(30); int c = accept(s, NULL, NULL); alarm(0); unlink(a.sun_path); if (c < 0) _exit(1); dup2(c, 0); dup2(c, 1); char pid[20]; snprintf(pid, sizeof pid, "%d", (int)me); int no = open("/dev/null", O_WRONLY); dup2(no, 2); execlp("gdbserver", "gdbserver", "--once", "--attach", "-", pid, (char *)NULL); _exit(127); }
        close(s); }
    printf("o2-hold %d\n", (int)me); fflush(stdout); for (double t = seconds(); !o2_go && seconds() - t < 30;) usleep(5000);
}
static int older(const void *a, const void *b) { return strcmp(*(char *const *)a, *(char *const *)b); }
static void catch_falls(void) {
    static char room[131072]; stack_t alt = {.ss_sp = room, .ss_size = sizeof room}; sigaltstack(&alt, NULL); void *once[2]; backtrace(once, 2);   /* loads what it needs now, not in the middle of a crash */
    struct sigaction a = {.sa_sigaction = fell, .sa_flags = SA_SIGINFO | SA_ONSTACK | SA_RESETHAND}; const int s[] = {SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGTRAP, SIGABRT}; for (int i = 0; i < 6; i++) sigaction(s[i], &a, NULL);
    struct stat h; const char *home = getenv("HOME"); fall.uid = getuid(); fall.gid = getgid(); if (home && !stat(home, &h)) fall.uid = h.st_uid, fall.gid = h.st_gid;
    pthread_attr_t mine; void *low; size_t size; fall.main = gettid(); if (!pthread_getattr_np(pthread_self(), &mine)) { if (!pthread_attr_getstack(&mine, &low, &size)) fall.top = (uintptr_t)low + size; pthread_attr_destroy(&mine); }
    fall.began = seconds(); snprintf(fall.folder, sizeof fall.folder, "%s/crashes", exe_folder());
    DIR *d = opendir(fall.folder); if (d) { char *all[400]; int n = 0; struct dirent *e; while (n < 400 && (e = readdir(d))) if (strstr(e->d_name, ".txt")) all[n++] = strdup(e->d_name); closedir(d); qsort(all, (size_t)n, sizeof *all, older);
        for (int i = 0; i < n; i++) { char f[1100]; snprintf(f, sizeof f, "%s/%s", fall.folder, all[i]); if (i < n - KEEP_REPORTS + 1) unlink(f); free(all[i]); } }
    struct sigaction l = {.sa_sigaction = late, .sa_flags = SA_SIGINFO | SA_ONSTACK | SA_RESTART}; sigaction(SIGRTMIN + 3, &l, NULL);
    struct sigevent e = {.sigev_notify = SIGEV_THREAD_ID, .sigev_signo = SIGRTMIN + 3}; e.sigev_notify_thread_id = gettid(); fall.watching = !held_by_debugger && !timer_create(CLOCK_MONOTONIC, &e, &fall.late);   /* standing still for the debugger is no crash */
}
