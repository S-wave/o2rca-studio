#include "form2.h"
#include "form3.h"
#include "music.h"

void form2_load(Form *form) { set_picture(cover, cover_of(&album)); set_text(title, "%s", album.title); set_text(artist, "%s", album.artist); }

void songs_paint(Control *sender)
{
    Song *s = &song[sender->row]; int on = sender->row == song_now;
    if (on || sender->touch_down) draw_box(0, 0, sender->w, 112, grey(on ? 255 : 40));
    draw_text_block(24, 34, sender->w - 200, 1, 5, grey(on ? 0 : 255), s->title);
    if (s->seconds) draw_words(sender->w - 120, 38, 4, grey(on ? 60 : 150), "%d:%02d", s->seconds / 60, s->seconds % 60);
}

void songs_changed(Control *sender) { play_song(sender->selected); show_form(form3); }
