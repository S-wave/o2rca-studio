#include "form2.h"
#include "form3.h"
#include "matrix.h"

void rooms_paint(Control *sender)
{
    Room *r = &room[sender->row]; const char *name = r->name; while (*name == '#' || *name == '!' || *name == '@') name++;
    if (sender->touch_down) draw_box(0, 0, sender->w, 136, grey(40));
    draw_box(0, 4, 128, 128, grey(46)); draw_words(44, 36, 8, grey(200), "%.*s", (*name & 0xe0) == 0xc0 ? 2 : (*name & 0xf0) == 0xe0 ? 3 : 1, name);
    draw_text_block(154, 20, sender->w - 260, 1, 6, grey(255), r->name);
    if (r->count) draw_text_block(154, 82, sender->w - 260, 1, 4, grey(150), r->m[r->count - 1].text);
    if (r->unread) { draw_box(sender->w - 84, 44, 64, 48, grey(255)); draw_words(sender->w - 72, 52, 4, grey(0), "%d", r->unread > 99 ? 99 : r->unread); }
}

void rooms_changed(Control *sender) { room_open = sender->selected; room[room_open].unread = 0; show_form(form3); }

static void sure(int button) { if (button == 1) { matrix_leave(); close_form(); } }
void leave_click(Control *sender) { ask(sure, "sign out,stay", "Sign out of this account?"); }
