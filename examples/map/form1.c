#include "form1.h"
#include <math.h>
#include <stdio.h>

/* A map is squares of 256 dots. At every step closer there are twice as many each way.
 * cx, cy: the middle of the screen, 0 to 1 around the world. */
#define SQUARE 384
static double cx = .5, cy = .4; static double zoom = 3;
static double from_x, from_y; static int down;
static double me_x, me_y; static int me, follow;   /* where you are, once GPS knows */
static struct { double x, y; char name[200]; } place[20]; static int count, chosen = -1;

static double x_of(double lon) { return (lon + 180) / 360; }
static double y_of(double lat) { double r = lat * M_PI / 180; return (1 - log(tan(r) + 1 / cos(r)) / M_PI) / 2; }

void form1_load(Form *form)
{
    cx = atof(saved_value("x", ".5")); cy = atof(saved_value("y", ".35")); zoom = atof(saved_value("zoom", "3"));
}

void map_paint(Control *sender)
{
    int level = (int)(zoom + .5), n = 1 << level; double size = SQUARE * pow(2, zoom - level), world = n * size, left = cx * world - map->w / 2., top = cy * world - map->h / 2.;
    draw_box(0, 0, map->w, map->h, grey(20)); draw_tone(2);   /* grey and turned round: white on black */
    for (int y = (int)floor(top / size); y * size < top + map->h; y++)
        for (int x = (int)floor(left / size); x * size < left + map->w; x++)
            if (y >= 0 && y < n) draw_picture(format_text("https://tile.openstreetmap.org/%d/%d/%d.png", level, (x % n + n) % n, y), x * size - left, y * size - top, size, size, 1);
    draw_tone(0);
    for (int i = 0; i < count; i++) {
        double px = place[i].x * world - left, py = place[i].y * world - top;
        draw_circle(px, py, i == chosen ? 22 : 14, 0, grey(0)); draw_circle(px, py, i == chosen ? 16 : 9, 0, grey(255));
    }
    if (me) { draw_circle(me_x * world - left, me_y * world - top, 26, 0, grey(0)); draw_circle(me_x * world - left, me_y * world - top, 22, 5, grey(255)); draw_circle(me_x * world - left, me_y * world - top, 9, 0, grey(255)); }
    draw_box(0, map->h - 44, 520, 44, grey(0)); draw_words(12, map->h - 36, 3, grey(170), "(c) OpenStreetMap contributors");
}

void map_touch(Control *sender)
{
    double world = pow(2, zoom) * SQUARE;
    if (sender->touch_down && !down) { from_x = cx + sender->touch_x / world; from_y = cy + sender->touch_y / world; places->visible = 0; follow = 0; }
    down = sender->touch_down;
    if (down) { cx = from_x - sender->touch_x / world; cy = from_y - sender->touch_y / world; cx -= floor(cx); cy = cy < 0 ? 0 : cy > 1 ? 1 : cy; }
    else { save_value("x", "%.8f", cx); save_value("y", "%.8f", cy); save_value("zoom", "%.3f", zoom); }
}

/* Grows or shrinks around a spot: what is under it stays there. */
static void grow(double by, double x, double y)
{
    double to = zoom + by; to = to < 2 ? 2 : to > 19 ? 19 : to;
    double before = pow(2, zoom) * SQUARE, after = pow(2, to) * SQUARE; x -= map->w / 2.; y -= map->h / 2.;
    cx += x / before - x / after; cy += y / before - y / after; cy = cy < 0 ? 0 : cy > 1 ? 1 : cy; zoom = to;
}

void map_pinch(Control *sender)   /* two fingers, or the mouse wheel in Studio */
{
    double world = pow(2, zoom) * SQUARE; cx -= sender->pan_x / world; cy -= sender->pan_y / world; follow = 0;
    grow(log2(sender->pinch), sender->pinch_x, sender->pinch_y);
}

void closer_click(Control *sender) { grow(1, map->w / 2., map->h / 2.); }
void further_click(Control *sender) { grow(-1, map->w / 2., map->h / 2.); }

static void moved(const Place *p)
{
    if (p->refused) { toast("GPS stays off"); return; }
    if (!p->sure) { if (!me) toast("looking for satellites: %d", p->satellites); return; }
    me = 1; me_x = x_of(p->lon); me_y = y_of(p->lat); if (follow) { cx = me_x; cy = me_y; if (zoom < 14) zoom = 16; }
}

void me_button_click(Control *sender) { follow = 1; gps_start(moved); if (me) { cx = me_x; cy = me_y; } }

static void found(int ok, const char *text)
{
    count = 0; chosen = -1; list_clear(places);
    for (int i = 0, n = json_count(text, ""); ok && i < n && count < 20; i++) {
        const char *one = json_text(text, format_text("%d", i)), *name = json_text(one, "display_name");
        place[count].x = x_of(json_number(one, "lon")); place[count].y = y_of(json_number(one, "lat")); snprintf(place[count].name, sizeof place[count].name, "%s", name); count++;
        list_add(places, "%s", name);
    }
    places->visible = count > 0;
    if (!count) toast(ok ? "nothing was found" : "no answer. Is there internet?");
}

void search_click(Control *sender) { if (*search->text) fetch(format_text("https://nominatim.openstreetmap.org/search?format=json&limit=10&q=%s", url_text(search->text)), found); }

void places_changed(Control *sender) { chosen = sender->selected; cx = place[chosen].x; cy = place[chosen].y; zoom = 14; places->visible = 0; }
