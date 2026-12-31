/* O²RCA apps: what your code can use. The form files say what is on a form, your .c files what it does. */
#ifndef O2APP_H
#define O2APP_H
#include <math.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct Form Form;
typedef struct Control Control;
typedef void (*Handler)(Control *sender);
typedef void (*FormHandler)(Form *form);

/* A thing on a form. Read and change these fields freely; the form is drawn anew after every event. */
struct Control {
    const char *name;
    Form *form;
    int kind;
    int x, y, w, h;            /* a form is 1080 wide */
    int visible, enabled;
    char *text;                /* change it with set_text() */
    int value, min, max;       /* slider, progress (value -1: busy) */
    int checked;               /* switch */
    int selected, count;       /* list: the chosen row (-1: none), how many rows */
    int interval;              /* timer: milliseconds */
    int size, shade, filled, multiline;
    int letter_width;          /* with HeadingFont: 100 the letters as they are, 0 the narrowest */
    int key;                   /* keypad: '0'..'9' '*' '#', or 8 (delete) and 13 (done); media: '<' 'p' '>'; activity: these and more; call: see its help */
    char *sub;                 /* the small line: change it with set_sub() */
    double *data; int points;  /* chart, bars, wave: what was added */
    int held;                  /* a finger is on it */
    int row, row_h;            /* DrawList: the row to draw or to measure. Lists: the row held or tapped; in Scrolled the first one seen */
    int step, columns;         /* stepper; grid */
    int touch_x, touch_y, touch_down;   /* canvas: where the finger is, inside the canvas */
    int touch2_x, touch2_y, touch2_down;   /* canvas: a second finger */
    double pinch; int pinch_x, pinch_y, pan_x, pan_y;   /* canvas, in its Pinch event: grew by this much since the last one, around here, and moved */
    void *tag;                 /* yours */
    /* the rest is the runtime's */
    char **items; int align, heading, icon, anchor, password, dx, dy, dw, dh, lx, ly, lw, lh, only, room, pin, letters, grip, goal, known, stay; double hue[3]; char *unit, *picture, *hint; double *rows_at; Handler on_measure; int face, shown, told, talks; double since, blink, blinks; char *saying; int put[5];
    double scroll, speed, next, scroll_was, end_was; Handler on_click, on_changed, on_tick, on_paint, on_touch, on_pinch, on_hold, on_twice, on_press, on_release, on_enter, on_focus, on_leave, on_scrolled, on_end, on_open, on_shut;
};
struct Form { const char *name; char *title; int w, h; void *tag; Control **controls; int count; FormHandler on_load, on_close, on_shown, on_hidden, on_resized, on_back; int loaded, dw, dh, lw, lh; int fullscreen; /* 1: no heading and no status bar */ int keep_open; /* set to 1 in the Back event: it stays */
    int orientation; /* 0: however the phone is held; or one of these */ int autorotate; /* 0: it never turns by itself */ };
enum { PORTRAIT = 1, LANDSCAPE, PORTRAIT_REVERSED, LANDSCAPE_REVERSED };

void set_text(Control *c, const char *format, ...) __attribute__((format(printf, 2, 3)));
void set_title(Form *form, const char *format, ...) __attribute__((format(printf, 2, 3)));

void list_add(Control *list, const char *format, ...) __attribute__((format(printf, 2, 3)));
void list_clear(Control *list);
const char *list_text(Control *list, int row);       /* "" when there is no such row */

void set_sub(Control *c, const char *format, ...) __attribute__((format(printf, 2, 3)));
void set_picture(Control *c, const char *name);      /* one of the app's, a whole path, or https://... */
void set_face(Control *orcinus, const char *face);   /* calm closed curious focused happy smug bored surprised singing angry */
void set_count(Control *drawlist, int rows);         /* how many rows; again when they changed */
void scroll_to(Control *list, int row);
void chart_add(Control *c, double value);            /* chart and wave: one more, on the right */
void chart_clear(Control *c);
void bar_add(Control *bars, double value, const char *format, ...) __attribute__((format(printf, 3, 4)));
void chat_add(Control *chat, int mine, const char *format, ...) __attribute__((format(printf, 3, 4)));
void log_add(Control *log, const char *format, ...) __attribute__((format(printf, 2, 3)));

void show_form(Form *form);                          /* on top of this one; the back arrow returns */
void close_form(void);                               /* back to the form before; the last one ends the app */
void message_box(const char *format, ...) __attribute__((format(printf, 1, 2)));
void toast(const char *format, ...) __attribute__((format(printf, 1, 2)));   /* a notice that goes by itself */
/* A question: ask(answered, "delete,cancel", "Delete %s?", name). answered(1) is the first button, answered(0) the back arrow. */
void ask(void (*answered)(int button), const char *buttons, const char *format, ...) __attribute__((format(printf, 3, 4)));
void redraw(void);                                   /* only needed outside of an event */
double seconds(void);                                /* a clock that only goes forward */

/* Drawing, inside a canvas' paint event. 0,0 is the canvas' own corner. Colours: rgb(), grey(). */
typedef uint32_t Colour;
static inline Colour rgb(int r, int g, int b) { return 0xff000000u | (uint32_t)(r & 255) << 16 | (uint32_t)(g & 255) << 8 | (uint32_t)(b & 255); }
static inline Colour grey(int level) { return rgb(level, level, level); }
void draw_box(int x, int y, int w, int h, Colour c);
void draw_line(double x0, double y0, double x1, double y1, double thick, Colour c);
void draw_circle(double x, double y, double radius, double thick, Colour c);   /* thick 0: filled */
void draw_words(int x, int y, int size, Colour c, const char *format, ...) __attribute__((format(printf, 5, 6)));
int words_width(int size, const char *text);
void letter_width(int percent);          /* for what is drawn or measured after it in this event, in the heading font (a size with 32 added): 100 as it is, 0 the narrowest */
void draw_icon(const char *icon, double x, double y, double half, Colour c);

/* ---- drawing: in a Paint event ---- */
int draw_picture(const char *name, double x, double y, double w, double h, int cut);   /* cut: fill the place; 0: it is still on its way */
void draw_tone(int tone);                                 /* pictures after this: 0 as they are, 1 grey, 2 grey and turned round */
int draw_text_block(int x, int y, int w, int most_lines, int size, Colour c, const char *text);   /* several lines; says how high it was */
int text_block_height(int w, int most_lines, int size, const char *text);

/* ---- a call: the phone's own call screen, over the lock too, with the ring, the status bar, the pull-down panel and Recents.
 * set_text() who it is, set_sub() a line under it, set_picture() a face; ->value is what it is now, ->checked 1 while the microphone is off.
 * Say what your side knows: call1->value = CALL_INCOMING. When the user answers or hangs up, value has changed and Changed comes. ---- */
enum { CALL_NONE, CALL_INCOMING, CALL_CALLING, CALL_RINGING, CALL_ACTIVE, CALL_HELD };
/* ---- a media activity: what your app plays, on the lock screen, the start screen, in the pull-down panel and on headphones.
 * set_text() its title, set_sub() its artist, set_picture() its cover; ->checked 1 while it plays, ->max and ->value its seconds.
 * With sound_play() it follows that sound by itself. ---- */
void set_buttons(Control *activity, const char *which);   /* a call: "mute hold keypad". An activity: only what your app has: "previous play next seek like shuffle repeat lyrics artist album keep dislike", or "" */
void set_mark(Control *activity, const char *button, int on);   /* a lit heart, shuffle; repeat 0, 1 all, 2 one */
int mark_of(Control *activity, const char *button);
void set_album(Control *activity, const char *format, ...) __attribute__((format(printf, 2, 3)));
void set_words(Control *activity, const char *lyrics);    /* LRC, "[00:12.5] a line", or just lines; needs "lyrics" among the buttons */

/* ---- the world outside. An answer comes later, by itself: void got(int ok, const char *text) { ... } ---- */
typedef void (*Answer)(int ok, const char *text);
void fetch(const char *url, Answer done);
void fetch_with(const char *method, const char *url, const char *headers, const char *body, Answer done);   /* headers: one on a line, or NULL */
void download(const char *url, const char *file, Answer done);
void fetch_timeout(double seconds);                       /* for the next fetch: how long it may take at most */
int fetch_status(void);                                   /* 200, 404... in an answer */
const char *fetch_header(const char *name);               /* in an answer: "content-type", what the server said about it, or NULL. "": all of it, one on a line */
const void *fetch_piece(int *bytes);                      /* in an answer: what came, when it is not text */
/* The same, but every piece as soon as it is there. more: 2 the server answers now, fetch_status() and fetch_header() know what,
 * 1 the next piece of it is text, 0 that was all, and text is "" or what went wrong. fetch_timeout() counts until the answer begins. */
void fetch_stream(const char *method, const char *url, const char *headers, const char *body, void (*part)(int more, const char *text));
int fetch_number(void);                                   /* which one was started last */
void fetch_stop(int number);                              /* it ends with "stopped" */
void run_command(const char *command, Answer done);       /* the text is what it printed */

/* A program or a connection that stays: heard() gets each line or message. */
typedef struct Link Link;
Link *start_program(const char *command, void (*heard)(Link *l, const char *line), void (*ended)(Link *l));
Link *start_python(const char *file, void (*heard)(Link *l, const char *line), void (*ended)(Link *l));   /* from the project's files folder */
Link *open_socket(const char *url, const char *headers, void (*heard)(Link *l, const char *message), void (*ended)(Link *l));   /* wss://... */
void send_line(Link *l, const char *format, ...) __attribute__((format(printf, 2, 3)));
void close_link(Link *l);
int link_open(Link *l);

/* ---- texts. What these give is good until your function is done: strdup() it to keep it ---- */
const char *format_text(const char *format, ...) __attribute__((format(printf, 1, 2)));
const char *url_text(const char *s);                      /* safe inside an address */
const char *json_text(const char *json, const char *path);     /* json_text(t, "songs.0.name"); a dot inside a name is written \\. */
double json_number(const char *json, const char *path);
int json_count(const char *json, const char *path);
const char *json_key(const char *json, const char *path, int i);      /* the i-th name in a { }, */
const char *json_value(const char *json, const char *path, int i);    /* and what it holds; also for a [ ] */
const char *json_quoted(const char *s);                   /* with its quotes, to put into JSON */

/* ---- what is kept ---- */
void save_value(const char *key, const char *format, ...) __attribute__((format(printf, 2, 3)));
const char *saved_value(const char *key, const char *otherwise);
const char *app_file(const char *name);                   /* what came with the app: the project's files folder */
const char *data_file(const char *name);                  /* the app's own place */
const char *read_file(const char *path);
int write_file(const char *path, const char *text);

/* ---- where the phone is. About once a second, once the user has said yes to GPS ---- */
typedef struct { double lat, lon, height, accuracy, speed, course; int sure, satellites, refused; } Place;   /* metres, metres a second, degrees (-1: not known). sure 0: no position yet */
void gps_start(void (*moved)(const Place *p));
void gps_stop(void);
double metres_between(double lat1, double lon1, double lat2, double lon2);

/* ---- while the app is not on the screen. Tick "Goes on in the background" when you put it on the phone ---- */
int app_visible(void);
void notify(const char *title, const char *format, ...) __attribute__((format(printf, 2, 3)));   /* a newer one with the same title takes its place */
void on_notification(void (*opened)(const char *title));  /* it was tapped: your app is on the screen now */

/* ---- sound: a file or an address, of any sort ---- */
void sound_play(const char *what);
void sound_pause(void); void sound_resume(void); void sound_stop(void);
void sound_seek(double seconds); void sound_volume(int percent);
int sound_playing(void); double sound_at(void); double sound_length(void);
int sound_level(void);                                    /* how loud it is right now, 0 to 100 */
void on_sound_end(void (*ended)(int ok));
#endif
