/* The phone's screen for O2RCA Studio. Runs on the phone, started by Studio over ssh, for as long as its window is open.
 * The shell hands over each picture on the panel (live-view.h there); the GPU scales it into the video chip's own
 * memory, the chip makes H.264 of it, and that goes out here. What comes in is done to the phone: touches and keys
 * through its own input devices, typing through the shell, or to a Linux app through a keyboard made for it.
 *   out: u32 how much, u32 what: 1 a piece of H.264, 0 words: "size W H", "turn Q", "front 0|1", "dark", "no why"
 *   in:  down X Y | move X Y | up | two X Y | one    0 to 65535 across the panel | key CODE 0|1 | type TEXT (one line; \n \b as such) | ping WORD
 * With TRY it draws pictures of its own instead of asking the shell. */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <drm/drm_fourcc.h>
#include <errno.h>
#include <fcntl.h>
#include <gbm.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <linux/videodev2.h>
#include <math.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static int xioctl(int fd, unsigned long r, void *a) { int e; do e = ioctl(fd, r, a); while (e < 0 && errno == EINTR); return e; }

/* ---- to the PC: never waits; while the last picture is still on its way no other is made ---- */
static uint8_t *left; static size_t left_n, left_at, left_room;
static void flush_out(void) { while (left_at < left_n) { ssize_t n = write(1, left + left_at, left_n - left_at); if (n < 0) { if (errno == EINTR) continue; if (errno != EAGAIN) exit(0); return; } left_at += (size_t)n; } left_at = left_n = 0; }
static void out(uint32_t what, const void *d, size_t n) {
	uint32_t head[2] = {(uint32_t)n, what}; if (left_n + n + 8 > left_room) { left_room = left_n + n + (1 << 20); left = realloc(left, left_room); if (!left) exit(1); }
	memcpy(left + left_n, head, 8); memcpy(left + left_n + 8, d, n); left_n += n + 8; flush_out();
}
static void say(const char *f, ...) __attribute__((format(printf, 1, 2)));
static void say(const char *f, ...) { char s[300]; va_list a; va_start(a, f); int n = vsnprintf(s, sizeof s, f, a); va_end(a); if (n >= (int)sizeof s) n = sizeof s - 1; out(0, s, (size_t)n); }
static void fail(const char *why) { say("no %s%s%s", why, errno ? ": " : "", errno ? strerror(errno) : ""); for (int i = 0; i < 50 && left_n; i++) { usleep(10000); flush_out(); } exit(1); }

/* ---- the video chip (s5p-mfc) ----
 * The order matters: both formats, its pictures queued (the header is made then), ours, its side runs; ours with the first two. */
#define N 3
static struct { int fd, w, h, cap, run, header, busy[N]; unsigned ys, cs, bpl, bpc; void *m[4]; size_t ml[4]; int in[N][2]; } enc = {.fd = -1};
static int bytes_out; static double made;
static void ctrl(unsigned id, int v) { struct v4l2_control c = {.id = id, .value = v}; xioctl(enc.fd, VIDIOC_S_CTRL, &c); }
static void give(int i) { struct v4l2_plane p[1] = {{0}}; struct v4l2_buffer b = {.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE, .memory = V4L2_MEMORY_MMAP, .index = (unsigned)i, .m.planes = p, .length = 1}; xioctl(enc.fd, VIDIOC_QBUF, &b); }
static void enc_open(int w, int h) {
	enc.fd = open("/dev/video1", O_RDWR | O_NONBLOCK | O_CLOEXEC); if (enc.fd < 0) fail("the video chip"); enc.w = w; enc.h = h;
	struct v4l2_format f = {.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE}; f.fmt.pix_mp.pixelformat = V4L2_PIX_FMT_H264; f.fmt.pix_mp.width = (unsigned)w; f.fmt.pix_mp.height = (unsigned)h; f.fmt.pix_mp.num_planes = 1; f.fmt.pix_mp.plane_fmt[0].sizeimage = 2 << 20;
	if (xioctl(enc.fd, VIDIOC_S_FMT, &f)) fail("the video chip's way out");
	f = (struct v4l2_format){.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE}; f.fmt.pix_mp.pixelformat = V4L2_PIX_FMT_NV12M; f.fmt.pix_mp.width = (unsigned)w; f.fmt.pix_mp.height = (unsigned)h; f.fmt.pix_mp.num_planes = 2;
	if (xioctl(enc.fd, VIDIOC_S_FMT, &f)) fail("the video chip's way in"); if (f.fmt.pix_mp.width != (unsigned)w || f.fmt.pix_mp.height != (unsigned)h) { errno = 0; fail("the video chip wants another size"); } struct v4l2_plane_pix_format *q = f.fmt.pix_mp.plane_fmt;
	enc.ys = q[0].sizeimage; enc.cs = q[1].sizeimage; enc.bpl = q[0].bytesperline ? q[0].bytesperline : (unsigned)w; enc.bpc = q[1].bytesperline ? q[1].bytesperline : enc.bpl;
	struct v4l2_streamparm sp = {.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE}; sp.parm.output.timeperframe.numerator = 1; sp.parm.output.timeperframe.denominator = 60; xioctl(enc.fd, VIDIOC_S_PARM, &sp);
	ctrl(V4L2_CID_MPEG_VIDEO_BITRATE, 16000000); ctrl(V4L2_CID_MPEG_VIDEO_FRAME_RC_ENABLE, 1); ctrl(V4L2_CID_MPEG_VIDEO_GOP_SIZE, 600); ctrl(V4L2_CID_MPEG_VIDEO_H264_I_PERIOD, 600);
	ctrl(V4L2_CID_MPEG_VIDEO_H264_PROFILE, V4L2_MPEG_VIDEO_H264_PROFILE_CONSTRAINED_BASELINE); ctrl(V4L2_CID_MPEG_VIDEO_H264_LEVEL, V4L2_MPEG_VIDEO_H264_LEVEL_4_2);
	ctrl(V4L2_CID_MPEG_VIDEO_HEADER_MODE, V4L2_MPEG_VIDEO_HEADER_MODE_SEPARATE);
	struct v4l2_requestbuffers rb = {.count = 4, .type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE, .memory = V4L2_MEMORY_MMAP}; if (xioctl(enc.fd, VIDIOC_REQBUFS, &rb)) fail("the video chip's memory");
	for (unsigned i = 0; i < rb.count && i < 4; i++) {
		struct v4l2_plane p[1] = {{0}}; struct v4l2_buffer b = {.type = rb.type, .memory = V4L2_MEMORY_MMAP, .index = i, .m.planes = p, .length = 1}; if (xioctl(enc.fd, VIDIOC_QUERYBUF, &b)) fail("the video chip's memory");
		enc.ml[i] = p[0].length; enc.m[i] = mmap(0, p[0].length, PROT_READ | PROT_WRITE, MAP_SHARED, enc.fd, p[0].m.mem_offset); if (enc.m[i] == MAP_FAILED) fail("the video chip's memory"); give((int)i); }
	struct v4l2_requestbuffers ro = {.count = N, .type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, .memory = V4L2_MEMORY_DMABUF}; if (xioctl(enc.fd, VIDIOC_REQBUFS, &ro) || ro.count < N) fail("the video chip's pictures");
}
static uint8_t head[256]; static size_t head_n;
static void enc_take(void) {
	for (;;) { struct v4l2_plane p[2] = {{0}}; struct v4l2_buffer b = {.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, .memory = V4L2_MEMORY_DMABUF, .m.planes = p, .length = 2}; if (xioctl(enc.fd, VIDIOC_DQBUF, &b)) break; enc.busy[b.index] = 0; }
	for (;;) { struct v4l2_plane p[1] = {{0}}; struct v4l2_buffer b = {.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE, .memory = V4L2_MEMORY_MMAP, .m.planes = p, .length = 1}; if (xioctl(enc.fd, VIDIOC_DQBUF, &b)) break;
		const uint8_t *d = (uint8_t *)enc.m[b.index] + p[0].data_offset; size_t n = p[0].bytesused - p[0].data_offset;
		if (n && !enc.header) { if (head_n + n <= sizeof head) { memcpy(head + head_n, d, n); head_n += n; } enc.header = 1; }
		else if (n) { if (head_n) { uint8_t *whole = malloc(head_n + n); if (whole) { memcpy(whole, head, head_n); memcpy(whole + head_n, d, n); out(1, whole, head_n + n); free(whole); } head_n = 0; } else out(1, d, n); bytes_out += (int)n; made = now(); }
		give((int)b.index); }
}
static void run(int type) { if (xioctl(enc.fd, VIDIOC_STREAMON, &type)) fail("starting the video chip"); }
static void enc_give(int i) {
	struct v4l2_plane p[2] = {{0}}; struct v4l2_buffer b = {.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, .memory = V4L2_MEMORY_DMABUF, .index = (unsigned)i, .m.planes = p, .length = 2};
	for (int k = 0; k < 2; k++) { p[k].bytesused = p[k].length = k ? enc.cs : enc.ys; p[k].m.fd = enc.in[i][k]; }
	if (xioctl(enc.fd, VIDIOC_QBUF, &b)) fail("a picture for the video chip"); enc.busy[i] = 1;
	if (!enc.cap) { int q = 0; for (int k = 0; k < N; k++) q += enc.busy[k]; if (q < 2) return; run(V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE); enc.cap = 1; }
	if (!enc.run) { run(V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE); enc.run = 1; }
}

/* ---- the GPU: any picture in, the video chip's kind out ---- */
static struct gbm_device *gbm; static EGLDisplay dpy; static PFNEGLCREATEIMAGEKHRPROC image_new; static PFNEGLDESTROYIMAGEKHRPROC image_end; static PFNGLEGLIMAGETARGETTEXTURE2DOESPROC image_tex;
static GLuint prog[2], fbo[N][2];
static GLuint shader(GLenum t, const char *s) { GLuint o = glCreateShader(t); glShaderSource(o, 1, &s, NULL); glCompileShader(o); GLint ok = 0; glGetShaderiv(o, GL_COMPILE_STATUS, &ok); if (!ok) { errno = 0; fail("a shader"); } return o; }
static GLuint program(const char *fs) {
	GLuint p = glCreateProgram(); glAttachShader(p, shader(GL_VERTEX_SHADER, "attribute vec2 p; varying highp vec2 t; void main() { t = vec2(0.5 - p.y * 0.5, p.x * 0.5 + 0.5); gl_Position = vec4(p, 0.0, 1.0); }")); glAttachShader(p, shader(GL_FRAGMENT_SHADER, fs)); glBindAttribLocation(p, 0, "p"); glLinkProgram(p); glUseProgram(p); glUniform1i(glGetUniformLocation(p, "s"), 0); return p;
}
static EGLImageKHR image(int fd, int w, int h, int stride, int offset, uint32_t fourcc, uint64_t mod) {
	EGLint a[24] = {EGL_WIDTH, w, EGL_HEIGHT, h, EGL_LINUX_DRM_FOURCC_EXT, (EGLint)fourcc, EGL_DMA_BUF_PLANE0_FD_EXT, fd, EGL_DMA_BUF_PLANE0_OFFSET_EXT, offset, EGL_DMA_BUF_PLANE0_PITCH_EXT, stride, EGL_NONE}; int n = 12;
	if (mod != DRM_FORMAT_MOD_INVALID && mod) { a[n++] = EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT; a[n++] = (EGLint)(mod & 0xffffffff); a[n++] = EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT; a[n++] = (EGLint)(mod >> 32); a[n] = EGL_NONE; }
	return image_new(dpy, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT, NULL, a);
}
static void gpu_open(void) {
	int d = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC); if (d < 0 || !(gbm = gbm_create_device(d))) fail("the GPU");
	PFNEGLGETPLATFORMDISPLAYEXTPROC g = (void *)eglGetProcAddress("eglGetPlatformDisplayEXT"); dpy = g ? g(EGL_PLATFORM_GBM_KHR, gbm, NULL) : EGL_NO_DISPLAY; errno = 0; if (!dpy || !eglInitialize(dpy, NULL, NULL)) fail("the GPU's EGL");
	eglBindAPI(EGL_OPENGL_ES_API); static const EGLint ca[] = {EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE}; EGLContext c = eglCreateContext(dpy, EGL_NO_CONFIG_KHR, EGL_NO_CONTEXT, ca); if (!c || !eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, c)) fail("the GPU's context");
	image_new = (void *)eglGetProcAddress("eglCreateImageKHR"); image_end = (void *)eglGetProcAddress("eglDestroyImageKHR"); image_tex = (void *)eglGetProcAddress("glEGLImageTargetTexture2DOES"); if (!image_new || !image_end || !image_tex) fail("the GPU's pictures");
	/* four samples a dot: thin letters stay whole when the picture is made smaller */
#define FS "#extension GL_OES_EGL_image_external : require\nprecision highp float;\nuniform samplerExternalOES s; uniform vec2 d; varying highp vec2 t;\nvec3 at() { return (texture2D(s, t + d).rgb + texture2D(s, t - d).rgb + texture2D(s, t + vec2(d.x, -d.y)).rgb + texture2D(s, t + vec2(-d.x, d.y)).rgb) * 0.25; }\n"
	prog[0] = program(FS "void main() { gl_FragColor = vec4(dot(at(), vec3(0.18259, 0.61423, 0.06201)) + 0.06275, 0.0, 0.0, 1.0); }");
	prog[1] = program(FS "void main() { vec3 c = at(); gl_FragColor = vec4(dot(c, vec3(-0.10064, -0.33857, 0.43922)) + 0.50196, dot(c, vec3(0.43922, -0.39894, -0.04027)) + 0.50196, 0.0, 1.0); }");
	static const GLfloat quad[] = {-1, -1, 1, -1, -1, 1, 1, 1}; glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, quad); glEnableVertexAttribArray(0);
	GLuint src; glGenTextures(1, &src); glBindTexture(GL_TEXTURE_EXTERNAL_OES, src); glTexParameteri(GL_TEXTURE_EXTERNAL_OES, GL_TEXTURE_MIN_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_EXTERNAL_OES, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
	for (int i = 0; i < N; i++) for (int k = 0; k < 2; k++) {
		unsigned pitch = k ? enc.bpc : enc.bpl, size = k ? enc.cs : enc.ys; int bw = k ? enc.w / 2 : enc.w, rows = (int)((size + pitch - 1) / pitch);
		struct gbm_bo *bo = gbm_bo_create(gbm, (unsigned)bw, (unsigned)rows, k ? GBM_FORMAT_GR88 : GBM_FORMAT_R8, GBM_BO_USE_RENDERING | GBM_BO_USE_LINEAR); if (!bo) fail("the GPU's memory"); errno = 0; if (gbm_bo_get_stride(bo) != pitch) { char w[90]; snprintf(w, sizeof w, "rows of %u, the video chip wants %u", gbm_bo_get_stride(bo), pitch); fail(w); }
		enc.in[i][k] = gbm_bo_get_fd(bo); EGLImageKHR m = image(enc.in[i][k], bw, rows, (int)pitch, 0, k ? DRM_FORMAT_GR88 : DRM_FORMAT_R8, 0); if (!m) fail("the GPU's way out");
		GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); image_tex(GL_TEXTURE_2D, m); glGenFramebuffers(1, &fbo[i][k]); glBindFramebuffer(GL_FRAMEBUFFER, fbo[i][k]); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0);
		if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) fail("the GPU cannot draw for the video chip"); glViewport(0, 0, bw, rows); glClearColor(k ? .50196f : .06275f, .50196f, 0, 1); glClear(GL_COLOR_BUFFER_BIT); }
	glFinish();
}
/* The phone's own pictures: a few buffers that take turns, known by their inode. */
typedef struct { ino_t ino; int w, h, stride, offset; uint32_t fourcc; uint64_t mod; EGLImageKHR img; unsigned used; } Pic;
static Pic pic[8], *shown; static unsigned uses;
static Pic *picture(int fd, int w, int h, int stride, int offset, uint32_t fourcc, uint64_t mod) {
	struct stat st; if (fstat(fd, &st)) return NULL; Pic *o = &pic[0];
	for (int i = 0; i < 8; i++) { Pic *p = &pic[i]; if (p->img && p->ino == st.st_ino && p->w == w && p->h == h && p->stride == stride && p->offset == offset && p->fourcc == fourcc && p->mod == mod) { p->used = ++uses; return p; } if (p->used < o->used) o = p; }
	if (o->img) image_end(dpy, o->img); if (o == shown) shown = NULL; *o = (Pic){st.st_ino, w, h, stride, offset, fourcc, mod, image(fd, w, h, stride, offset, fourcc, mod), ++uses}; if (!o->img) { errno = 0; fail("the phone's picture cannot be read by the GPU"); } return o;
}
static int count; static double spent;
static int convert(void) {   /* 0: not now */
	int i = 0; while (i < N && enc.busy[i]) i++; if (i == N || !shown || left_n > 200000) return 0; double t = now();
	image_tex(GL_TEXTURE_EXTERNAL_OES, shown->img);
	for (int k = 0; k < 2; k++) { glBindFramebuffer(GL_FRAMEBUFFER, fbo[i][k]); glViewport(0, 0, enc.w >> k, enc.h >> k); glUseProgram(prog[k]); glUniform2f(glGetUniformLocation(prog[k], "d"), .25f / (float)(enc.w >> k), .25f / (float)(enc.h >> k)); glDrawArrays(GL_TRIANGLE_STRIP, 0, 4); }
	glFinish(); enc_give(i); count++; spent += now() - t; return 1;
}

/* ---- what the PC does to the phone ---- */
static int finger = -1, keys = -1, board = -1, down, two, front = 1; static struct input_absinfo ax, ay;
static void ev(int fd, int t, int c, int v) { struct input_event e = {.type = (uint16_t)t, .code = (uint16_t)c, .value = v}; if (fd >= 0 && write(fd, &e, sizeof e) < 0) {} }
static int device(const char *name) { FILE *f = fopen("/proc/bus/input/devices", "re"); char l[400], *h; int mine = 0, n = -1; while (f && fgets(l, sizeof l, f)) { if (*l == 'N') mine = strstr(l, name) != NULL; if (*l == 'H' && mine && (h = strstr(l, "event"))) { n = atoi(h + 5); break; } } if (f) fclose(f); if (n < 0) return -1; snprintf(l, sizeof l, "/dev/input/event%d", n); return open(l, O_RDWR | O_CLOEXEC); }
static void touch_at(int slot, int x, int y) { ev(finger, EV_ABS, ABS_MT_SLOT, slot); ev(finger, EV_ABS, ABS_MT_POSITION_X, ax.minimum + (int)((long)x * (ax.maximum - ax.minimum) / 65535)); ev(finger, EV_ABS, ABS_MT_POSITION_Y, ay.minimum + (int)((long)y * (ay.maximum - ay.minimum) / 65535)); }
static void put_down(int slot, int x, int y) { static int id; ev(finger, EV_ABS, ABS_MT_SLOT, slot); ev(finger, EV_ABS, ABS_MT_TRACKING_ID, 20000 + id++ % 10000); touch_at(slot, x, y); ev(finger, EV_ABS, ABS_MT_TOUCH_MAJOR, 6); ev(finger, EV_ABS, ABS_MT_PRESSURE, 40); if (!slot) { ev(finger, EV_KEY, BTN_TOUCH, 1); ev(finger, EV_KEY, BTN_TOOL_FINGER, 1); } ev(finger, EV_SYN, 0, 0); }
static void lift(int slot) { ev(finger, EV_ABS, ABS_MT_SLOT, slot); ev(finger, EV_ABS, ABS_MT_TRACKING_ID, -1); if (!slot) { ev(finger, EV_KEY, BTN_TOUCH, 0); ev(finger, EV_KEY, BTN_TOOL_FINGER, 0); } ev(finger, EV_ABS, ABS_MT_SLOT, 0); ev(finger, EV_SYN, 0, 0); }
static void let_go(void) { if (two) lift(1); if (down) lift(0); two = down = 0; }
/* A Linux app hears a keyboard. US letters; what it has no key for is left out. */
static const char low[] = "\0\0331234567890-=\b\tqwertyuiop[]\n\0asdfghjkl;'`\0\\zxcvbnm,./\0\0\0 ", high[] = "\0\0!@#$%^&*()_+\0\0QWERTYUIOP{}\0\0ASDFGHJKL:\"~\0|ZXCVBNM<>?\0\0\0";
static void board_open(void) {
	board = open("/dev/uinput", O_WRONLY | O_NONBLOCK | O_CLOEXEC); if (board < 0) return; ioctl(board, UI_SET_EVBIT, EV_KEY); for (int k = 1; k < 120; k++) ioctl(board, UI_SET_KEYBIT, k);
	struct uinput_setup u = {.id = {.bustype = BUS_VIRTUAL}}; strcpy(u.name, "O2RCA Studio keyboard"); if (ioctl(board, UI_DEV_SETUP, &u) || ioctl(board, UI_DEV_CREATE)) { close(board); board = -1; return; } usleep(400000);   /* the app has to find it */
}
static void board_type(const char *s) {
	if (board < 0) board_open(); for (; *s; s++) { int c = *s == '\r' ? '\n' : *s == 127 ? '\b' : *s, k = 0, up = 0; for (int i = 1; i < (int)sizeof low - 1 && !k; i++) if (low[i] == c) k = i; for (int i = 1; i < (int)sizeof high - 1 && !k; i++) if (high[i] == c) k = i, up = 1; if (!k) continue;
		if (up) ev(board, EV_KEY, KEY_LEFTSHIFT, 1); ev(board, EV_KEY, k, 1); ev(board, EV_SYN, 0, 0); ev(board, EV_KEY, k, 0); if (up) ev(board, EV_KEY, KEY_LEFTSHIFT, 0); ev(board, EV_SYN, 0, 0); }
}
static int shell = -1;
static void heard(char *l) {
	int a, b;
	if (sscanf(l, "down %d %d", &a, &b) == 2) { let_go(); down = 1; put_down(0, a, b); } else if (sscanf(l, "move %d %d", &a, &b) == 2) { if (down) { touch_at(0, a, b); ev(finger, EV_SYN, 0, 0); } } else if (!strcmp(l, "up")) let_go();
	else if (sscanf(l, "two %d %d", &a, &b) == 2) { if (!down) return; if (two) { touch_at(1, a, b); ev(finger, EV_ABS, ABS_MT_SLOT, 0); ev(finger, EV_SYN, 0, 0); } else put_down(1, a, b), two = 1; } else if (!strcmp(l, "one")) { if (two) lift(1); two = 0; }
	else if (!strncmp(l, "ping", 4)) say("pong%s", l + 4);
	else if (sscanf(l, "key %d %d", &a, &b) == 2) { if (a == KEY_POWER || a == KEY_VOLUMEUP || a == KEY_VOLUMEDOWN) { ev(keys, EV_KEY, a, b); ev(keys, EV_SYN, 0, 0); } }
	else if (!strncmp(l, "type ", 5)) { for (char *c = l + 5; *c; c++) if (*c == '\\' && c[1]) { *c = c[1] == 'n' ? '\r' : c[1] == 'b' ? 127 : c[1]; memmove(c + 1, c + 2, strlen(c + 2) + 1); }
		if (!front) board_type(l + 5); else if (shell >= 0) for (const char *c = l + 5; *c;) { char m[16] = "type "; int n = (unsigned char)*c < 0x80 ? 1 : (*c & 0xe0) == 0xc0 ? 2 : (*c & 0xf0) == 0xe0 ? 3 : 4; int k = 0; while (k < n && c[k]) { m[5 + k] = c[k]; k++; } c += k; if (send(shell, m, (size_t)(5 + k), MSG_NOSIGNAL) < 0) {} } }
}
static void leave(int s) { (void)s; let_go(); _exit(0); }

static double due[3]; static int again; static double last_new;
static void fresh(void) { again = 0; last_new = now(); }
static void shell_said(void) {
	for (;;) {
		char m[400]; int fd = -1; union { struct cmsghdr h; char b[CMSG_SPACE(sizeof(int))]; } c; struct iovec v = {m, sizeof m - 1}; struct msghdr h = {.msg_iov = &v, .msg_iovlen = 1, .msg_control = c.b, .msg_controllen = sizeof c.b};
		ssize_t n = recvmsg(shell, &h, MSG_DONTWAIT | MSG_CMSG_CLOEXEC); if (n < 0 && (errno == EAGAIN || errno == EINTR)) return; if (n <= 0) { errno = 0; fail(last_new ? "the phone's shell has ended" : "the phone's shell does not know about this yet: it needs its update first"); } m[n] = 0;
		for (struct cmsghdr *q = CMSG_FIRSTHDR(&h); q; q = CMSG_NXTHDR(&h, q)) if (q->cmsg_level == SOL_SOCKET && q->cmsg_type == SCM_RIGHTS) memcpy(&fd, CMSG_DATA(q), sizeof fd);
		static int was_w, was_h, was_turn = -1, was_front = -1, dark; int w, ht, st, of, fr, tu; unsigned fc; unsigned long long mod;
		if (sscanf(m, "frame %d %d %d %d %u %llu %d %d", &w, &ht, &st, &of, &fc, &mod, &fr, &tu) == 8 && fd >= 0) {
			if (w != was_w || ht != was_h) say("size %d %d", was_w = w, was_h = ht); if (tu != was_turn) say("turn %d", was_turn = tu); front = fr; if (fr != was_front) say("front %d", was_front = fr); if (dark) { dark = 0; say("lit"); }
			shown = picture(fd, w, ht, st, of, fc, mod); fresh(); }
		else if (!strncmp(m, "dark", 4)) { dark = 1; shown = NULL; say("dark"); } else if (!strncmp(m, "no ", 3)) say("%s", m);
		if (fd >= 0) close(fd);
	}
}
int main(int argc, char **argv) {
	(void)argc, (void)argv; signal(SIGPIPE, SIG_IGN); signal(SIGTERM, leave); signal(SIGHUP, leave); signal(SIGINT, leave); atexit(let_go);
	fcntl(1, F_SETFL, O_NONBLOCK); fcntl(1, F_SETPIPE_SZ, 1 << 20); fcntl(0, F_SETFL, O_NONBLOCK);
	enc_open(1920, 928);   /* the panel lying on its left side: the chip takes no more than 1080 rows */ gpu_open();
#ifdef TRY
	struct gbm_bo *bo[3]; GLuint tf[3]; int fds[3]; for (int i = 0; i < 3; i++) { bo[i] = gbm_bo_create(gbm, 1440, 2960, GBM_FORMAT_XRGB8888, GBM_BO_USE_RENDERING | GBM_BO_USE_LINEAR); fds[i] = gbm_bo_get_fd(bo[i]); GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); image_tex(GL_TEXTURE_2D, image(fds[i], 1440, 2960, (int)gbm_bo_get_stride(bo[i]), 0, DRM_FORMAT_XRGB8888, 0)); glGenFramebuffers(1, &tf[i]); glBindFramebuffer(GL_FRAMEBUFFER, tf[i]); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0); }
	say("size 1440 2960"); say("turn 0"); say("front 1"); double next = 0, begun = now(); int f = 0; ax.maximum = ay.maximum = 4095;
#else
	finger = device("s6sy761"); keys = device("gpio-keys"); if (finger < 0) fail("the touchscreen"); ioctl(finger, EVIOCGABS(ABS_MT_POSITION_X), &ax); ioctl(finger, EVIOCGABS(ABS_MT_POSITION_Y), &ay);
	shell = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0); struct sockaddr_un a = {.sun_family = AF_UNIX}; strcpy(a.sun_path, "/run/o2rca-app.sock"); if (connect(shell, (void *)&a, sizeof a) || send(shell, "live", 4, MSG_NOSIGNAL) != 4) fail("the shell does not answer");
	double asked = now();
#endif
	static char in[70000]; size_t have = 0; int pending = 0; double said = now();
	for (;;) {
		double t = now(), wait = 1; if (shown && again < 3) { static const double when[3] = {.04, .15, .5}; due[0] = last_new + when[again]; wait = due[0] - t; } if (pending) wait = .004;
#ifdef TRY
		wait = fmin(wait, next - t);
#endif
		struct pollfd p[4] = {{0, POLLIN, 0}, {enc.fd, enc.run ? POLLIN : 0, 0}, {left_n ? 1 : -1, POLLOUT, 0}, {shell, POLLIN, 0}}; poll(p, 4, wait <= 0 ? 0 : (int)(wait * 1000) + 1); flush_out();
		if (p[0].revents) { ssize_t n = read(0, in + have, sizeof in - 1 - have); if (!n) exit(0); if (n > 0) { have += (size_t)n; in[have] = 0; char *s = in, *e; while ((e = strchr(s, '\n'))) { *e = 0; heard(s); s = e + 1; } have -= (size_t)(s - in); memmove(in, s, have); if (have > sizeof in - 100) have = 0; } }
		if (enc.fd >= 0) enc_take();
#ifdef TRY
		if ((t = now()) >= next) { next = t + 1 / 60.; f++; int still = t - begun > 4 && t - begun < 5; if (!still) { int i = f % 3; glBindFramebuffer(GL_FRAMEBUFFER, tf[i]); glViewport(0, 0, 1440, 2960); glDisable(GL_SCISSOR_TEST); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); glEnable(GL_SCISSOR_TEST); for (int k = 0; k < 40; k++) { glScissor(60 + k * 31 % 300, (k * 150 + f * 9) % 3000, 900, 90); float g = .3f + .7f * (float)(k % 5) / 4; glClearColor(g, g, k % 7 ? g : 0, 1); glClear(GL_COLOR_BUFFER_BIT); } glDisable(GL_SCISSOR_TEST); glFinish(); struct stat s; fstat(fds[i], &s); shown = picture(fds[i], 1440, 2960, (int)gbm_bo_get_stride(bo[i]), 0, DRM_FORMAT_XRGB8888, DRM_FORMAT_MOD_INVALID); fresh(); pending = 1; } }
#else
		if (p[3].revents) { Pic *was = shown; double n = last_new; shell_said(); if (last_new != n || was != shown) pending = 1; }
		if (!last_new && !made && t - asked > 6) { errno = 0; asked = t + 1e9; say("no the phone's shell does not know about this yet"); }
#endif
		if (!pending && shown && again < 3 && now() >= due[0]) { pending = 1; again++; }   /* a picture that stays: a few more rounds make it sharp */
		if (pending && convert()) pending = 0;
		if (now() - said > 2) { if (count) say("rate %d pictures, %.1f ms each, %d kbit a second", (int)(count / (now() - said)), spent / count * 1000, (int)(bytes_out * 8 / 1000 / (now() - said))); said = now(); count = bytes_out = 0; spent = 0; }
	}
}
