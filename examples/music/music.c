#include "music.h"
#include <stdio.h>
#include "form2.h"
Album albums_found[60], album; int album_count;
Song song[200]; int song_count, song_now = -1;

const char *cover_of(const Album *a) { return format_text("https://archive.org/services/img/%s", a->id); }

/* The page of one album says which files it has. The MP3s among them are the songs. */
static void songs_came(int ok, const char *text)
{
    song_count = 0; song_now = -1;
    for (int i = 0, n = json_count(text, "result"); ok && i < n && song_count < 200; i++) {
        const char *one = json_text(text, format_text("result.%d", i)), *file = json_text(one, "name");
        if (!strstr(file, ".mp3") || strstr(file, "_64kb") || strstr(file, "_sample")) continue;
        Song *s = &song[song_count++];
        const char *title = json_text(one, "title"), *length = json_text(one, "length");
        snprintf(s->file, sizeof s->file, "%s", file); snprintf(s->title, sizeof s->title, "%s", *title ? title : file);
        const char *colon = strchr(length, ':'); s->seconds = colon ? atoi(length) * 60 + atoi(colon + 1) : atoi(length);
    }
    set_count(form2_songs, song_count);
    if (!song_count) toast("nothing to play in this one");
}

void open_album(int i)
{
    album = albums_found[i]; song_count = 0; set_count(form2_songs, 0);
    fetch(format_text("https://archive.org/metadata/%s/files", album.id), songs_came);
    show_form(form2);
}

static void song_over(int ok)
{
    if (ok && song_now + 1 < song_count) play_song(song_now + 1);
    if (!ok) toast("this song cannot be played");
}

void play_song(int i)
{
    if (i < 0 || i >= song_count) return;
    song_now = i; on_sound_end(song_over);
    char path[900] = ""; char *w = path;   /* a file can be in a folder: the slashes stay */
    for (const char *s = song[i].file; *s && w < path + 890; s++) w += *s == '/' ? sprintf(w, "/") : sprintf(w, "%s", url_text(format_text("%c", *s)));
    sound_play(format_text("https://archive.org/download/%s/%s", album.id, path));
    redraw();
}
