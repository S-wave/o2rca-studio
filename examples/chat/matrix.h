/* The connection, and what came over it. */
#pragma once
#include "o2app.h"
typedef struct { char *who, *text; int mine; } Message;
typedef struct { char id[200], name[160]; Message *m; int count, unread; } Room;
extern Room room[200]; extern int room_count, room_open;
void matrix_sign_in(const char *server, const char *user, const char *password, void (*done)(int ok, const char *why));
int matrix_room(const char *name);   /* -1: none is called that */
int matrix_go_on(void);              /* with the sign-in from last time; 0: there is none */
void matrix_say(int room, const char *text);
void matrix_leave(void);
