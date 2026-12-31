/* Between the runtime and the files O²RCA Studio writes. Nothing for apps. */
typedef struct { const char *name; Control **where; Handler click, changed, tick, paint, touch, measure, pinch, hold, twice, press, release, enter, focus, leave, scrolled, end, open, shut; } O2Bind;
typedef struct { const char *name; const unsigned char *data; size_t size; } O2Picture;
void o2_pictures_are(const O2Picture *pictures);
Form *o2_form_read(const char *text, const O2Bind *binds);
int o2_run(Form *first);
