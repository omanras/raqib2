"""One bound of time over a call's whole connection, on every system (ADR-0028 D-2, D-7): the agent's request
to the console, and the console's own calls to an output and to a provider's sign-in.

A watchdog that ends a connection from another thread (end_socket) wakes a read that waits on it on Linux.
Read on GitHub's Windows (ADR-0028 Amendments C and D): there it does not always. So the bound rests on no
waking: each wait of the connection - the handshake, each read, each write - is given what is left of its
call's bound and no more, and in turns of TURN seconds at most, after each of which what is left is read again
by the call's own clock. A far side that says nothing, that gives a few bytes late and falls silent, or that
takes nothing of what is sent, is left at the bound.

The looking up of a name is the system's own and is not ended here. The standard library alone. No clock is
read here: left, given by the call, says how many seconds are left (none: 0 or less)."""

import io
import socket

TURN = 1.0      # seconds one wait stands, at most, before what is left of the call's bound is read again
LEAST = 0.001   # seconds a wait is given, at least: 0 would be a connection that does not wait at all
PASSED = "the call's bound of time has passed"
LIBRARY_S = socket.create_connection   # the standard library's own road to a connection (connected)


def end_socket(sock):
    """ADR-0012 C-3, E-2: a call's own connection ended, both ways, from its watchdog's thread: what waits on
    it ends, where the system wakes it. By the socket object itself - one closed since has no number, and
    nothing of another's is touched; it is not closed here (its own call closes it)."""
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except (OSError, ValueError):
        pass


def in_turns(sock, left, act):
    """act(), one wait of sock: begun again after each turn that ended with nothing, until left() says that the
    bound has passed (TimeoutError). No turn is longer than what is left. A turn that ended lost nothing: a read
    that timed out took nothing, and a write is given the same bytes again."""
    while True:
        rest = left()
        if rest <= 0:
            raise TimeoutError(PASSED)
        sock.settimeout(max(LEAST, min(rest, TURN)))
        try:
            return act()
        except TimeoutError as exc:
            if exc.errno is not None:   # the system's own word of the connection (ETIMEDOUT), not a turn's end
                raise


def connected(address, left, most=None, made=None):
    """A connection to address (a name or an address, and a port). Each address the name answers with is tried
    in its turn, given what is left of the bound (and most seconds, at most): the standard library gives each
    the same seconds, and a name of several silent addresses would outlast the bound. made: another road to a
    connection in the standard library's place, called as it is called."""
    def given():
        rest = left()
        if rest <= 0:
            raise TimeoutError(PASSED)
        return max(LEAST, rest if most is None else min(rest, most))
    made = socket.create_connection if made is None else made
    if made is not LIBRARY_S:
        return made(address, given())
    fault = OSError("the name answers with no address")
    for family, kind, proto, _name, place in socket.getaddrinfo(*address, 0, socket.SOCK_STREAM):
        seconds, sock = given(), None
        try:
            sock = socket.socket(family, kind, proto)
            sock.settimeout(seconds)
            sock.connect(place)
            return sock
        except OSError as exc:
            fault = exc
            if sock is not None:
                sock.close()
    raise fault


class Bounded:
    """A connection (a socket, or TLS over one) of one call, as http.client uses it: its reads and its writes in
    turns of what is left (in_turns); everything else is the connection's own."""

    def __init__(self, sock, left):
        self._sock, self._left = sock, left

    def __getattr__(self, name):
        return getattr(self._sock, name)

    def recv_into(self, *given):
        return in_turns(self._sock, self._left, lambda: self._sock.recv_into(*given))

    def sendall(self, data):
        """Each part of data that the connection takes is a write of its own, given what is left."""
        view = memoryview(data).cast("B")
        while len(view):
            part = view
            view = part[in_turns(self._sock, self._left, lambda: self._sock.send(part)):]

    def makefile(self, mode="r", buffering=None):
        if mode != "rb" or buffering not in (None, -1):
            raise ValueError("a bounded connection is read as bytes, buffered")
        return io.BufferedReader(_Read(self))


class _Read(io.RawIOBase):
    """The reading end of a Bounded connection. The connection's own file (held) is open beside it and is never
    read: the socket is let go as the standard library lets it go, when it and every file of it are closed."""

    def __init__(self, bounded):
        super().__init__()
        self._bounded, self._held = bounded, bounded._sock.makefile("rb", buffering=0)

    def readable(self):
        return True

    def readinto(self, into):
        return self._bounded.recv_into(into)

    def close(self):
        if not self.closed:
            self._held.close()
        super().close()
