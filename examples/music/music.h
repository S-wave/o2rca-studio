/* What the three pages share: the albums that were found, the open one, and what plays. */
#pragma once
#include "o2app.h"
typedef struct { char id[120], title[160], artist[120]; } Album;
typedef struct { char file[300], title[160]; int seconds; } Song;
extern Album albums_found[60]; extern int album_count;
extern Album album; extern Song song[200]; extern int song_count, song_now;
void play_song(int i);
void open_album(int i);
const char *cover_of(const Album *a);
