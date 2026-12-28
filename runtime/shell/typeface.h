#ifndef O2RCA_TYPEFACE_H
#define O2RCA_TYPEFACE_H
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define TF_MAGIC 0x32585446u
#define TF_HEADER(s) (32u+(s))
typedef struct {uint32_t magic,width,height,count,line_height,baseline,em,reserved;} TypefaceHeader;
typedef struct {int32_t code,x,y,w,h,left,top,advance;} TypefaceGlyph;
typedef struct {TypefaceHeader h;TypefaceGlyph glyphs[1200];unsigned char*pixels;int loaded;} Typeface;
static Typeface typefaces[3];   /* body, header, and the letters of the backup fonts */
static inline Typeface*tf_load(unsigned role){if(role>1)role=0;Typeface*t=&typefaces[role];if(t->loaded)return t->loaded>0?t:NULL;t->loaded=-1;char path[300];const char*base=getenv("O2RCA_FONTDIR");snprintf(path,sizeof(path),"%s/type-%s.meta",base?base:"/usr/local/share/o2rca",role?"header":"body");FILE*f=fopen(path,"rb");if(!f)return NULL;int ok=fread(&t->h,1,sizeof(t->h),f)==sizeof(t->h)&&t->h.magic==TF_MAGIC&&t->h.width<=4096&&t->h.width>0&&t->h.height<=4096&&t->h.height>0&&t->h.count<=512&&t->h.count>0&&t->h.line_height>0&&t->h.line_height<2048;if(ok)ok=fread(t->glyphs,sizeof(TypefaceGlyph),t->h.count,f)==t->h.count;fclose(f);if(!ok)return NULL;for(unsigned i=0;i<t->h.count;i++){TypefaceGlyph*g=&t->glyphs[i];if(g->x<0||g->y<0||g->w<=0||g->h<=0||(uint32_t)(g->x+g->w)>t->h.width||(uint32_t)(g->y+g->h)>t->h.height)return NULL;}t->loaded=1;return t;}
static inline int tf_index(Typeface*t,unsigned cp){if(!t)return -1;for(unsigned i=0;i<t->h.count;i++)if((unsigned)t->glyphs[i].code==cp)return (int)i;return -1;}
static inline unsigned tf_role(unsigned scale){return scale>=34&&scale<=58;}
static inline unsigned tf_scale(unsigned s){if(tf_role(s))s-=32;if(s<2)s=2;if(s>26)s=26;return s;}
static inline int tf_pixels(Typeface*t,unsigned role){if(t->pixels)return 1;const char*base=getenv("O2RCA_FONTDIR");char path[300];snprintf(path,sizeof(path),"%s/type-%s.alpha",base?base:"/usr/local/share/o2rca",role?"header":"body");FILE*f=fopen(path,"rb");if(!f)return 0;size_t n=(size_t)t->h.width*t->h.height;t->pixels=malloc(n);int ok=t->pixels&&fread(t->pixels,1,n,f)==n;fclose(f);if(!ok){free(t->pixels);t->pixels=NULL;}return ok;}
#endif
