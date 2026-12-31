#ifndef O2RCA_TYPEFACE_H
#define O2RCA_TYPEFACE_H
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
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
/* The width of the header face is variable. Its letters are straight bars and round corners, so a letter gets narrower by
 * shortening only its bars: strokes, corners and height stay as they were drawn. The bars are found in the letters' own
 * picture, as runs of columns that are all the same. Every letter keeps about a stroke's width of them, whatever is asked
 * for, or an l, an i and a t are the same post. v, x and 0 have slopes: a narrower one is drawn anew (tf_stroke).
 * tf_width: how much of the bars is left, 1 all of it. */
#define TF_BARS 3
static struct{short at,run;}tf_bar[128][TF_BARS];static short tf_bars[128],tf_keeps[128];static char tf_slope[128];   /* by place in the face; tf_bars: all of them together, tf_keeps: at least this much stays */
static double tf_width=1;
static inline int tf_flex(void){
 static int ready;if(ready)return ready>0;Typeface*t=tf_load(1);if(!t||!tf_pixels(t,1)){ready=-1;return 0;}ready=1;
 for(unsigned i=0;i<t->h.count&&i<128;i++){TypefaceGlyph*g=&t->glyphs[i];int from=-1,n=0,c=g->code|(g->code>='A'?32:0);
  for(int x=1;x<=g->w;x++){int same=x<g->w;for(int y=0;same&&y<g->h;y++){const unsigned char*q=t->pixels+((size_t)(g->y+y)*t->h.width+(size_t)(g->x+x));if(abs(q[0]-q[-1])>6)same=0;}
   if(same){if(from<0)from=x-1;continue;}
   if(from>=0&&x-from>=(int)t->h.line_height/6&&n<TF_BARS){tf_bar[i][n].at=(short)from;tf_bar[i][n++].run=(short)(x-from);tf_bars[i]=(short)(tf_bars[i]+x-from);}from=-1;}
  if((c=='v'||c=='x'||g->code=='0')&&g->w>(int)t->h.line_height){tf_slope[i]=1;tf_bars[i]=(short)(g->w*(c=='0'?.673:.61));}
  tf_keeps[i]=(short)(t->h.line_height/(n>1?6:8));if(tf_keeps[i]>tf_bars[i])tf_keeps[i]=tf_bars[i];}
 return 1;
}
static inline double tf_less(unsigned face_role,int idx){   /* how much narrower this letter is; figures give less, or a 7 looks like a 1 */
 if(tf_width>=1||face_role!=1||idx>=128||!tf_flex())return 0;int c=typefaces[1].glyphs[idx].code;double less=tf_bars[idx]*(1-tf_width)*(c>='0'&&c<='9'?.82:1),most=tf_bars[idx]-tf_keeps[idx];return less<most?less:most;
}
/* The strokes of a narrower v, x or 0: the points of the line in the middle of each, in the face's own dots from the
 * letter's upper left corner. Gives how many (0: there is no such stroke). TF_STROKE is how thick the line is. */
#define TF_STROKE 25
static inline int tf_corner(float*q,int n,double ax,double ay,double x,double y,double bx,double by,double r){   /* a round corner at x,y on the way from a to b */
 double la=hypot(ax-x,ay-y),lb=hypot(bx-x,by-y);if(r>la*.48)r=la*.48;if(r>lb*.48)r=lb*.48;
 for(int i=0;i<=6;i++){double k=i/6.,a=(1-k)*(1-k)*r/la,b=k*k*r/lb;q[2*n]=(float)(x+(ax-x)*a+(bx-x)*b);q[2*n+++1]=(float)(y+(ay-y)*a+(by-y)*b);}return n;
}
static inline int tf_stroke(int code,double less,int part,float*q,int*closed){
 double l=11,r=288-less,m=(l+r)/2,h=TF_STROKE/2.;int n=0;*closed=0;
 if(code=='v'||code=='V'){if(part)return 0;double y=65-.05*less,low=113.5+14*.5*sin(atan2(50,m-l-h));
  q[0]=(float)(l+h);q[1]=2;n=tf_corner(q,1,l+h,2,l+h,y,m,low,20);n=tf_corner(q,n,l+h,y,m,low,r-h,y,14);n=tf_corner(q,n,m,low,r-h,y,r-h,2,20);q[2*n]=(float)(r-h);q[2*n+1]=2;return n+1;}
 if(code=='x'||code=='X'){if(part>1)return 0;double a=(m-l)*.467,y0=part?115.5:14.5,y1=part?14.5:115.5;
  q[0]=(float)l;q[1]=(float)y0;n=tf_corner(q,1,l,y0,l+a,y0,r-a,y1,14);n=tf_corner(q,n,l+a,y0,r-a,y1,r,y1,14);q[2*n]=(float)r;q[2*n+1]=(float)y1;return n+1;}
 if(part>1)return 0;if(part){q[0]=(float)(l+h+13);q[1]=108;q[2]=(float)(r-h-13);q[3]=22;return 2;}
 *closed=1;for(int c=0;c<4;c++)for(int i=0;i<6;i++){double a=(c*90+i*18-90)*3.14159265/180,x=c<2?r-h-25:l+h+25,y=c==1||c==2?115.5-25:14.5+25;q[2*n]=(float)(x+25*cos(a));q[2*n+++1]=(float)(y+25*sin(a));}return n;
}
static inline double tf_gap(unsigned role,unsigned cp,unsigned sz){return cp==' '&&role==1&&tf_width<1?(1-tf_width)*2.4*sz:0;}   /* narrow words need a clearer space */
#endif
