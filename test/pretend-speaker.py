"""In place of the loudspeaker: takes sound as fast as it would be heard."""
import sys, time
t, n = time.time(), 0
while b := sys.stdin.buffer.read1(9600):
    n += len(b)
    time.sleep(max(0, t + n / 192000 - time.time()))
