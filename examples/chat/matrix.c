#include "matrix.h"
#include <time.h>
#include "form2.h"
#include "form3.h"
Room room[200]; int room_count, room_open = -1;
static char at[200], token[600], me[200], since[400]; static int on, number, turn; static void (*signed_in)(int, const char *);

static const char *headers(void) { return format_text("Authorization: Bearer %s\nContent-Type: application/json", token); }

static Room *room_of(const char *id)
{
    for (int i = 0; i < room_count; i++) if (!strcmp(room[i].id, id)) return &room[i];
    if (room_count >= 200) return &room[199];
    Room *r = &room[room_count++]; snprintf(r->id, sizeof r->id, "%s", id); snprintf(r->name, sizeof r->name, "%s", id); return r;
}

static void event_came(Room *r, const char *e)
{
    const char *type = json_text(e, "type"), *who = json_text(e, "sender");
    if (!strcmp(type, "m.room.name")) snprintf(r->name, sizeof r->name, "%s", json_text(e, "content.name"));
    if (strcmp(type, "m.room.message") || !*json_text(e, "content.body")) return;
    Message *m = realloc(r->m, (size_t)(r->count + 1) * sizeof *m); if (!m) return;
    r->m = m; m[r->count++] = (Message){strdup(who), strdup(json_text(e, "content.body")), !strcmp(who, me)};
    if (r != &room[room_open < 0 ? 0 : room_open] || room_open < 0) r->unread++;
    if (*since && strcmp(who, me) && (!app_visible() || room_open < 0 || r != &room[room_open])) notify(r->name, "%s", m[r->count - 1].text);   /* new, and not in front of you */
}

/* Asks for what is new; the server waits with its answer until there is something, up to 30 seconds. */
static void more(int ok, const char *t);
static void ask_more(void) { if (on) fetch_with(NULL, format_text("%s/_matrix/client/v3/sync?timeout=30000%s%s", at, *since ? "&since=" : "", url_text(since)), headers(), NULL, more); }
static void wait_done(int ok, const char *t) { if (atoi(t) == turn) ask_more(); }

static void more(int ok, const char *t)
{
    if (!on) return;
    if (!ok) { if (fetch_status() == 401) { matrix_leave(); toast("signed out by the server"); return; } run_command(format_text("sleep 5; echo %d", turn), wait_done); return; }
    /* rooms.join is an object: its keys are the rooms */
    const char *join = json_text(t, "rooms.join");
    for (int i = 0, n = json_count(join, ""); i < n; i++) {
        const char *id = json_key(join, "", i), *body = json_value(join, "", i); Room *r = room_of(id);
        for (int k = 0, m = json_count(body, "state.events"); k < m; k++) event_came(r, json_text(body, format_text("state.events.%d", k)));
        for (int k = 0, m = json_count(body, "timeline.events"); k < m; k++) event_came(r, json_text(body, format_text("timeline.events.%d", k)));
        if (!strcmp(r->name, r->id) && *json_text(body, "summary.m\\.heroes.0")) snprintf(r->name, sizeof r->name, "%s", json_text(body, "summary.m\\.heroes.0"));
    }
    snprintf(since, sizeof since, "%s", json_text(t, "next_batch"));
    set_count(form2_rooms, room_count); if (room_open >= 0) set_count(form3_talk, room[room_open].count);
    ask_more();
}

static void answer(int ok, const char *t)
{
    if (!ok) { signed_in(0, *json_text(t, "error") ? json_text(t, "error") : "no answer from that server"); return; }
    snprintf(token, sizeof token, "%s", json_text(t, "access_token")); snprintf(me, sizeof me, "%s", json_text(t, "user_id"));
    save_value("server", "%s", at); save_value("token", "%s", token); save_value("me", "%s", me);
    on = 1; turn++; signed_in(1, ""); ask_more();
}

void matrix_sign_in(const char *server, const char *user, const char *password, void (*done)(int ok, const char *why))
{
    signed_in = done; snprintf(at, sizeof at, "%s%s", strstr(server, "://") ? "" : "https://", server);
    fetch_with("POST", format_text("%s/_matrix/client/v3/login", at), "Content-Type: application/json",
               format_text("{\"type\":\"m.login.password\",\"identifier\":{\"type\":\"m.id.user\",\"user\":%s},\"password\":%s}", json_quoted(user), json_quoted(password)), answer);
}

int matrix_room(const char *name) { for (int i = 0; i < room_count; i++) if (!strcmp(room[i].name, name)) return i; return -1; }

int matrix_go_on(void)
{
    snprintf(at, sizeof at, "%s", saved_value("server", "")); snprintf(token, sizeof token, "%s", saved_value("token", "")); snprintf(me, sizeof me, "%s", saved_value("me", ""));
    if (!*token) return 0;
    on = 1; turn++; ask_more(); return 1;
}

static void sent(int ok, const char *t) { if (!ok) toast("it was not sent"); }
void matrix_say(int i, const char *text)
{
    fetch_with("PUT", format_text("%s/_matrix/client/v3/rooms/%s/send/m.room.message/o2-%ld-%d", at, url_text(room[i].id), (long)time(NULL), number++), headers(),
               format_text("{\"msgtype\":\"m.text\",\"body\":%s}", json_quoted(text)), sent);
}

void matrix_leave(void)
{
    if (on) fetch_with("POST", format_text("%s/_matrix/client/v3/logout", at), headers(), "{}", NULL);
    on = 0; *token = *since = 0; save_value("token", "%s", "");
    for (int i = 0; i < room_count; i++) { for (int k = 0; k < room[i].count; k++) { free(room[i].m[k].who); free(room[i].m[k].text); } free(room[i].m); room[i] = (Room){0}; }
    room_count = 0; room_open = -1; set_count(form2_rooms, 0); set_count(form3_talk, 0);
}
