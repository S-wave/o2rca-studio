#include "form3.h"
#include "matrix.h"

void form3_load(Form *form) { set_title(form3, "%s", room[room_open].name); set_count(talk, room[room_open].count); scroll_to(talk, room[room_open].count); }

static int follows(int i) { Message *m = room[room_open].m; return i > 0 && !strcmp(m[i].who, m[i - 1].who); }   /* the same person goes on */

void talk_measure(Control *sender) { Message *m = &room[room_open].m[sender->row]; sender->row_h = text_block_height(sender->w * 80 / 100 - 48, 100, 5, m->text) + 60 + (m->mine || follows(sender->row) ? 0 : 44); }

void talk_paint(Control *sender)
{
    Message *m = &room[room_open].m[sender->row]; int most = sender->w * 80 / 100, y = 0, h = text_block_height(most - 48, 100, 5, m->text), w = most;
    if (!strchr(m->text, '\n') && words_width(5, m->text) < most - 48) w = words_width(5, m->text) + 48;
    if (!m->mine && !follows(sender->row)) { draw_text_block(0, 4, most, 1, 4, grey(150), m->who); y = 44; }
    draw_box(m->mine ? sender->w - w : 0, y, w, h + 44, grey(m->mine ? 255 : 34));
    draw_text_block((m->mine ? sender->w - w : 0) + 24, y + 24, most - 48, 100, 5, grey(m->mine ? 0 : 255), m->text);
}

void send_click(Control *sender) { if (*say->text) { matrix_say(room_open, say->text); set_text(say, "%s", ""); } }
