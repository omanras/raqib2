# ADR-0013 - the installation's settings on the console

The Table, 2026-12-02. Decisions D-2, D-17, D-19, D-20; CLAUDE.md rules 4, 7, 11; ADR-0003 (B-3, B-10), ADR-0005,
ADR-0007, ADR-0008, ADR-0012 (decisions 2 and 10, Amendment C-4).

## Context

D-20 asks that no setting of the product need a shell on the server once it is installed, and D-19 that each
organisation use a certificate of its own, set by its administrator. After ADR-0012 three settings still need
the shell: the console's certificate and its key, its address and port, and the proxy it stands behind. They are
given to `install-server.sh` and stand as arguments of the service's unit.

Each of the three can lock everybody out: a certificate no browser or endpoint takes, an address nothing listens
on. A shell could always mend that; a page that broke the console cannot mend it. So each is judged before it is
kept, tried before it takes force, and has a way back that needs no page.

The endpoints matter most here. Each holds the console's address and what it trusts the console's certificate
by, given when it was installed. A new certificate that trust does not cover, or a new address, silences every
endpoint at once - and the console does not send trust to endpoints: ADR-0012's decision 2 keeps what an
endpoint trusts out of anything a server can send.

## Decisions

1. Whose. These are the installation's settings, not an organisation's. Where there is a provider they are its
operators'; where the installation holds one organisation alone they are its administrator's. Each change is a
guarded act and a line in the installation's record (in the organisation's, where the installation has no record
of its own). A customer of a provider neither sees nor sets them.

2. The certificate, two ways (D-19). On a page of the console. The first way: the console makes a key and a
request for a certificate, with the names the administrator gives; the key stays on the server and is never
shown; the administrator takes the request to the organisation's own authority and brings back the certificate
and its chain. The second way: a certificate, its chain and its key that the organisation holds already, given
on the page. The page says which is the more careful.

3. Judged before it is kept. By the `cryptography` library the server holds already, never by code of ours where
it can judge: the key is the certificate's; the chain is in order; the certificate holds now and for a day more
at least; the key is RSA of 2048 bits or more, or an elliptic key of P-256 or P-384; its names are read and
shown. A certificate that does not name the host the administrator's own browser reached the console by is
refused, unless the administrator says in words, in the guarded act, which of its names the console will be
reached by. What is refused is said with the reason and nothing is kept.

4. Where it is kept. In a folder of the server's state, closed to all but the service, outside the database, so
that no copy of a database holds a key. The key is never shown again, and is in no log, record or error. The
certificate before it is kept beside it, one back.

5. How it takes force, and the way back. Tried first: the server makes a TLS handshake with itself over the new
pair, in its own process, and a pair that does not serve is refused. Then it takes force for new connections
without a restart, where the server's own TLS allows it, and otherwise at the service's next start, which the
page says. A start that cannot load the pair kept starts with the one before, and failing that with the unit's
own, and says so in a finding that carries an alarm: no page leaves a console that does not start. A way back on
the page puts the one before in force again.

6. What the endpoints trust (rule 4). Before the act the page says how many endpoints are enrolled and what
trust the console has been handing to new machines, and judges the new certificate by that trust. Where the
trust does not cover it, the act asks a second confirmation that says in words what follows: the endpoints will
not hear this console until each is given the new trust, by the agent's own command on the machine or by
installing again, and each will be shown silent. The trust handed to new machines is set on the same page. The
console sends no trust to an endpoint.

7. The address, the port and the proxy. Set on the page and judged as `server run` judges them: an address
beyond loopback only under a certificate; the proxy's origin only for a console on loopback. They take force at
the service's next start; the page offers that start, by the service ending itself so that the unit starts it
again, and says it. At a start the console's settings rule over the unit's arguments, said in the log; where the
new address cannot be listened on, the server listens on the one before and writes a finding with an alarm. The
page says, before the act, that every endpoint holds the console's address, with their count.

8. The shell remains a way back. One command of the server's own forgets the installation's settings made on the
console, so that the unit's arguments rule again; the page names it. The two settings that stay the shell's for
good are as ADR-0012's decision 10 says.

9. Two small things carried here. An endpoint that says its engine's rules were changed by another (ADR-0012
C-4) is a finding of the console's with an alarm, once for each time it is said. The agent's `--policy` word,
which no longer sets anything, is taken out of its command line. The policy's own stop keeps the kind it has on
the wire: its words say what it is, and a kind of its own would be refused by every server before this one.

10. One task, and what is measured. P3.4 builds all of it; it is the server's, and the server is Linux's. Its
tests run a real console on loopback: a certificate changed while it serves, and the next handshake showing the
new one; a pair that does not serve refused; a start with a pair that cannot be loaded falling back, said; an
address that cannot be listened on falling back, said. Not measured: a real authority's certificate, a browser,
a fleet of endpoints losing and regaining their console.
