#!/bin/sh
# On the phone: builds the live screen's helper and lets it encode pictures of its own for a few seconds.
cd ~/.cache/o2rca-studio/live
for d in "" TRY; do gcc -O2 -Wall -Wno-misleading-indentation -Wno-unused-function ${d:+-D$d} live.c -o live$d -lEGL -lGLESv2 -lgbm -lm 2>&1 | grep -E "error|warning" | head -20; done
(sleep 7; echo) | timeout 9 ./liveTRY "${1:-720}" > try.out
python3 - <<P
import struct
d=open("try.out","rb").read();i=n=0;o=open("try.h264","wb")
while i+8<=len(d):
    k,w=struct.unpack_from("<II",d,i);i+=8
    if w==0: print(d[i:i+k].decode())
    else: n+=1;o.write(d[i:i+k])
    i+=k
print("pieces",n,"bytes",len(d))
P
