#ifndef O2_EMOJI_H
#define O2_EMOJI_H
/* Every emoji there is, in the shell's one ink. The table says which glyph of which font draws it:
 * emoji-line.ttf (OpenMoji) for nearly all, emoji-mark.ttf (Noto Emoji) for flags and for what differs
 * by colour alone. Many are several characters: here each is one, to draw, to walk over and to delete. */
#include "utf8.h"
#include "emoji-table.h"
#define EMOJI_BYTES 56      /* no single emoji is longer; skin tones, which look alike here, count too */
static int emoji_soft(unsigned c){return c==0xfe0f||(c>=0x1f3fb&&c<=0x1f3ff);}
static unsigned emoji_plain(const char*s,unsigned*out){unsigned n=0;while(*s&&n<EMOJI_LONGEST){unsigned c=utf8_next(&s);if(!n||!emoji_soft(c))out[n++]=c;}return n;}
static short emoji_slot[8192];   /* 1 + the place in the table */
static unsigned emoji_hash(const unsigned*c,unsigned n){unsigned h=2166136261u;for(unsigned i=0;i<n;i++)h=(h^c[i])*16777619u;return (h^h>>15)&8191;}
static int emoji_find(const unsigned*c,unsigned n){
 static int ready;unsigned have[EMOJI_LONGEST];if(!ready){ready=1;for(int i=0;i<EMOJI_ALL;i++){unsigned k=emoji_plain(emojis[i].s,have),h=emoji_hash(have,k);while(emoji_slot[h])h=(h+1)&8191;emoji_slot[h]=(short)(i+1);}}
 for(unsigned h=emoji_hash(c,n);emoji_slot[h];h=(h+1)&8191){int i=emoji_slot[h]-1;if(emoji_plain(emojis[i].s,have)==n&&!memcmp(have,c,n*sizeof*c))return i;}return -1;
}
/* The emoji that begins here, the longest there is, and where it ends; -1: none. */
static int emoji_match(const char*at,const char**end){
 const unsigned char*b=(const unsigned char*)at;unsigned c,was=0,seq[EMOJI_LONGEST],n=0,best_n=0;int best=-1;
 if(*b<0x80){if(!(*b=='#'||*b=='*'||(*b>='0'&&*b<='9')))return -1;const char*k=at+1;if(!strncmp(k,"\357\270\217",3))k+=3;if(strncmp(k,"\342\203\243",3))return -1;}   /* a keycap */
 else if(*b<0xe2){if(strncmp(at,"\302\251\357\270\217",5)&&strncmp(at,"\302\256\357\270\217",5))return -1;}
 const char*s=at;while(*s&&s-at<EMOJI_BYTES-4){
  c=utf8_next(&s);if(n&&emoji_soft(c)){if(best>=0&&best_n==n)*end=s;continue;}
  if(n==EMOJI_LONGEST||(n&&c!=0x200d&&was!=0x200d&&c!=0x20e3&&!(c>=0xe0020&&c<=0xe007f)&&!(n==1&&c>=0x1f1e6&&c<=0x1f1ff&&was>=0x1f1e6&&was<=0x1f1ff)))break;
  seq[n++]=was=c;int i=emoji_find(seq,n);if(i>=0){best=i;best_n=n;*end=s;}}
 return best;
}
/* ---- drawing: a sheet of the ones seen lately, each made by FreeType when first needed ---- */
#define EM_CELL 144
#ifndef EM_BOLD
#define EM_BOLD 90          /* the thin lines a little stronger, to stand beside letters; 64 is a dot */
#endif
#define EM_COLS 14
#define EM_ROOM 2048
#define EM_CELLS (EM_COLS*EM_COLS)
static struct{int emoji;unsigned used;unsigned char*px;}em_cell[EM_CELLS];   /* emoji: 1 + its place; px: not on the graphics chip yet */
static short em_at[EMOJI_ALL];static unsigned em_clock;static int em_new;
#if defined(__has_include)
#if __has_include(<ft2build.h>)
#define EM_FREETYPE 1
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_OUTLINE_H
#endif
#endif
#ifdef EM_FREETYPE
static int em_draw(int e,unsigned char*out){
 static FT_Library lib;static FT_Face face[2];static int tried;static const char*const file[]={"line","mark"};static const int size[]={143,119};
 if(!tried){tried=1;const char*d=getenv("O2RCA_FONTDIR");if(!FT_Init_FreeType(&lib))for(int i=0;i<2;i++){char p[300];snprintf(p,sizeof p,"%s/emoji-%s.ttf",d?d:"/usr/local/share/o2rca",file[i]);if(FT_New_Face(lib,p,0,&face[i]))face[i]=NULL;}}
 int k=emojis[e].font,most=EM_CELL-6;FT_Face f=face[k];if(!f)return 0;FT_GlyphSlot g=f->glyph;
 for(int px=size[k],go=0;;go++){if(FT_Set_Pixel_Sizes(f,0,(unsigned)px)||FT_Load_Glyph(f,emojis[e].glyph,FT_LOAD_NO_HINTING|FT_LOAD_NO_BITMAP))return 0;
  if(!k&&g->format==FT_GLYPH_FORMAT_OUTLINE)FT_Outline_Embolden(&g->outline,EM_BOLD);
  if(FT_Render_Glyph(g,FT_RENDER_MODE_NORMAL))return 0;int w=(int)g->bitmap.width,h=(int)g->bitmap.rows,big=w>h?w:h;if(big<=most||go>2)break;px=px*most/big-go;}
 int w=(int)g->bitmap.width,h=(int)g->bitmap.rows;if(w>EM_CELL)w=EM_CELL;if(h>EM_CELL)h=EM_CELL;if(g->bitmap.pixel_mode!=FT_PIXEL_MODE_GRAY)return 0;
 for(int y=0;y<h;y++)memcpy(out+((EM_CELL-h)/2+y)*EM_CELL+(EM_CELL-w)/2,g->bitmap.buffer+y*g->bitmap.pitch,(size_t)w);return 1;
}
#else
static int em_draw(int e,unsigned char*out){(void)e;(void)out;return 0;}
#endif
/* Its cell. The one unseen the longest makes room. */
static int em_want(int e){
 if(e<0||e>=EMOJI_ALL)return -1;int c=em_at[e]-1;if(c>=0&&em_cell[c].emoji==e+1){em_cell[c].used=++em_clock;return c;}
 c=0;for(int i=1;i<EM_CELLS;i++)if(em_cell[i].used<em_cell[c].used)c=i;
 unsigned char*px=calloc(EM_CELL,EM_CELL);if(!px)return -1;em_draw(e,px);if(!em_cell[c].px)em_new++;else free(em_cell[c].px);
 if(em_cell[c].emoji)em_at[em_cell[c].emoji-1]=0;em_cell[c].emoji=e+1;em_cell[c].px=px;em_cell[c].used=++em_clock;em_at[e]=(short)(c+1);return c;
}
static void em_forget(void){for(int i=0;i<EM_CELLS;i++){free(em_cell[i].px);em_cell[i].px=NULL;em_cell[i].emoji=0;em_cell[i].used=0;}memset(em_at,0,sizeof em_at);em_new=0;}
#endif
