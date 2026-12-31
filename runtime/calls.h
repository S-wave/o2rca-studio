/* A call: what the app talks over, for the phone's own call screen to show (call-app.h in the shell).
 * The control holds it all: value is what it is now, one of CALL_..., text who, sub a line under it, picture a face, checked whether
 * the microphone is off, hint the tiles. The app sets value when its side of the call changes; when the user does something, the phone
 * has set it before Changed comes, and key says what it was. */
static struct { Control *c; int sent, muted; char *who, *can, *face; } cal;
static Control *call_control(void) { Control *off = NULL; for (int i = depth; i-- > 0;) for (int j = 0; j < stack[i]->count; j++) { Control *c = stack[i]->controls[j]; if (c->kind == K_CALL) { if (c->enabled) return c; off = c; } } return off; }
static void call_forget(void) { free(cal.who); free(cal.can); free(cal.face); cal.who = cal.can = cal.face = NULL; cal.sent = cal.muted = 0; }
static void call_off(void) { if (cal.sent) say("call off\n"); call_forget(); }
/* Each round of the main loop: tells the phone what is new. */
static void call_round(void) {
    Control *c = designing ? NULL : call_control(); if (c != cal.c) { if (cal.c) call_off(); cal.c = c; } if (!c) return;
    if (!c->enabled || c->value < CALL_INCOMING || c->value > CALL_HELD) { c->value = CALL_NONE; if (cal.sent) c->checked = 0; call_off(); return; }
    char can[8], who[100], line[100], s[220]; int n = 0; if (!c->hint || strstr(c->hint, "mute")) can[n++] = 'm'; if (!c->hint || strstr(c->hint, "hold")) can[n++] = 'h'; if (c->hint && strstr(c->hint, "keypad")) can[n++] = 'k'; can[n] = 0;
    if (!cal.can || strcmp(can, cal.can)) { free(cal.can); cal.can = strdup(can); say("call can %s\n", can); }
    const char *pic = c->picture ? c->picture : ""; if (!cal.face || strcmp(pic, cal.face)) {   /* its middle, square, once it is here */
        const Picture *p = NULL; int was = tone; if (phone && *pic) { tone = 0; p = picture_of(pic); tone = was; } if (p) med_cover(p, "pic 191 800 800"); else if (phone && cal.face && *cal.face) say("pic 191 0 0\n"); if (p || !*pic || !phone) { free(cal.face); cal.face = strdup(pic); } }
    med_line(who, sizeof who, c->text); med_line(line, sizeof line, c->sub); snprintf(s, sizeof s, "%s\t%s", who, line);
    if (c->value != cal.sent || !cal.who || strcmp(s, cal.who)) { free(cal.who); cal.who = strdup(s); cal.sent = c->value; say("call state %d\t%s\n", c->value, s); }
    if ((c->checked != 0) != cal.muted) { cal.muted = c->checked != 0; say("call muted %d\n", cal.muted); }
}
static void call_now(int value, int key) { Control *c = cal.c; c->value = value; if (cal.sent) cal.sent = value; c->key = key; dirty = 1; call(c->on_changed, c); }
static void call_heard(const char *m) {   /* what was tapped, wherever: the call screen, the panel, Recents */
    Control *c = cal.c; int on; char d; if (!c || !cal.sent) return;
    if (!strcmp(m, "answer")) call_now(CALL_ACTIVE, 'a');
    else if (!strcmp(m, "end") || !strcmp(m, "decline") || !strcmp(m, "busy")) { int busy = *m == 'b'; if (busy) call_forget(); call_now(CALL_NONE, busy ? 'b' : *m); c->checked = 0; if (!busy && c->value == CALL_NONE) { cal.sent = 1; call_off(); } }   /* once the app is done with it, the phone may say so */
    else if (sscanf(m, "hold %d", &on) == 1) { if (c->value == (on ? CALL_ACTIVE : CALL_HELD)) call_now(on ? CALL_HELD : CALL_ACTIVE, on ? 'h' : 'r'); }
    else if (sscanf(m, "mute %d", &on) == 1) { c->checked = cal.muted = on != 0; c->key = 'm'; dirty = 1; call(c->on_click, c); }
    else if (sscanf(m, "dtmf %c", &d) == 1) { c->key = d; dirty = 1; call(c->on_click, c); }
}
