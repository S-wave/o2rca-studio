#include "form3.h"
#include "form1.h"
#include "music.h"

static int shown = -1;

void form3_load(Form *form) { shown = -1; }

void beat_tick(Control *sender)   /* twenty times a second */
{
    if (song_now != shown && song_now >= 0) { shown = song_now; set_picture(cover, cover_of(&album)); set_text(title, "%s", song[shown].title); set_text(artist, "%s", album.artist); chart_clear(wave); }
    if (sound_playing()) chart_add(wave, sound_level());
    if (!seek->held) { seek->max = sound_length() > 0 ? (int)sound_length() : 1; seek->value = (int)sound_at(); }
    media->checked = sound_playing(); redraw();
}

void seek_changed(Control *sender) { sound_seek(seek->value); }

void media_click(Control *sender)
{
    if (sender->key == '<') { if (sound_at() > 4 || !song_now) sound_seek(0); else play_song(song_now - 1); }
    else if (sender->key == '>') play_song(song_now + 1);
    else if (sound_playing()) sound_pause();
    else sound_resume();
}
