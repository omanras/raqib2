"""ADR-0028 D-2 and D-7 (P14.5): one bound over a call's whole connection, on every system - the agent's
request to the console, the console's call to an output and to a provider's sign-in. Read on GitHub's Windows: a
connection ended from another thread does not always wake the read that waits on it. The symptom is made here on
any system: the watchdog's ending is one that wakes nothing (nothing_wakes), and no far side ever ends by
itself. Whether it holds on Windows itself is read by GitHub's machines alone."""

import errno
import socket
import ssl
import threading
import types

import pytest

import server_fixtures as fx
import test_output
import test_policy_endpoint
import test_sso_road
from raqib2 import agent, notice, onebound
from raqib2.server import output
from test_sso_road import lifted, provider  # noqa: F401

BOUND = 600   # of the test's own clock
HEAD = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 4000\r\n\r\n"


@pytest.fixture
def nothing_wakes(monkeypatch):
    """The watchdog's ending as Windows showed it: whoever waits on the connection waits on. What it was asked
    to end is kept."""
    asked = []
    monkeypatch.setattr(onebound, "end_socket", asked.append)
    return asked


# --- the tests of each call's bound, whole, where an ending wakes nothing ------------------------------------

@pytest.mark.parametrize("trickle", [False, True])
def test_the_agent_s_request_ends_at_its_bound_where_an_ending_wakes_nothing(nothing_wakes, trickle):
    with pytest.MonkeyPatch.context() as m:
        test_policy_endpoint.test_one_bound_holds_the_whole_request_against_a_peer_slow_with_its_first_line(
            m, trickle)
    assert nothing_wakes   # the watchdog fell, and woke nobody


def test_the_document_s_request_ends_at_its_bound_where_an_ending_wakes_nothing(nothing_wakes, tmp_path):
    with pytest.MonkeyPatch.context() as m:
        test_policy_endpoint.test_the_document_s_request_is_bounded_in_size_and_in_time(tmp_path, m)
    assert nothing_wakes


def test_the_call_to_an_output_ends_at_its_bound_where_an_ending_wakes_nothing(nothing_wakes, tmp_path):
    with pytest.MonkeyPatch.context() as m:
        test_output.test_one_bound_holds_the_whole_call_whatever_the_far_side_does(tmp_path, m)
    assert nothing_wakes


def test_the_call_to_a_provider_ends_at_its_bound_where_an_ending_wakes_nothing(
        nothing_wakes, provider, lifted):  # noqa: F811
    with pytest.MonkeyPatch.context() as m:
        test_sso_road.test_a_silent_stand_in_ends_at_the_deadline_and_holds_no_other_organisation_s_call(
            provider, lifted, m)
    assert nothing_wakes


# --- a far side of the test's own, which says and takes what the test tells it, and no more ------------------

class FarSide:
    """One connection on loopback, plain or TLS, taken by the test's thread; it never ends by itself."""

    def __init__(self, tmp_path, tls):
        self.context = None
        self.authority, cert, key = test_output.certificates(tmp_path)
        if tls:
            self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.context.load_cert_chain(cert, key)
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(1)
        self.listener.settimeout(fx.HUNG)
        self.base = "%s://127.0.0.1:%d" % ("https" if tls else "http", self.listener.getsockname()[1])
        self.held = []

    def taken(self, shake=True):
        conn, _address = self.listener.accept()
        conn.settimeout(fx.HUNG)
        if self.context is not None and shake:
            conn = self.context.wrap_socket(conn, server_side=True)
        self.held.append(conn)
        return conn

    def close(self):
        for one in self.held + [self.listener]:
            one.close()


def asked(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        data += conn.recv(65536)
    return data


@pytest.fixture(params=["the agent, plain", "the agent, TLS", "the console"])
def road(request, tmp_path, monkeypatch):
    """(the test's own clock, a far side, a call of the product's to it with a body, at a bound of BOUND)."""
    far = FarSide(tmp_path, request.param != "the agent, plain")
    if request.param == "the console":
        clock = fx.own_waits(monkeypatch, fx.OwnClock(), output)
        context = output.context_of(far.authority)
        port = far.listener.getsockname()[1]

        def call(body=b"{}"):
            return output.https_post("127.0.0.1", port, context, "/x", body, {}, deadline=clock.at + BOUND)
    else:
        clock = test_policy_endpoint.on_own_clock(monkeypatch)
        for name in ("https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
            monkeypatch.delenv(name, raising=False)
        ca = tmp_path / "ca.pem"
        ca.write_text(far.authority)
        send = agent.transport_for(far.base, str(ca) if far.context is not None else None)

        def call(body=b"{}"):
            return send("POST", far.base + "/x", {}, body, seconds=BOUND)
    yield types.SimpleNamespace(clock=clock, far=far, call=call, tls=far.context is not None)
    far.close()


def ended_at_its_bound(road, reached, body=b"{}"):
    kind, got = fx.at_its_bound(road.clock, BOUND, lambda: road.call(body), reached, "its connection")
    assert kind == "raised" and isinstance(got, TimeoutError) and "its bound" in str(got), (kind, got)


@pytest.mark.parametrize("given", [b"HTTP/1.1 20", HEAD[:-20], HEAD + b"[1, "],
                         ids=["its first line", "its headers", "its body"])
def test_a_far_side_that_gives_a_few_bytes_late_and_falls_silent_is_left_at_the_bound(
        nothing_wakes, road, given):
    """The builder's q-1 of P14.4: the wait after those bytes was given again what was left when the reading
    began - up to twice the bound."""
    def late():
        conn = road.far.taken()
        assert asked(conn)
        road.clock.moved(BOUND - 100)
        conn.sendall(given)
        return True
    ended_at_its_bound(road, late)


def test_a_far_side_that_takes_nothing_of_what_is_sent_is_left_at_the_bound(nothing_wakes, road):
    """Each write is given what is left: a body past what the connection's two ends hold, read by nobody."""
    ended_at_its_bound(road, road.far.taken, body=b" " * (32 * 1024 * 1024))


def test_a_far_side_that_never_shakes_hands_is_left_at_the_bound(nothing_wakes, road):
    ended_at_its_bound(road, lambda: road.far.taken(shake=False))


def test_an_answer_that_comes_within_the_bound_is_taken_whole_however_slowly_it_came(road):
    """Nothing is lost between two turns: a large body sent and read back whole, its answer given in parts, each
    after more than a turn's time of the call's clock."""
    body, got = bytes(range(256)) * 4096, []

    def serve():
        conn = road.far.taken()
        head, _, data = asked(conn).partition(b"\r\n\r\n")
        while len(data) < len(body):
            data += conn.recv(65536)
        got.append(data)
        for at in range(0, len(HEAD), 9):
            road.clock.moved(2)
            conn.sendall(HEAD[at:at + 9])
        for _part in range(4):
            road.clock.moved(2)
            conn.sendall(b"x" * 1000)
    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    assert road.call(body) == (200, b"x" * 4000)
    thread.join(fx.HUNG)
    assert got == [body]


# --- the turns, and the connecting ----------------------------------------------------------------------------

class Counted:
    """A connection that never has anything: it keeps what each wait was given, and lets that time go by."""

    def __init__(self, clock):
        self.clock, self.waits, self.timeout = clock, [], None

    def settimeout(self, seconds):
        self.timeout = seconds

    def recv_into(self, _into):
        self.waits.append(self.timeout)
        self.clock.moved(self.timeout)
        raise TimeoutError("timed out")


def test_each_turn_is_given_what_is_left_and_no_more_and_the_system_s_own_word_is_no_turn_s_end():
    clock = fx.OwnClock()
    sock = Counted(clock)
    with pytest.raises(TimeoutError, match="bound of time has passed"):
        onebound.Bounded(sock, lambda: 3.5 - clock()).recv_into(bytearray(1))
    assert sock.waits == [1.0, 1.0, 1.0, 0.5] and onebound.TURN == 1.0
    with pytest.raises(TimeoutError, match="bound of time has passed"):   # past it: no wait at all
        onebound.Bounded(sock, lambda: 0).recv_into(bytearray(1))
    assert len(sock.waits) == 4

    def lost():
        raise TimeoutError(errno.ETIMEDOUT, "the system's own word")
    with pytest.raises(TimeoutError, match="the system's own word"):
        onebound.in_turns(sock, lambda: 3.5, lost)


def test_a_name_of_several_silent_addresses_is_tried_within_the_one_bound(monkeypatch):
    clock, given = fx.OwnClock(), []

    class Silent:
        def __init__(self, *_kind):
            self.closed = False
            made.append(self)

        def settimeout(self, seconds):
            self.seconds = seconds

        def connect(self, place):
            given.append((place, self.seconds))
            clock.moved(self.seconds)
            raise TimeoutError("timed out")

        def close(self):
            self.closed = True
    made = []
    places = [("192.0.2.%d" % n, 443) for n in range(1, 6)]
    monkeypatch.setattr(onebound, "socket", types.SimpleNamespace(
        socket=Silent, SOCK_STREAM=socket.SOCK_STREAM, create_connection=onebound.LIBRARY_S,
        getaddrinfo=lambda *_a: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", place) for place in places]))
    with pytest.raises(TimeoutError, match="bound of time has passed"):
        onebound.connected(("console.example", 443), lambda: 60 - clock(), most=25)
    assert given == [(places[0], 25), (places[1], 25), (places[2], 10)] and clock() == 60
    assert len(made) == 3 and all(sock.closed for sock in made)


def test_the_app_s_request_on_its_local_road_is_written_within_what_the_connecting_left(monkeypatch):
    """D-7, by reading: the write was given the whole of the call's seconds again."""
    clock, given = fx.OwnClock(), []

    class Slow:
        def settimeout(self, seconds):
            self.seconds = seconds

        def connect(self, _path):
            clock.moved(4)

        def sendall(self, _data):
            given.append(self.seconds)
            raise TimeoutError("timed out")

        def close(self):
            given.append("closed")
    monkeypatch.setattr(notice, "socket", types.SimpleNamespace(
        socket=lambda *_a: Slow(), AF_UNIX=1, SOCK_STREAM=1))
    monkeypatch.setattr(notice, "time", types.SimpleNamespace(monotonic=clock))
    monkeypatch.setattr(notice, "socket_believed", lambda *_a: None)
    monkeypatch.setattr(notice, "peer_uid", lambda _conn: 0)
    with pytest.raises(notice.NotAnswered):
        notice.ask_socket(b"state\n", folder="nowhere", seconds=5)
    assert given == [1, "closed"]
