"""Helpers for the nested test Hyprland: state, events, keys. Never talks to the live session."""
import json, os, pathlib, socket, subprocess, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
SET = next(d for d in (ROOT / "run/set", ROOT / "tests/nested/set") if d.is_dir())
RUN = ROOT / "run" / ("desk" + os.environ.get("KO_DESK", "1"))
RT = pathlib.Path(os.environ["XDG_RUNTIME_DIR"])
KEY = dict(esc=1, tab=15, lshift=42, rshift=54, lalt=56, altgr=100, lctrl=29, lsuper=125, rsuper=126, up=103, left=105, right=106,
           down=108, space=57, backspace=14, enter=28, delete=111, print=99, menu=127, period=52, comma=51)
KEY.update({c: k for row, k0 in (("1234567890", 2), ("qwertzuiop", 16), ("asdfghjkl", 30), ("yxcvbnm", 44)) for k, c in enumerate(row, k0)})
KEY.update({f"f{i}": 58 + i for i in range(1, 11)}, f11=87, f12=88)


def instance():
    pid = int((RUN / "pid").read_text())
    for i in json.loads(subprocess.check_output(["hyprctl", "instances", "-j"])):
        if i["pid"] == pid:
            return i["instance"], i["wl_socket"]
    raise SystemExit("nested Hyprland is not running")


class Nested:
    def __init__(self):
        self.sig, self.display = instance()
        assert self.sig != os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"), "that is the live session"
        self.dir = RT / "hypr" / self.sig
        self.events, self.cond = [], threading.Condition()
        self.s2 = socket.socket(socket.AF_UNIX); self.s2.connect(str(self.dir / ".socket2.sock"))
        threading.Thread(target=self._read, daemon=True).start()
        self.kb = subprocess.Popen([str(ROOT / "build/vkbd"), self.display], text=True, bufsize=1,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert self.kb.stdout.readline().strip() == "ready", self.kb.stderr.read()

    def _read(self):
        buf = b""
        while chunk := self.s2.recv(65536):
            t = time.monotonic(); buf += chunk
            *lines, buf = buf.split(b"\n")
            with self.cond:
                for line in lines:
                    name, _, data = line.decode(errors="replace").partition(">>")
                    self.events.append((t, name, data))
                self.cond.notify_all()

    def req(self, cmd):
        s = socket.socket(socket.AF_UNIX); s.connect(str(self.dir / ".socket.sock")); s.sendall(cmd.encode())
        out = b""
        while c := s.recv(65536):
            out += c
        return out.decode()

    def j(self, what): return json.loads(self.req("j/" + what))
    def eval(self, lua): return self.req("eval " + lua)
    def dispatch(self, lua): return self.req("dispatch " + lua)

    def key(self, op, name):
        """Press or release one key; returns the monotonic send time in seconds."""
        self.kb.stdin.write(f"{op} {KEY.get(name, name)}\n")
        return int(self.kb.stdout.readline().split()[2]) / 1e6

    def down(self, k): return self.key("d", k)
    def up(self, k): return self.key("u", k)
    def tap(self, k, ms=8):
        self.down(k); time.sleep(ms / 1000); return self.up(k)

    def mark(self): return len(self.events)

    def wait(self, pred, since=0, timeout=1.0):
        end = time.monotonic() + timeout
        with self.cond:
            while True:
                for e in self.events[since:]:
                    if pred(e): return e
                left = end - time.monotonic()
                if left <= 0: return None
                self.cond.wait(left)

    def custom(self, since=0): return [d for _, n, d in self.events[since:] if n == "custom"]

    def env(self, **more):
        """Environment for test clients: Wayland, X11 and IPC all point at the nested session."""
        x = self.req('repl os.getenv("DISPLAY")').strip()
        assert x.startswith(":") and x != os.environ.get("DISPLAY"), f"nested DISPLAY is {x!r}"
        return dict(os.environ, WAYLAND_DISPLAY=self.display, DISPLAY=x, HYPRLAND_INSTANCE_SIGNATURE=self.sig, **more)

    def owns(self, pid):
        """True only for a real process whose own environment points at the nested display."""
        if not isinstance(pid, int) or pid <= 1: return False        # kill(-1) would hit every process of the user
        try: env = open(f"/proc/{pid}/environ", "rb").read().split(b"\0")
        except OSError: return False
        return f"WAYLAND_DISPLAY={self.display}".encode() in env

    def stop_clients(self, match=lambda c: True):
        """End test windows; anything not provably started inside the nested session is left alone."""
        for c in self.j("clients"):
            if not match(c): continue
            if self.owns(c["pid"]): os.kill(c["pid"], 15)
            else: print("left alone:", c["pid"], c["class"])

    def spawn(self, cmd):
        """Start a client inside the nested session only."""
        return subprocess.Popen(cmd, env=self.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
