#include "form1.h"
#include "form3.h"
#include "music.h"
#include <stdio.h>

static void found(int ok, const char *text)
{
    album_count = 0;
    for (int i = 0, n = json_count(text, "response.docs"); ok && i < n && album_count < 60; i++) {
        const char *one = json_text(text, format_text("response.docs.%d", i)), *artist = json_text(one, "creator");
        if (*artist == '[') artist = json_text(one, "creator.0");
        Album *a = &albums_found[album_count++];
        snprintf(a->id, sizeof a->id, "%s", json_text(one, "identifier")); snprintf(a->title, sizeof a->title, "%s", json_text(one, "title")); snprintf(a->artist, sizeof a->artist, "%s", artist);
    }
    set_count(albums, album_count); scroll_to(albums, 0);
    set_text(note, ok ? album_count ? "free albums from the Internet Archive" : "nothing was found" : "no answer. Is there internet?");
}

static void look_for(const char *what)
{
    set_text(note, "looking...");
    fetch(format_text("https://archive.org/advancedsearch.php?q=%s&fl%%5B%%5D=identifier&fl%%5B%%5D=title&fl%%5B%%5D=creator&sort%%5B%%5D=downloads+desc&rows=60&output=json",
                      url_text(format_text("collection:netlabels AND mediatype:audio %s%s", *what ? "AND " : "", what))), found);
}

void form1_load(Form *form)
{
    if (!album_count) { set_text(search, "%s", saved_value("search", "")); look_for(search->text); }
    now->visible = song_now >= 0;
    if (song_now >= 0) set_text(now, "%s", song[song_now].title);
}

void search_click(Control *sender) { save_value("search", "%s", search->text); look_for(search->text); }

void albums_paint(Control *sender)
{
    Album *a = &albums_found[sender->row];
    if (sender->touch_down) draw_box(0, 0, sender->w, 154, grey(40));
    if (!draw_picture(cover_of(a), 0, 0, 154, 154, 1)) draw_box(0, 0, 154, 154, grey(30));
    draw_text_block(180, 18, sender->w - 190, 1, 6, grey(255), a->title);
    draw_text_block(180, 86, sender->w - 190, 1, 4, grey(150), a->artist);
}

void albums_changed(Control *sender) { open_album(sender->selected); }
void now_click(Control *sender) { show_form(form3); }
