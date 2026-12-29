// vkbd: sends real keycodes (de layout) to the NESTED test compositor only.
// usage: vkbd <wayland-display>   commands on stdin: "d CODE" | "u CODE" | "s MS" | "m DX DY" (mouse) | "c" (left click) | "q"
// CODE is the evdev code (xkb keycode - 8). Prints "<d|u> CODE <monotonic µs>" per key.
// Safety: refuses any compositor whose command line does not contain "tests/nested/hyprland.lua".
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include <xkbcommon/xkbcommon.h>
#include "vk-client.h"
#include "vp-client.h"

static struct wl_seat *seat;
static struct zwp_virtual_keyboard_manager_v1 *mgr;
static struct zwlr_virtual_pointer_manager_v1 *pmgr;

static void global(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t ver) {
    (void)d; (void)ver;
    if (!strcmp(iface, "wl_seat")) seat = wl_registry_bind(r, name, &wl_seat_interface, 1);
    else if (!strcmp(iface, "zwp_virtual_keyboard_manager_v1"))
        mgr = wl_registry_bind(r, name, &zwp_virtual_keyboard_manager_v1_interface, 1);
    else if (!strcmp(iface, "zwlr_virtual_pointer_manager_v1")) pmgr = wl_registry_bind(r, name, &zwlr_virtual_pointer_manager_v1_interface, 1);
}
static void gone(void *d, struct wl_registry *r, uint32_t n) { (void)d; (void)r; (void)n; }
static const struct wl_registry_listener reg = {global, gone};

static long long us(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000LL + t.tv_nsec / 1000; }

static void check_target(int fd) {
    struct ucred c; socklen_t l = sizeof c; char p[64], buf[4096] = {0};
    if (getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &c, &l)) { perror("peercred"); exit(3); }
    snprintf(p, sizeof p, "/proc/%d/cmdline", c.pid);
    int f = open(p, O_RDONLY); ssize_t n = f < 0 ? 0 : read(f, buf, sizeof buf - 1); if (f >= 0) close(f);
    for (ssize_t i = 0; i < n; i++) if (!buf[i]) buf[i] = ' ';
    if (!strstr(buf, "tests/nested/hyprland.lua")) { fprintf(stderr, "REFUSED: pid %d is not the test compositor (%s)\n", c.pid, buf); exit(3); }
    fprintf(stderr, "target ok: pid %d\n", c.pid);
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: vkbd <wayland-display>\n"); return 2; }
    struct wl_display *dpy = wl_display_connect(argv[1]);
    if (!dpy) { perror("connect"); return 2; }
    check_target(wl_display_get_fd(dpy));
    wl_registry_add_listener(wl_display_get_registry(dpy), &reg, NULL);
    wl_display_roundtrip(dpy);
    if (!seat || !mgr) { fprintf(stderr, "no seat or virtual keyboard manager\n"); return 2; }

    struct xkb_context *ctx = xkb_context_new(XKB_CONTEXT_NO_FLAGS);
    struct xkb_rule_names names = {.layout = "de"};
    struct xkb_keymap *km = xkb_keymap_new_from_names(ctx, &names, XKB_KEYMAP_COMPILE_NO_FLAGS);
    struct xkb_state *st = xkb_state_new(km);
    char *s = xkb_keymap_get_as_string(km, XKB_KEYMAP_FORMAT_TEXT_V1);
    size_t len = strlen(s) + 1;
    int fd = memfd_create("vkbd", MFD_CLOEXEC);
    if (fd < 0 || write(fd, s, len) != (ssize_t)len) { perror("keymap"); return 2; }

    struct zwp_virtual_keyboard_v1 *kb = zwp_virtual_keyboard_manager_v1_create_virtual_keyboard(mgr, seat);
    zwp_virtual_keyboard_v1_keymap(kb, WL_KEYBOARD_KEYMAP_FORMAT_XKB_V1, fd, len);
    wl_display_roundtrip(dpy);
    struct zwlr_virtual_pointer_v1 *mouse = pmgr ? zwlr_virtual_pointer_manager_v1_create_virtual_pointer(pmgr, seat) : NULL;
    wl_display_roundtrip(dpy);
    puts("ready"); fflush(stdout);

    char line[128];
    while (fgets(line, sizeof line, stdin)) {
        char op; int v = 0, w = 0;
        if (sscanf(line, " %c %d %d", &op, &v, &w) < 1) continue;
        if (op == 'q') break;
        if (op == 's') { usleep(v * 1000); continue; }
        if ((op == 'm' || op == 'c') && mouse) {
            uint32_t now = (uint32_t)(us() / 1000);
            if (op == 'm') { zwlr_virtual_pointer_v1_motion(mouse, now, wl_fixed_from_int(v), wl_fixed_from_int(w)); zwlr_virtual_pointer_v1_frame(mouse); }
            else for (int s = 1; s >= 0; s--) { zwlr_virtual_pointer_v1_button(mouse, now, 0x110, s); zwlr_virtual_pointer_v1_frame(mouse); }
            wl_display_flush(dpy); continue;
        }
        if (op != 'd' && op != 'u') { fprintf(stderr, "bad: %s", line); continue; }
        long long t = us();
        zwp_virtual_keyboard_v1_key(kb, (uint32_t)(t / 1000), v, op == 'd');
        // like a real keyboard: key first, then the resulting modifier state
        if (xkb_state_update_key(st, v + 8, op == 'd' ? XKB_KEY_DOWN : XKB_KEY_UP) & XKB_STATE_MODS_EFFECTIVE)
            zwp_virtual_keyboard_v1_modifiers(kb, xkb_state_serialize_mods(st, XKB_STATE_MODS_DEPRESSED),
                                              xkb_state_serialize_mods(st, XKB_STATE_MODS_LATCHED),
                                              xkb_state_serialize_mods(st, XKB_STATE_MODS_LOCKED),
                                              xkb_state_serialize_layout(st, XKB_STATE_LAYOUT_EFFECTIVE));
        if (wl_display_flush(dpy) < 0 || wl_display_get_error(dpy)) { perror("flush"); return 4; }
        printf("%c %d %lld\n", op, v, t); fflush(stdout);
    }
    wl_display_roundtrip(dpy);
    zwp_virtual_keyboard_v1_destroy(kb);
    wl_display_roundtrip(dpy);
    return 0;
}
