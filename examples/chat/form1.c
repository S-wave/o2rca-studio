#include "form1.h"
#include "form2.h"
#include "form3.h"
#include "matrix.h"

static void opened(const char *title)   /* a notification was tapped: to that room */
{
    int i = matrix_room(title); if (i < 0 || i == room_open) return;
    if (room_open >= 0) close_form();
    room_open = i; room[i].unread = 0; show_form(form3);
}

static int tried;
void form1_load(Form *form) { on_notification(opened); if (!tried++ && matrix_go_on()) show_form(form2); }

static void done(int ok, const char *why)
{
    busy->visible = 0; enter->enabled = 1; set_text(secret, "%s", "");
    if (ok) show_form(form2); else message_box("%s", why);
}

void enter_click(Control *sender)
{
    if (!*server->text || !*who->text || !*secret->text) { toast("fill in all three"); return; }
    busy->visible = 1; enter->enabled = 0; matrix_sign_in(server->text, who->text, secret->text, done);
}
