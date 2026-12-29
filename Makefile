B := build
QSB := $(firstword $(wildcard /usr/lib/qt6/bin/qsb) qsb) --qt6
all: shell/frost.frag.qsb shell/glass.frag.qsb
test-tools: $(B)/vkbd
shell/%.qsb: shaders/%
	$(QSB) -o $@ $<
$(B)/vk-client.h: tests/nested/virtual-keyboard-unstable-v1.xml
	@mkdir -p $(B)
	wayland-scanner client-header $< $@
$(B)/vk.c: tests/nested/virtual-keyboard-unstable-v1.xml
	@mkdir -p $(B)
	wayland-scanner private-code $< $@
$(B)/vp-client.h: tests/nested/wlr-virtual-pointer-unstable-v1.xml
	@mkdir -p $(B)
	wayland-scanner client-header $< $@
$(B)/vp.c: tests/nested/wlr-virtual-pointer-unstable-v1.xml
	@mkdir -p $(B)
	wayland-scanner private-code $< $@
$(B)/vkbd: tests/nested/vkbd.c $(B)/vk.c $(B)/vk-client.h $(B)/vp.c $(B)/vp-client.h
	$(CC) -O2 -Wall -Wextra -I$(B) -o $@ tests/nested/vkbd.c $(B)/vk.c $(B)/vp.c $$(pkg-config --cflags --libs wayland-client xkbcommon)
.PHONY: all test-tools
