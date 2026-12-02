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

## Amendment A (the Table, 2026-12-02) - P3.4 reviewed: NEXT, fifteen findings, none high; ruled

The packet is docs/review/2026-12-02-P3.4.md; the builder's questions are
docs/review/2026-12-02-P3.4-questions.md. Ruled under D-17; each is the commander's to overrule. P3.4b fixes
what follows before the merge.

- A-1 (F-1: the second confirmation). It is taken only as the answer to the refusal that said the words: that
  refusal carries a value made from the act it refused, and the act is done only when that value comes back with
  it. No first form offers it; the way back's the same.
- A-2 (F-2, Q2: what the endpoints were handed). The installation keeps every trust it has handed to machines
  since its first endpoint - which way, and the certificate or authority it stood on; public things alone - and
  a new certificate is judged by each of them, not by today's setting alone. An installation made before this
  number counts its unit's own certificate as handed. To change the trust handed to new machines while endpoints
  are enrolled asks the confirmation, with their count. The server's own store stands in for each machine's, and
  the page says so.
- A-3 (Q1: a third way of trust; D-19). The organisation's own authority: its certificate, or several, is given
  on the page, judged (an authority's, holding now), kept, and handed to new machines as the file their agent
  trusts the console by. The console's certificate must then be one that authority signed. Without this an
  organisation whose authority no machine's store knows could not use a certificate of its own.
- A-4 (F-3, F-4, F-12: the judging). A name, a key or a certificate the library cannot read is refused with its
  reason, never an error of the page. An RSA key is of 2048 bits at least and 8192 at most. A pair in force that
  has ended, or ends within thirty days, is said - at a start, and once a day while the console runs - as a line
  with an alarm; it is still served, since no other is better.
- A-5 (F-5: an address that binds). An address of a range nothing can connect to (multicast, broadcast, the
  unspecified one given as a place to reach) is refused. The page says, before the act, that an address that can
  be listened on may still not be reached, that a wrong origin refuses every post of every page, and names the
  shell's way back.
- A-6 (F-6, Q10: forgetting). The command judges what it moves - the state's folder and the console's, whose
  they are, no link - before it moves anything, writes its note through the folder it holds and not by a path,
  and says the folder closed only where it is. It moves aside and does not remove.
- A-7 (F-7, F-8, Q11: requests and keys on the disk). One request waits at a time; a new one removes the one
  before with its key, and the page says removed. A pair's folder that no setting names is removed at a start,
  so that a key written to be tried and then refused does not outlive a death between.
- A-8 (F-9, F-10, F-11, Q3: words). Where the console's settings are there, the install's closing lines point to
  the console's page for its address and its certificate. Behind a proxy the confirmation says what is true
  there. With a provider a start's falling back is a line of the installation's record marked as an alarm and
  shown to its operators, and the page calls it that: a provider's installation has no findings of its own until
  a task gives it some.
- A-9 (F-13, F-14, Q14). The agent's words no longer name the flag that is gone; the service's default for
  Windows stays until a task of the Windows service's own. The endpoints are counted once for a page.
- A-10 (F-15: tests). Tests hold each thing the packet names as held by none.
- A-11 (Q4 to Q9, Q12, Q13). Confirmed as built: a proxy's origin rules over the console's own certificate, and
  what does not fit falls back to the unit's whole; the end asked on the page only where the unit says it starts
  it again; the handshake through memory, of the very context put in force; force by the server's own context;
  the host judged by the library's own check; every certificate of a chain holding a day more; the page read by
  an organisation's analysts and auditors, who can act on nothing there; the alarm for rules changed by another
  once for each change of its words.
- A-12 (GitHub's Windows). The tests of the installation's settings are the server's, of a file's mode and of a
  real console: collected on Linux alone, said by the gate where it is not Linux. Not measured: the unit
  starting the service again after it ended itself; the closed folder under the unit's own hardening; the
  command of forgetting run as root; a real authority's certificate; a browser.

## Amendment B (the Table, 2026-12-02) - P3.4b landed

- B-0 (P3.4b's questions). Confirmed as built: with no endpoint enrolled nothing is asked; a trust joins the
  kept list at each change while endpoints are enrolled, sixteen at most; the confirmation's value, made from
  the act and what it was judged on, good for a quarter of an hour, ended by a restart, the key asked again; an
  authority judged for the certificate's first name, and a pair outside the authority in force refused, not
  asked; the daily saying a finding of its own kind; the unspecified address taken to listen on and refused as a
  place to reach; forgetting judging the folders and not whose the state is; the engine's folder itself said
  once, and what is wrong beneath it mended by the return to the catalog; the fault waits of the sixteen newest
  words. Carried and said: a line owed in the endpoint's record and the day of the last saying are kept in
  memory alone and lost at a restart; a connection the library closes by itself inside a failed handshake is
  closed outside the request's lock.
- B-1 (the fixes are read once more). P3.4b was not reviewed again by itself. The reviewer of the next task
  reads the confirmation's value, the trusts kept and judged, the authority's way, and, on the endpoint, the
  link at the engine's folder and the bound's lock.
- B-2 (measured, and not). On Linux, by tests with a real console on loopback: a certificate changed while it
  serves; a pair that does not serve refused; a start that cannot load its pair, or listen, falling back and
  saying so. Not measured: the unit starting the service again; the folder under the unit's hardening;
  forgetting run as root; an authority that is not the tests' own; a browser; any of it on a machine of the
  field.

## Amendment C (the Table, 2026-12-02) - the fixes of P3.4b, read with P4.1's review (B-1); ruled

The packet is docs/review/2026-12-02-P4.1.md, its part two. One finding is a fault of 0.17.0 as merged, and is
said as that in the next number's changelog. P4.1b fixes what follows.

- C-1 (G-1: the confirmation on the page). In 0.17.0, with endpoints enrolled, the page's form of confirmation
  for a new certificate (either way) posts a word the page refuses: only the way back can be confirmed there.
  The confirmation carries the page's own word for the act, and a test posts the form as the page gives it.
- C-2 (G-2). A confirmation's value is good once, and the count of endpoints it spoke of is in what it is made
  from.
- C-3 (G-3, G-4). Past the bound of trusts kept, the change is refused and said; none is dropped. A settings
  file that its own reader would refuse is not written.
- C-4 (G-5). The authority's way is offered to new machines only where it covers the certificate served now.
