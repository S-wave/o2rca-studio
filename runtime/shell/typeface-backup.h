/* Letters the built-in faces lack, drawn when first needed from the fonts on the phone:
 * Noto Sans, backup.ttf (Chinese and Japanese) and backup-ko.otf (Korean), then every other Noto.
 * They live in typefaces[2] with the body face's measures, so they sit on the same line.
 * No shaping: Arabic and Indic letters appear one by one, not joined. */
#if defined(__has_include)
#if __has_include(<ft2build.h>)
#define TF_BACKUP 1
#endif
#endif
#define TF_SKIP -2            /* takes no room and draws nothing */
#define TF_ROOM 2048          /* the atlas is this wide and high: some 900 letters */
#define TF_BACKUP_EM 64
static int tf_backup_over;    /* the atlas started over */
static unsigned tf_backup_new;/* grows with every letter: the texture is stale */
static int tf_silent(unsigned c){return (c>=0xfe00&&c<=0xfe0f)||(c>=0x200b&&c<=0x200f)||(c>=0x202a&&c<=0x202e)||(c>=0x2060&&c<=0x206f)||c==0xfeff||c==0xad||c>=0xe0000;}
#ifdef TF_BACKUP
#include <ft2build.h>
#include FT_FREETYPE_H
#include <dirent.h>
#include <time.h>
#include <unistd.h>
#ifndef TF_BACKUP_DIR
#define TF_BACKUP_DIR "/usr/share/fonts/noto"
#endif
static struct{FT_Library lib;char*path[400];FT_Face face[400];signed char bad[400];int n,ready;struct{unsigned cp;int at;}seen[8192];int nseen,x,y,row,full;}tf_bk;
static int tf_bk_order(const void*a,const void*b){return strcmp(*(char*const*)a,*(char*const*)b);}
static void tf_bk_add(const char*p){if(tf_bk.n<400&&!access(p,R_OK)&&(tf_bk.path[tf_bk.n]=strdup(p)))tf_bk.n++;}
static void tf_bk_start(void){
 tf_bk.ready=-1;Typeface*body=tf_load(0),*t=&typefaces[2];if(!body||FT_Init_FreeType(&tf_bk.lib))return;
 t->pixels=calloc(TF_ROOM,TF_ROOM);if(!t->pixels)return;t->h=body->h;t->h.line_height=(body->h.line_height*TF_BACKUP_EM+body->h.em/2)/body->h.em;t->h.baseline=(body->h.baseline*TF_BACKUP_EM+body->h.em/2)/body->h.em;t->h.em=TF_BACKUP_EM;t->h.width=t->h.height=TF_ROOM;t->h.count=0;t->loaded=1;
 const char*base=getenv("O2RCA_FONTDIR");char p[400];if(!base)base="/usr/local/share/o2rca";tf_bk_add(TF_BACKUP_DIR "/NotoSans-Regular.ttf");
 /* the same font on a PC: Fedora, Debian and Ubuntu */
 tf_bk_add("/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf");tf_bk_add("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf");
 snprintf(p,sizeof p,"%s/backup.ttf",base);tf_bk_add(p);snprintf(p,sizeof p,"%s/backup-ko.otf",base);tf_bk_add(p);
 int from=tf_bk.n;DIR*d=opendir(TF_BACKUP_DIR);struct dirent*e;
 while(d&&(e=readdir(d))){size_t n=strlen(e->d_name);if(n>12&&!strncmp(e->d_name,"NotoSans",8)&&!strcmp(e->d_name+n-12,"-Regular.ttf")&&strcmp(e->d_name,"NotoSans-Regular.ttf")){snprintf(p,sizeof p,"%s/%s",TF_BACKUP_DIR,e->d_name);tf_bk_add(p);}}
 if(d)closedir(d);qsort(tf_bk.path+from,(size_t)(tf_bk.n-from),sizeof*tf_bk.path,tf_bk_order);tf_bk.ready=1;
}
static int tf_bk_draw(FT_Face f,unsigned cp,unsigned index){
 Typeface*t=&typefaces[2];if(t->h.count>=sizeof t->glyphs/sizeof*t->glyphs){tf_bk.full=1;return -1;}
 if(FT_Load_Glyph(f,index,FT_LOAD_RENDER|FT_LOAD_NO_HINTING))return -1;
 FT_GlyphSlot s=f->glyph;int w=(int)s->bitmap.width,h=(int)s->bitmap.rows;if(s->bitmap.pixel_mode!=FT_PIXEL_MODE_GRAY&&w&&h)return -1;
 int cw=w?w:1,ch=h?h:1;if(cw>TF_ROOM-8||ch>TF_ROOM-8)return -1;
 if(tf_bk.x+cw+4>TF_ROOM){tf_bk.x=0;tf_bk.y+=tf_bk.row;tf_bk.row=0;}if(tf_bk.y+ch+4>TF_ROOM){tf_bk.full=1;return -1;}
 for(int y=0;y<h;y++)memcpy(t->pixels+(size_t)(tf_bk.y+2+y)*TF_ROOM+tf_bk.x+2,s->bitmap.buffer+y*s->bitmap.pitch,(size_t)w);
 t->glyphs[t->h.count]=(TypefaceGlyph){(int)cp,tf_bk.x+2,tf_bk.y+2,cw,ch,s->bitmap_left,(int)t->h.baseline-s->bitmap_top,(int)s->advance.x};
 tf_bk.x+=cw+4;if(ch+4>tf_bk.row)tf_bk.row=ch+4;tf_backup_new++;return (int)t->h.count++;
}
/* Its place in typefaces[2], TF_SKIP, or -1 when no font on the phone has it. */
static int tf_backup(unsigned cp){
 if(tf_silent(cp))return TF_SKIP;if(cp<0x80)return -1;if(!tf_bk.ready)tf_bk_start();if(tf_bk.ready<0)return -1;
 unsigned k=cp*2654435761u>>19;while(tf_bk.seen[k].cp){if(tf_bk.seen[k].cp==cp)return tf_bk.seen[k].at;k=(k+1)&8191;}
 int at=-1;for(int i=0;i<tf_bk.n&&at<0;i++){if(tf_bk.bad[i])continue;
  if(!tf_bk.face[i]&&(FT_New_Face(tf_bk.lib,tf_bk.path[i],0,&tf_bk.face[i])||FT_Set_Pixel_Sizes(tf_bk.face[i],0,typefaces[2].h.em))){tf_bk.bad[i]=1;continue;}
  unsigned g=FT_Get_Char_Index(tf_bk.face[i],cp);if(g){at=tf_bk_draw(tf_bk.face[i],cp,g);break;}}
 if(at<0&&tf_bk.full)return -1;   /* there is room again after this frame */
 if(tf_bk.nseen<8000){tf_bk.seen[k].cp=cp;tf_bk.seen[k].at=at;tf_bk.nseen++;}return at;
}
/* Between two frames: when the atlas is full it starts over. 1: draw again. */
static int tf_backup_tidy(void){
 static time_t last;time_t now=time(NULL);if(!tf_bk.full||now==last)return 0;last=now;
 memset(tf_bk.seen,0,sizeof tf_bk.seen);tf_bk.nseen=tf_bk.x=tf_bk.y=tf_bk.row=tf_bk.full=0;typefaces[2].h.count=0;memset(typefaces[2].pixels,0,(size_t)TF_ROOM*TF_ROOM);tf_backup_new++;tf_backup_over=1;return 1;
}
#else
static int tf_backup_tidy(void){return 0;}
static int tf_backup(unsigned cp){return tf_silent(cp)?TF_SKIP:-1;}
#endif
