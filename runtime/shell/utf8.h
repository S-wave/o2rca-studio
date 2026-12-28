#ifndef O2_UTF8_H
#define O2_UTF8_H
static unsigned utf8_next(const char **s){const unsigned char*p=(const unsigned char*)*s;unsigned c=*p++;if(c<128){*s=(const char*)p;return c;}unsigned n=c>=0xf0?3:c>=0xe0?2:c>=0xc0?1:0;c&=n==3?7:n==2?15:n==1?31:127;for(unsigned i=0;i<n;i++){if((*p&192)!=128){*s=(const char*)p;return 0xfffd;}c=(c<<6)|(*p++&63);}*s=(const char*)p;return c;}
static void utf8_encode(unsigned c,char out[5]){int n=0;if(c<128)out[n++]=(char)c;else if(c<2048){out[n++]=(char)(192|(c>>6));out[n++]=(char)(128|(c&63));}else if(c<65536){out[n++]=(char)(224|(c>>12));out[n++]=(char)(128|((c>>6)&63));out[n++]=(char)(128|(c&63));}else{out[n++]=(char)(240|(c>>18));out[n++]=(char)(128|((c>>12)&63));out[n++]=(char)(128|((c>>6)&63));out[n++]=(char)(128|(c&63));}out[n]=0;}
static size_t utf8_length(const char*s){size_t n=0;while(*s){utf8_next(&s);n++;}return n;}
static void utf8_erase(char*s){size_t n=strlen(s);if(!n)return;do{n--;}while(n&&((unsigned char)s[n]&192)==128);s[n]=0;}
#endif
