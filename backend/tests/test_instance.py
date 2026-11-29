"""A newer copy of the program that finds an older one running says so and offers to replace it."""
import io
import json
import os
import socket
import subprocess
import sys
import textwrap
import threading
import time
from types import SimpleNamespace

import pytest

from closet import cli, instance


def test_versions_are_compared_as_releases():
    assert instance.is_newer("0.2.0", "0.1.1")
    assert instance.is_newer("0.10.0", "0.9.3")
    assert instance.is_newer("1.0", "0.9.9")
    assert not instance.is_newer("0.2.0", "0.2.0")
    assert not instance.is_newer("0.2", "0.2.0")
    assert not instance.is_newer("0.1.1", "0.2.0")
    # a copy run from source, or one that does not say, is never treated as older or newer
    assert not instance.is_newer("0.1.0-dev", "0.1.0")
    assert not instance.is_newer("0.2.0", "0.1.0-dev")
    assert not instance.is_newer("0.2.0", "")


def test_quit_endpoint_needs_this_copys_token(cfg, client, services):
    quits = []
    services.on_quit = lambda: quits.append(1)
    # no lock file yet: nothing is accepted
    assert client.post("/api/instance/quit", headers={instance.QUIT_HEADER: "x"}).status_code == 403
    instance.write_lock(cfg, 8765)
    token = json.loads(cfg.lock_path.read_text())["token"]
    assert len(token) >= 32
    assert client.post("/api/instance/quit").status_code == 403
    assert client.post("/api/instance/quit", headers={instance.QUIT_HEADER: token + "x"}).status_code == 403
    # a lock written by another process does not let its token through here
    cfg.lock_path.write_text(json.dumps({"pid": os.getpid() + 1, "port": 8765, "token": token}))
    assert client.post("/api/instance/quit", headers={instance.QUIT_HEADER: token}).status_code == 403
    assert not quits
    instance.write_lock(cfg, 8765)
    token = json.loads(cfg.lock_path.read_text())["token"]
    assert client.post("/api/instance/quit", headers={instance.QUIT_HEADER: token}).status_code == 202
    time.sleep(0.6)
    assert quits == [1]


# a stand-in for an older copy: answers /api/health like Nines 0.1.1 and has no way to be asked to quit
OLD_COPY = textwrap.dedent("""
    import http.server, json, sys
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"app": "closet", "status": "ok", "version": "0.1.1"}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a): pass
    s = http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H)
    print("ready", flush=True)
    s.serve_forever()
""")


@pytest.fixture
def old_copy(cfg):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-c", OLD_COPY, str(port)], stdout=subprocess.PIPE, text=True)
    assert proc.stdout.readline().strip() == "ready"
    # reap it as soon as it ends, as the system does for a real copy; otherwise it lingers as a zombie
    threading.Thread(target=proc.wait, daemon=True).start()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": proc.pid, "port": port}))  # an older copy's lock: no token
    yield SimpleNamespace(proc=proc, port=port)
    if proc.poll() is None:
        proc.kill()
    proc.wait()


@pytest.mark.skipif(sys.platform == "win32", reason="stops the stand-in with a signal")
def test_an_older_copy_without_a_quit_endpoint_is_stopped(cfg, old_copy):
    info = instance.running_info(cfg)
    assert info == {"port": old_copy.port, "version": "0.1.1", "pid": old_copy.proc.pid, "token": None,
                    "background": False}   # an older copy is never a background copy
    assert instance.stop_running(cfg, info, timeout=10)
    old_copy.proc.wait(timeout=5)
    assert instance.running_info(cfg) is None


def _args(**kw):
    return SimpleNamespace(**{"no_browser": True, "no_tray": False, "tray": True, "port": None, "replace": False, **kw})


@pytest.fixture
def newer(monkeypatch):
    monkeypatch.setattr(cli, "__version__", "0.3.0")
    said, asked = [], []
    monkeypatch.setattr(cli, "_say", said.append)
    return SimpleNamespace(said=said, asked=asked)


@pytest.mark.skipif(sys.platform == "win32", reason="stops the stand-in with a signal")
def test_owner_who_keeps_the_old_copy_is_not_replaced(cfg, old_copy, newer, monkeypatch):
    monkeypatch.setattr(cli, "_ask", lambda q, yes, no, headless=False: newer.asked.append(q) or False)
    assert cli.serve(_args(), cfg) == 0
    assert "older Nines (0.1.1)" in newer.asked[0] and "0.3.0" in newer.asked[0]
    assert old_copy.proc.poll() is None   # still running


@pytest.mark.skipif(sys.platform == "win32", reason="stops the stand-in with a signal")
def test_when_nobody_can_be_asked_the_owner_is_told(cfg, old_copy, newer, monkeypatch):
    monkeypatch.setattr(cli, "_ask", lambda q, yes, no, headless=False: None)
    assert cli.serve(_args(), cfg) == 0
    assert "older Nines (0.1.1) is already running" in newer.said[0]
    assert old_copy.proc.poll() is None


@pytest.mark.skipif(sys.platform == "win32", reason="stops the stand-in with a signal")
def test_owner_who_chooses_the_new_copy_gets_it(cfg, old_copy, newer, monkeypatch):
    monkeypatch.setattr(cli, "_ask", lambda q, yes, no, headless=False: True)
    followed = []
    monkeypatch.setattr(cli, "_follow_start_at_login", lambda: followed.append(1))
    started = []

    def build_services(c):   # stop just before the server starts; the old copy must be gone by then
        started.append(instance.running_info(c))
        raise RuntimeError("stop here")
    import closet.app
    monkeypatch.setattr(closet.app, "build_services", build_services)
    assert cli.serve(_args(), cfg) == 2
    assert old_copy.proc.wait(timeout=5) is not None
    assert started == [None] and followed == [1]


def test_the_copy_that_serves_carries_start_at_login_over_before_it_starts(cfg, newer, monkeypatch):
    from closet import autostart
    carried = []
    monkeypatch.setattr(autostart, "carry_over", lambda: carried.append(1) or True)
    monkeypatch.setattr(autostart, "program", lambda: "/opt/nines")
    # a copy that finds another running and only opens it leaves start at login alone
    monkeypatch.setattr(instance, "running_info", lambda c: {"port": 1, "version": "0.3.0", "pid": 1, "token": None})
    assert cli.serve(_args(), cfg) == 0 and carried == []
    monkeypatch.setattr(instance, "running_info", lambda c: None)
    started = []

    def build_services(c):
        started.append(len(carried))
        raise RuntimeError("stop here")
    import closet.app
    monkeypatch.setattr(closet.app, "build_services", build_services)
    assert cli.serve(_args(), cfg) == 2
    assert started == [1]


def test_start_at_login_that_cannot_be_carried_over_does_not_stop_the_start(cfg, newer, monkeypatch):
    from closet import autostart

    def broken():
        raise OSError("the registry said no")
    monkeypatch.setattr(autostart, "carry_over", broken)
    monkeypatch.setattr(instance, "running_info", lambda c: None)
    started = []
    import closet.app
    monkeypatch.setattr(closet.app, "build_services", lambda c: started.append(1) or (_ for _ in ()).throw(RuntimeError("stop")))
    assert cli.serve(_args(), cfg) == 2 and started == [1]


def test_a_copy_that_will_not_close_is_reported(cfg, newer, monkeypatch):
    monkeypatch.setattr(instance, "running_info", lambda c: {"port": 1, "version": "0.1.1", "pid": None, "token": None})
    monkeypatch.setattr(cli, "_ask", lambda *a, **k: pytest.fail("--replace does not ask"))
    assert cli.serve(_args(replace=True), cfg) == 4
    assert "did not close" in newer.said[0]


def test_the_same_or_a_newer_copy_running_is_just_opened(cfg, newer, monkeypatch):
    monkeypatch.setattr(cli, "_ask", lambda *a, **k: pytest.fail("nothing to ask"))
    for running in ("0.3.0", "0.4.0", "0.1.0-dev"):
        monkeypatch.setattr(instance, "running_info", lambda c, v=running: {"port": 1, "version": v, "pid": 1, "token": None})
        assert cli.serve(_args(), cfg) == 0
    assert not newer.said


def test_started_at_login_never_waits_on_a_question():
    assert cli._ask("?", "yes", "no", headless=True) is None


STARTING_COPY = textwrap.dedent("""
    import os, sys
    from pathlib import Path
    from closet import app, cli
    build = app.build_services
    def paused_build(cfg):
        marker = cfg.data_dir / ("building-" + sys.argv[1])
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
        if sys.argv[1] == "first":
            print("building", flush=True)
            sys.stdin.readline()
        else:
            raise RuntimeError("a second copy entered startup")
        return build(cfg)
    app.build_services = paused_build
    print("launching", flush=True)
    raise SystemExit(cli.main(["--no-browser", "--no-tray"]))
""")


def test_simultaneous_launches_share_one_startup(cfg):
    env = dict(os.environ, CLOSET_DATA_DIR=str(cfg.data_dir), CLOSET_NO_AUTO_DOWNLOAD="1")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        env["CLOSET_PORT"] = str(s.getsockname()[1])
    first = subprocess.Popen([sys.executable, "-c", STARTING_COPY, "first"], env=env,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    second = None
    try:
        assert first.stdout.readline().strip() == "launching"
        assert first.stdout.readline().strip() == "building"
        second = subprocess.Popen([sys.executable, "-c", STARTING_COPY, "second"], env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert second.stdout.readline().strip() == "launching"
        time.sleep(0.5)   # the first copy is still starting, not yet answering /api/health
        first.stdin.write("\n")
        first.stdin.flush()
        out, err = second.communicate(timeout=30)
        assert second.returncode == 0, (out, err)
        assert "already running" in out
        assert not (cfg.data_dir / "building-second").exists()
        info = instance.running_info(cfg)
        assert info and info["pid"] == first.pid
    finally:
        for proc in (first, second):
            if proc is not None:
                if proc.poll() is None:
                    proc.terminate()
                proc.communicate(timeout=30)


def _answers(asked: list, then=lambda: None):
    """A stand-in for asking a copy whether it is there: it answers as Nines does, after `then()` has happened (what
    went on while the question was on its way)."""
    def ask(url, timeout=None):
        asked.append(url)
        then()
        return io.BytesIO(json.dumps({"app": "closet", "version": "0.3.0"}).encode())
    return ask


def test_a_copy_that_started_while_it_was_asked_for_is_given_with_its_own_lock(cfg, monkeypatch):
    """`running_info` reads the lock, then asks the copy on its port. The question can take a while: on Windows a
    connection to a port nobody listens on yet is tried again for a second or so before it fails. That is long enough
    for a new copy to write its lock and begin to answer, and the answer must not then be paired with the lock read
    before it: the process id and token of the copy that was killed. (CI's Windows runner met it twice on #337.)"""
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": 111, "port": 4000, "token": "the-dead-copy's", "background": True}))
    asked: list = []
    started = iter([lambda: cfg.lock_path.write_text(json.dumps({"pid": 222, "port": 4000, "token": "the-new-copy's"}))])
    monkeypatch.setattr(instance.urllib.request, "urlopen", _answers(asked, lambda: next(started, lambda: None)()))
    assert instance.running_info(cfg) == {"port": 4000, "version": "0.3.0", "pid": 222, "token": "the-new-copy's",
                                          "background": False}


def test_a_copy_that_started_on_another_port_while_it_was_asked_for_is_asked_there(cfg, monkeypatch):
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": 111, "port": 4000, "token": "the-dead-copy's"}))
    asked: list = []
    started = iter([lambda: cfg.lock_path.write_text(json.dumps({"pid": 222, "port": 4001, "token": "the-new-copy's",
                                                                 "background": True}))])
    monkeypatch.setattr(instance.urllib.request, "urlopen", _answers(asked, lambda: next(started, lambda: None)()))
    assert instance.running_info(cfg) == {"port": 4001, "version": "0.3.0", "pid": 222, "token": "the-new-copy's",
                                          "background": True}
    assert asked == ["http://127.0.0.1:4000/api/health", "http://127.0.0.1:4001/api/health"]


def test_a_lock_that_goes_while_its_copy_is_asked_for_means_nothing_is_running(cfg, monkeypatch):
    """The copy answered and then let go of its lock: it is quitting."""
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": 111, "port": 4000, "token": "t"}))
    monkeypatch.setattr(instance.urllib.request, "urlopen", _answers([], cfg.lock_path.unlink))
    assert instance.running_info(cfg) is None


def test_a_lock_that_never_holds_still_is_not_followed_for_ever(cfg, monkeypatch):
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": 0, "port": 4000, "token": "t"}))
    asked: list = []
    monkeypatch.setattr(instance.urllib.request, "urlopen", _answers(asked, lambda: cfg.lock_path.write_text(
        json.dumps({"pid": len(asked), "port": 4000, "token": "t"}))))
    assert instance.running_info(cfg) is None and len(asked) == 3


LOCK_WRITTEN_SLOWLY = textwrap.dedent("""
    import sys
    from closet import cli, instance
    write = instance.write_lock
    def slow_write(cfg, port, background=False):
        print("writing the lock", flush=True)
        sys.stdin.readline()
        write(cfg, port, background)
    instance.write_lock = slow_write
    raise SystemExit(cli.main(["--no-browser", "--no-tray"]))
""")


def test_a_copy_does_not_answer_before_its_lock_is_its_own(cfg):
    """A copy that was killed leaves its lock behind. The copy started after it, on the same port, must not answer while
    that lock is still on disk: `running_info` would describe the new copy with the dead one's process id and token,
    and `stop_running` would then end whatever process has that id now. (CI's Windows runner met it on #337: the
    scheduled task's second copy was read as having the first one's process id.)"""
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait(timeout=30)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": gone.pid, "port": port, "token": "the-dead-copy's"}))
    env = dict(os.environ, CLOSET_DATA_DIR=str(cfg.data_dir), CLOSET_NO_AUTO_DOWNLOAD="1", CLOSET_PORT=str(port))
    proc = subprocess.Popen([sys.executable, "-c", LOCK_WRITTEN_SLOWLY], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        assert proc.stdout.readline().strip() == "writing the lock"
        # held just before its lock is written: nothing may answer for this closet yet
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            assert instance.running_info(cfg) is None, "the new copy answered while the lock on disk was the dead copy's"
            time.sleep(0.1)
        proc.stdin.write("\n")
        proc.stdin.flush()
        deadline = time.monotonic() + 30
        info = None
        while info is None and time.monotonic() < deadline:
            info = instance.running_info(cfg)
            time.sleep(0.05)
        assert info and info["pid"] == proc.pid and info["token"] != "the-dead-copy's"
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.communicate(timeout=30)


def test_startup_lock_is_released_when_its_process_dies(cfg):
    hold = textwrap.dedent("""
        import sys
        from pathlib import Path
        from closet import instance
        from closet.config import Config
        with instance.startup_lock(Config(Path(sys.argv[1]))):
            print("locked", flush=True)
            sys.stdin.readline()
    """)
    proc = subprocess.Popen([sys.executable, "-c", hold, str(cfg.data_dir)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert proc.stdout.readline().strip() == "locked"
        with pytest.raises(TimeoutError, match="still starting"), instance.startup_lock(cfg, timeout=0):
            pytest.fail("another process holds the startup lock")
    finally:
        proc.kill()
        proc.communicate(timeout=30)
    with instance.startup_lock(cfg, timeout=0):
        pass


# ---------------------------------------------------------------- a background copy (closet --background)
def _background(**kw):
    return _args(background=True, no_browser=False, tray=False, **kw)


def _no_server(monkeypatch):
    import closet.app
    monkeypatch.setattr(closet.app, "build_services", lambda c: pytest.fail("a server was started"))


def test_a_background_copy_never_moves_to_another_port(cfg, monkeypatch, caplog):
    _no_server(monkeypatch)
    monkeypatch.setattr(cli, "PORT_WAIT", 0.4)
    monkeypatch.setattr(cli, "_say", lambda m: pytest.fail(f"a background copy said {m!r}"))
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        port = busy.getsockname()[1]
        started = time.monotonic()
        assert cli.serve(_background(port=port), cfg) == 3      # not 0, so whatever started it can try again
        assert time.monotonic() - started >= 0.4                # it waited for the port first
    assert f"port {port} is still busy" in caplog.text and f"phone access depends on port {port}" in caplog.text
    assert not cfg.lock_path.exists()


def test_a_background_copy_takes_its_port_once_it_is_let_go(cfg, monkeypatch):
    seen = []

    def build_services(c):   # stop just before the server starts
        seen.append(c.port)
        raise RuntimeError("stop here")
    import closet.app
    monkeypatch.setattr(closet.app, "build_services", build_services)
    monkeypatch.setattr(cli, "PORT_WAIT", 10)
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    port = busy.getsockname()[1]
    threading.Timer(0.5, busy.close).start()                    # an older copy letting go of it
    assert cli.serve(_background(port=port), cfg) == 2
    assert seen == [port]


def test_a_background_copy_beside_a_running_copy_starts_nothing(cfg, monkeypatch):
    _no_server(monkeypatch)
    monkeypatch.setattr(cli, "_ask", lambda *a, **k: pytest.fail("a background copy never asks"))
    monkeypatch.setattr(instance, "show_running", lambda info: pytest.fail("a background copy shows nothing"))
    monkeypatch.setattr(cli.webbrowser, "open", lambda url: pytest.fail("a background copy opens nothing"))
    for running in ("0.1.1", "0.4.0"):
        monkeypatch.setattr(instance, "running_info",
                            lambda c, v=running: {"port": 8765, "version": v, "pid": 1, "token": "t", "background": False})
        assert cli.serve(_background(port=8765), cfg) == 0      # it already serves the phone's port
        assert cli.serve(_background(port=8766), cfg) == 5      # it does not: try again once that copy has quit


def test_an_update_of_a_background_copy_replaces_it(cfg, newer, monkeypatch):
    # the updater starts the new program with the old one's arguments and --replace (closet/updates.py `watch`)
    old = {"port": 8765, "version": "0.2.0", "pid": 1, "token": "t", "background": True}
    monkeypatch.setattr(instance, "running_info", lambda c: old)
    stopped, started = [], []
    monkeypatch.setattr(instance, "stop_running", lambda c, info: stopped.append(info) or True)
    monkeypatch.setattr(instance, "wait_for_port", lambda *a, **k: True)
    monkeypatch.setattr(instance, "port_free", lambda *a: True)
    monkeypatch.setattr(instance, "take_port", lambda *a: socket.socket())   # Nines' own port may be in use here
    monkeypatch.setattr(cli, "_follow_start_at_login", lambda: None)

    def build_services(c):
        started.append(c.port)
        raise RuntimeError("stop here")
    import closet.app
    monkeypatch.setattr(closet.app, "build_services", build_services)
    assert cli.serve(_background(port=8765, replace=True), cfg) == 2
    assert stopped == [old] and started == [8765]


# ---------------------------------------------------------------- holding the port, and a copy slow to answer
def _sleeper():
    """A live process that is not this one, to stand for a running copy in a lock file."""
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    threading.Thread(target=proc.wait, daemon=True).start()   # reaped as soon as it ends, as a real copy would be
    return proc


def _held_port():
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    return busy, busy.getsockname()[1]


def test_a_port_that_is_taken_is_kept_until_it_is_let_go():
    sock = instance.take_port("127.0.0.1", 0)
    assert sock is not None
    port = sock.getsockname()[1]
    try:
        with pytest.raises(OSError):                            # bound but not listening: a caller is refused
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
        if sys.platform == "win32":
            # kept from the start. Linux lets two sockets that both allow reuse share a port neither listens on yet;
            # between copies of Nines the startup lock covers that moment (cli._serve)
            assert not instance.port_free("127.0.0.1", port) and instance.take_port("127.0.0.1", port) is None
        sock.listen(1)                                          # as the server does once it starts
        assert not instance.port_free("127.0.0.1", port)       # kept: nothing else can listen on it
        assert instance.take_port("127.0.0.1", port) is None
    finally:
        sock.close()
    assert instance.port_free("127.0.0.1", port)


def test_the_first_free_port_is_taken_as_pick_port_would_choose_it():
    busy, port = _held_port()
    with busy:
        sock, got = instance.take_free_port("127.0.0.1", port)
        with sock:
            assert got == sock.getsockname()[1] and got != port and got > port
        with pytest.raises(RuntimeError, match=f"No free port between {port} and {port}."):
            instance.take_free_port("127.0.0.1", port, tries=1)


def test_a_copy_that_answers_is_found_at_once(cfg, monkeypatch):
    info = {"port": 1, "version": "0.3.0", "pid": 1, "token": "t", "background": False}
    monkeypatch.setattr(instance, "running_info", lambda c: info)
    assert instance.find_running(cfg, patience=10) is info


def test_a_copy_slow_to_answer_is_asked_again_while_its_lock_process_and_port_are_there(cfg, monkeypatch):
    """The update to 0.17.0 met it (27 November): the running copy was busy for longer than one question allows, and
    the new one read that as nobody running, opened the closet and wrote its own lock over the running copy's."""
    proc = _sleeper()
    busy, port = _held_port()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": proc.pid, "port": port, "token": "t"}))
    asked = []
    info = {"port": port, "version": "0.3.0", "pid": proc.pid, "token": "t", "background": False}
    monkeypatch.setattr(instance, "running_info", lambda c: asked.append(1) or (info if len(asked) >= 3 else None))
    try:
        assert instance.find_running(cfg, patience=10) is info and len(asked) == 3
    finally:
        busy.close()
        proc.kill()


def test_a_copy_that_never_answers_is_given_up_on_after_the_patience(cfg, monkeypatch, caplog):
    proc = _sleeper()
    busy, port = _held_port()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": proc.pid, "port": port, "token": "t"}))
    monkeypatch.setattr(instance, "running_info", lambda c: None)
    try:
        started = time.monotonic()
        assert instance.find_running(cfg, patience=0.6) is None
        assert time.monotonic() - started >= 0.6
        assert "did not answer" in caplog.text
    finally:
        busy.close()
        proc.kill()


def test_a_lock_that_cannot_be_a_running_copy_is_not_waited_for(cfg, monkeypatch):
    """No lock, a lock that cannot be read, a lock of a process that has gone (a copy that was killed), and a lock
    whose port nobody holds: nothing is running, at once, so a launch after a crash is not slowed down."""
    monkeypatch.setattr(instance, "running_info", lambda c: None)
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait(timeout=30)
    alive = _sleeper()
    busy, taken = _held_port()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    try:
        for lock in (None, "not json", {"pid": gone.pid, "port": taken}, {"pid": alive.pid, "port": free},
                     {"pid": os.getpid(), "port": taken}):
            if lock is None:
                cfg.lock_path.unlink(missing_ok=True)
            else:
                cfg.lock_path.write_text(lock if isinstance(lock, str) else json.dumps(lock))
            started = time.monotonic()
            assert instance.find_running(cfg, patience=5) is None, lock
            assert time.monotonic() - started < 1, lock
    finally:
        busy.close()
        alive.kill()


def test_a_copy_that_cannot_take_its_port_leaves_the_closet_and_the_running_copys_lock_alone(cfg, newer, monkeypatch):
    """An update starts the new program with --port and --replace. On 27 November the running copy did not answer in
    time, so the new one opened (and upgraded) the closet, wrote its lock over the running copy's, failed to listen on
    the port the running copy held and then deleted that lock: every later try, and every ordinary launch, found nobody
    running. A copy that cannot take its port must stop before it touches either."""
    proc = _sleeper()
    busy, port = _held_port()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.lock_path.write_text(json.dumps({"pid": proc.pid, "port": port, "token": "the-running-copy's"}))
    before = cfg.lock_path.read_bytes()
    monkeypatch.setattr(instance, "running_info", lambda c: None)   # busy: it does not answer
    monkeypatch.setattr(instance, "FIND_PATIENCE", 0.3)
    import closet.app
    built = []
    real_build = closet.app.build_services
    monkeypatch.setattr(closet.app, "build_services", lambda c: built.append(c) or real_build(c))
    try:
        assert cli.serve(_args(port=port, replace=True, no_tray=True, tray=False, browser=False), cfg) == 3
        assert cfg.lock_path.read_bytes() == before
        assert built == [] and not cfg.db_path("main").exists()
        assert any(f"could not start on port {port}" in s for s in newer.said)
    finally:
        busy.close()
        proc.kill()
