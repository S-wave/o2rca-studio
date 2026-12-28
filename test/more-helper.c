#include <stdio.h>
#include "o2app.h"
/* called from C# */
int add_up(const int *v, int n) { int s = 0; for (int i = 0; i < n; i++) s += v[i]; return s; }
const char *greet(const char *who) { static char t[60]; snprintf(t, sizeof t, "hello %s from C", who); return t; }
void fill(unsigned char *b, int n) { for (int i = 0; i < n; i++) b[i] = (unsigned char)(i * 100); }
void later(void (*done)(int n), int n) { done(n * 2); }
int odd_one(struct tm *t) { (void)t; return 0; }
static int hidden(int a) { return a; }
int uses(void) { return hidden(1); }
