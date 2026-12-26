# ADR-0022 - single sign-on by OpenID Connect: an organisation's own provider

The Table, 2026-12-14, from a read-only designer's draft. Decisions D-1, D-2, D-10, D-11, D-17, D-19, D-20;
CLAUDE.md rules 4, 7, 8, 10, 11; docs/ROADMAP.md Phase 4 ("Single sign-on (OIDC, SAML); the roles in full");
docs/THREAT_MODEL.md T-6, T-7, T-9, T-13, T-14, T-18; ADR-0003 (A-3, B-1, B-2, B-7, B-10), ADR-0008 (decisions
1, 2, 6; A-3, A-4, A-5), ADR-0011 (decision 6, A-2, A-4, C-2), ADR-0013, ADR-0019 (A-4).

## Status

Accepted by the Table under D-17; every decision is the commander's to overrule. Decisions 11 (local passwords
refused while single sign-on is on), 12 (accounts made first) and 16 (the console's own second factor still
asked) are named as his first: each costs his people a step. Built as P9.1. No real provider and no real browser
is measured (see below).

## Context

Today a person signs in to the console by `name@suffix` and a password, with the console's own second factor
where it is on (ADR-0008). An organisation that already holds its people in an identity provider must make and
remove each of them again on the console, and a person who leaves the organisation keeps the console until an
administrator remembers. This task lets an organisation's administrator set, on the console (D-20), the
organisation's own OpenID Connect provider, so that its people sign in through it, and their role on the console
follows a claim the provider sends. For the first time the console makes calls at sign-in to an address an
administrator typed (T-7, T-11): that is designed here as an outbound road of its own, bounded as the output is.

## Measured before ruling (read in the code; nothing run)

- Signing in. raqib2/server/web.py `Console.sign_in`: one form, `name@suffix` and the password; `signed_name`
  splits the suffix; `store.tenant_signing(suffix)` is one read whatever is found; `counted` (store `attempt`)
  counts before the password is looked at; a name not known costs `DUMMY_SALT`'s digest; every failure is the
  one `words.SIGN_IN_REFUSED`. `sign_in_code` takes the second factor on a pending session (`CODE_MOST`).
- Cookies. `Console.set_cookie`: every cookie is `SameSite=strict`, `HttpOnly`, `Secure` and `__Host-` under a
  certificate or an origin. A strict cookie is not sent on a navigation that comes from the provider's site, so
  the return from the provider cannot be bound by any cookie the console sets today.
- Headers. `HEADERS`: `form-action 'self'`. A form posted to the console that is answered by a redirect to the
  provider may be stopped by the browser under that directive (browsers differ; not measured). `check_post`
  refuses a post whose `Sec-Fetch-Site` is not same-origin: a provider's `form_post` answer would be refused.
- Logging. The ASGI wrapper logs a method and a path of `PATHS` alone, uvicorn's access log is off (`serve`,
  `access_log=False`): a query string - the provider's code and state - is never written to the log today.
- Guarded acts. `Console.guarded`: the own password digested again, and the code where the factor is on, counted
  as a sign-in. Every guarded act of every page calls it, and nothing else stands in its place.
- Sessions and roles. `Console.bind` and store `session`: the role is read from the account's row at each
  request, so a role changed in the row takes force at the next request. `SESSION_IDLE` 30 minutes,
  `SESSION_MOST` 12 hours, ten sessions an account (B-10). `ROLES` are three; `CAN` is the one list.
- Accounts. store `ACCOUNTS` requires `kdf`, `salt` and `digest`; store and web have `account_add`, `factor_off`
  and `tenant_factor`, and no change of an account's role and no removal of an account at all. web
  `account_name_problem` refuses `@` in an account's name (ADR-0008 A-4); a provider's names usually hold one.
- Sealing. `Console.seal_as` / `unseal_as`: Fernet under the server's key, bound to an owner list; the output's
  token is sealed under `[tenant, output.OWNER]` (`"@output"`, a name no account can have).
- The outbound road. raqib2/server/output.py `https_post`: POST alone; one deadline (`CALL_SECONDS` 15) with a
  watchdog through the handshake; `ANSWER_MOST` 4096 bytes; a redirect is an answer, never followed. `resolve`
  and `address_refused` judge each address at each call and connect to the address judged (ADR-0011 A-4, C-2):
  loopback, unspecified, link-local, this network and the server's own refused always; private ranges only in an
  installation of one organisation or where an operator allowed it (`output_private_ok`). `context_of`: TLS 1.2
  at least, the system's store or a PEM trust judged by `trust_judged`; nothing turns the check off. Tests lift
  the loopback refusal for their stand-in by replacing `REFUSED_ALWAYS` (tests/test_output.py).
- The secret asked again. store `output_set` raises `SecretNeeded` on a change of address, kind or trust with no
  secret (ADR-0019 A-4); web `output_page` says `OUTPUT_SECRET_AGAIN`.
- Findings. store `console_finding` takes only the kinds `CONSOLE` and `CONSOLE_ENDING`; a finding with an alarm
  of an organisation leaves by its output (ADR-0019).
- The store. `VERSION` 12; `move` and `STEPS` alone move it; no step has ever altered a table - each makes new
  tables (ADR-0019 put the output's form in `OUTPUT_FORM` beside `OUTPUTS`). raqib2/server/copy.py carries
  `ORDER`'s tables, says what it does not carry, and brings outputs in off.
- Dependencies. pyproject.toml `server`: `cryptography==50.0.2` and no library of JOSE or of OpenID Connect.

## Decisions

- 1 (what single sign-on is). An organisation may have one OpenID Connect provider, set by its administrator on
  the Settings page. After it is on, the organisation's people sign in through it by the authorization code flow
  with PKCE (S256), the console a confidential client. No implicit or hybrid flow; the answer is taken in the
  query (`response_mode=query`), never `form_post` (`check_post` refuses it, rightly). The scopes asked are
  `openid` and those the administrator ticks from a fixed list (`profile`, `email`) and at most one more word of
  plain characters; never `offline_access`. No access token and no refresh token is kept or used; the ID token
  is read, judged and dropped. No userinfo call: what the ID token does not hold, the console does not know.
- 2 (the setting, and who sets it). Issuer, client id, client secret, the trust (the system's store, or the
  organisation's own authority as PEM, judged by `trust_judged`), the claim that names a person, the claim that
  carries groups (none by default), the role table, and on or off. Set by an organisation's administrator - a
  provider's operator only while entered as its administrator, as the output - by a guarded act; each change one
  line of the organisation's record, holding no secret. Its own entry of `CAN`, `sso_set`. Turning it on, and a
  change of the issuer, are also a finding with an alarm of a new kind (`SSO_CHANGED`), so that the
  organisation's SIEM sees it as it is written (T-7: a taken administrator's quietest backdoor is a provider of
  their own).
- 3 (the secret). The client secret is sealed with the server's key under `[tenant, "@sso"]`, as the output's
  token is; shown never again; in no log, record line, error, page, copy in the clear, or answer kept. A console
  without the server's key says that single sign-on cannot be set, and why. A change of the issuer, of the
  trust, or of any endpoint the console will call is refused unless the secret is entered again in the same act
  (ADR-0019 A-4), and the words say why: the secret goes only to the token endpoint it was entered for.
- 4 (discovery, confirmed by a person). On setting, the console fetches
  `<issuer>/.well-known/openid-configuration` once and shows what it found, in the console's own words: the
  issuer as the document says it, and the authorization, token and keys addresses. The document's `issuer` must
  equal the issuer set, byte for byte; each address must be https and judged (decision 7); the signing
  algorithms offered must include RS256 or ES256. Only then may it be turned on; what is kept is the confirmed
  addresses, not the document. The server's timer fetches it again once a day: an address that changed is not
  taken - the old ones serve on, and a finding with an alarm says so - until an administrator confirms the new
  ones with the secret entered again.
- 5 (from a name to its provider, and what a stranger learns). The sign-in page asks the name first, in every
  installation that holds this version, so that the page's shape says nothing of any organisation's setting.
  `Continue` reads the suffix alone, by `tenant_signing` as today, and no account. Where that suffix's
  organisation has single sign-on on, the person is led to its provider; otherwise - a suffix not known, one
  without single sign-on, or `provider` - to the password page as today, with the name carried in the form, at
  one cost. No outbound call is made at this step: the authorization address is the one confirmed and kept.
  Told to whoever types a suffix: whether that suffix's organisation signs in through a provider, and that
  provider's authorization address (the browser goes there; nothing can hide it). Not told: whether any name is
  held (the console reads no account before the provider has vouched); whether a suffix without single sign-on
  exists; anything of another organisation. No timing of one organisation's provider reaches another's page:
  the start reads the store alone, and the calls of decision 7 run per organisation, each with its own bounds.
- 6 (the road there and back). The start is a page of the console's own: a link and a refresh of no delay to
  `/sign-in/oidc/start`, never a redirect from a posted form (`form-action 'self'`). The start makes a pending
  row - tenant, purpose, the digests of `state` and `nonce`, its making - and a binding cookie of its own,
  `SameSite=Lax`, `HttpOnly`, `Secure`, path `/sign-in/oidc`, ten minutes, holding the row's value and the PKCE
  verifier; the database holds no value that would finish a sign-in. The return, `/sign-in/oidc/back`, takes
  the row by the cookie, the state by its digest in constant time, once; an `iss` in the answer must equal the
  issuer (RFC 9207), and must be there where the document says the provider sends it. The redirect address is
  one for the installation, from its origin (`--origin` or ADR-0013's address) and never from a request's Host;
  without https there is no single sign-on. The return ends the earlier session, makes a new one, and answers a
  page of its own that leads to `/fleet` (a strict cookie may not be sent on a redirect begun at another site;
  browsers not measured). The provider's `error` is shown only as fixed words chosen by its code from a short
  list; its description is never shown, logged or kept.
- 7 (the outbound road). One function beside `https_post` - the same deadline, watchdog, address judged at each
  call, no redirect, `context_of` - generalised to GET and to a bound of bytes given by the caller: discovery
  and keys 64 KiB, the token's answer 32 KiB, 10 seconds each. At most two calls at once per organisation and
  eight in the installation; the rest wait their turn or are refused in fixed words. The token endpoint and the
  keys address are judged as an output's address is, private ranges by an allowance of their own that a
  provider's operator gives per customer (`SSO_PRIVATE`), off by default. The authorization address is the
  browser's, never called by the server, and must be https. The keys are kept in the process, per organisation,
  for one hour; a key id not known fetches them again at most once in five minutes per organisation, and in
  between the sign-in is refused in fixed words: a stream of tokens with unknown key ids makes one call in five
  minutes, not one each. Of an answer, only what is parsed is ever shown, in the console's words; no body is
  shown, logged or kept whole, and errors are of a fixed list (no connection, TLS not trusted, timed out, not
  JSON, too large, refused by status), the status number with them.
- 8 (what a taken administrator could reach). With this road a taken administrator account makes the server ask
  an address it chose: from the server's own network place, over https, GET of one fixed path, then whatever
  addresses that answer names. Bounded by: https alone; loopback, link-local, the server's own and this network
  refused always; private ranges only in an installation of one organisation or by an operator's allowance; the
  guarded act; the record's line and the finding that leave as written; no body shown; errors of a fixed list;
  ten fetches an hour per organisation from the page. Left, and said: an https service on a private network that
  the allowance admits can be told open or closed by the error's kind; that is the price of letting an
  organisation's provider live inside its own network.
- 9 (the ID token, verified whole). The token is at most 16 KiB, three parts of strict base64url, a header and a
  payload of JSON objects with no key twice. Its algorithm is the one the console's list gives the key: an RSA
  key of 2048 to 8192 bits verifies RS256 alone, an EC key on P-256 ES256 alone; the header's `alg` must equal
  it; `none`, every HS algorithm and every other is refused before any key is looked at. The key is found by
  `kid` among the kept keys whose `use` is `sig` or absent and whose `alg`, where given, agrees; a header with
  `crit`, `jku`, `x5u` or `jwk` is refused, and nothing it names is fetched. Then: `iss` equal to the issuer;
  `aud` holding the client id, and where it holds more than one, `azp` equal to it; `exp` after now and `nbf`,
  if given, before it, with 60 seconds of skew; `iat` within 60 seconds ahead and ten minutes behind; `nonce`
  equal by its digest; `sub` a string of at most 255 bytes. Any failure: fixed words, a record line by its kind.
- 10 (with what code). By `cryptography`'s primitives and a small reader of ours, not by a new dependency: the
  reader splits and decodes the three parts and judges the header and claims; the signature is the library's
  (`RSAPublicNumbers`, `EllipticCurvePublicNumbers`, PKCS#1 v1.5 with SHA-256, ECDSA with SHA-256 after the raw
  64-byte r||s is turned into DER by the library's own `encode_dss_signature`). No cryptography of ours. The
  sides: a JOSE library at an exact version brings tested claim checks but a new dependency (T-14), and
  algorithm-confusion faults have been found in such libraries where the caller's list was loose; ours keeps
  the list in one place and every branch under test, and its risk is a fault in our parsing. The more careful
  way is ours, held to the published examples of RFC 7515 (RS256, ES256) and RFC 7517 and to a refusal test
  for each branch. Open choice A gives the other side.
- 11 (break-glass). An organisation with single sign-on on always keeps at least one, and at most three,
  break-glass accounts: administrators with a password and a confirmed second factor, marked so on the Accounts
  page. Single sign-on cannot be turned on without one; the store refuses, in the same write, any act that would
  leave none - a mark taken away, a factor turned off or reset, a role lowered. They sign in at
  `/sign-in/local`, a page that is the same in every installation and for every suffix, by password and code as
  today. Each such sign-in while single sign-on is on is a record line and a finding with an alarm
  (`SSO_LOCAL`), which leaves by the output. While it is on, every other local password of that organisation is
  refused at `/sign-in/local` with the one answer (the careful side, named for the commander); passwords are
  kept, not cleared, so turning single sign-on off - a guarded act of a break-glass administrator - gives them
  back. The cost: a person the provider does not hold (a contractor, a service desk) cannot sign in while it is
  on.
- 12 (accounts and the person). An account is made first by an administrator, as today, marked to come by the
  provider, and given the provider's name for that person (the claim value, which may hold `@`) beside the
  console's account name (which may not). At the first sign-in through the provider the account is bound to the
  token's `iss` and `sub` for good; afterwards it is found by them alone. A token whose name claim names an
  account bound to another `sub` is refused, recorded and an alarm: a name reassigned at the provider never
  inherits an account. An account that comes by the provider has no password anyone knows (a digest of random
  bytes, as `ACCOUNTS` requires a digest). Made at first sign-in (just in time) is open choice B.
- 13 (roles from the provider). The administrator names a claim (top-level, or a path of at most three plain
  parts; none by default) and writes a table: a value, compared exactly, to one of `ROLES`. At each sign-in the
  values the claim holds (a string or a list of strings; at most 500 read) are matched; the highest role matched
  is written to the account's row, and a change is a record line; no match gives no entry, in fixed words
  ("your organisation's sign-in vouched for you; this console gives you no role here; ask its administrator"),
  and the account's sessions are ended. With no claim named, every account comes with the role the
  administrator gave it. A claim that the provider moved elsewhere (a reference instead of values, as large
  group sets are sent) is no match, said as that. This needs the store's first change of an account's role:
  `account_role_set`, one write, recorded; "the roles in full" otherwise stay for their own task.
- 14 (removed at the provider, changed at the provider). No token of the provider is kept, so the console learns
  of a change only at a sign-in. A person removed at the provider keeps an open session at most to its end: 30
  minutes idle, and a bound of eight hours for a session that came by the provider (shorter than the twelve of a
  local one). A role changed at the provider takes force at the next sign-in. An administrator can end an
  account's sessions at once on the Accounts page (recorded). A re-check by `prompt=none` is open choice C.
- 15 (guarded acts for a person who came by the provider). In place of the password: a fresh sign-in at the
  provider. The act's page offers a link that starts the road of decision 6 with `prompt=login` and
  `max_age=0`, purpose `fresh`, and the act's name from the fixed list of guarded acts. The token must carry the
  session's own `sub` and an `auth_time` no earlier than the start, less the skew. Then the session holds one
  mark for that act, five minutes, spent by `guarded` once; the console's own code is asked beside it where the
  factor is on. A provider that sends no `auth_time` or an older one has not honoured the request: the act is
  refused in fixed words that say so, and the way left is a break-glass administrator. What is typed into an
  act's form is not carried across the provider; the page says to confirm first.
- 16 (the second factor). The console's own second factor is still asked of a person who came by the provider
  wherever it is on or the organisation requires it (ADR-0008 decision 6), and always of an administrator. The
  provider's `amr` and `acr` are not read: their values are not alike across providers. The careful side, named
  for the commander: it stands against a taken provider account and against the provider's own administrators,
  who can sign in as anyone; it costs a second code at each sign-in. Open choice D gives the other side.
- 17 (the provider's operators). An operator signs in as `name@provider` on the password page, always; never
  through any customer's provider. Entered as a customer's administrator, an operator's guarded acts ask the
  operator's own password and code as today. The provider's own single sign-on is not in this task.
- 18 (sessions stay the console's). The session is the console's cookie and row, its bounds as decision 14,
  ended at sign-out. Signing out of the console does not sign out of the provider; the sign-out page says so in
  words.
- 19 (one tenant). Each organisation's setting, secret, keys, pending rows, calls and counts are its own, read
  under its tenant first; the keys in the process are kept by tenant id; no word, log line or error holds one
  organisation's issuer, client or claims while serving another; a failure of one provider slows no other's.
  Starts are counted by source and by suffix as sign-ins are (B-1, B-2), and pending rows are bounded per
  organisation (500 live) and swept after ten minutes.
- 20 (the store's thirteenth form). Moved to by `raqib2 server upgrade-store` alone; new tables only, nothing
  altered: `SSO` (the setting, the sealed secret, the confirmed addresses, the claims, on or off, when
  confirmed), `SSO_ROLES`, `SSO_PRIVATE`, `ACCOUNT_WAYS` (an account's way - local, break-glass, provider - its
  provider name, and its bound `iss` and `sub`), `SSO_PENDING`, `SSO_FRESH`. The step says it. A store moved is
  the same as one made fresh at thirteen.
- 21 (the copy). A copy carries the setting with its sealed secret, the role table, the allowance and the
  accounts' ways and bindings; it does not carry pending rows, fresh marks or keys, and says so. Single sign-on
  arrives off, as an output does: the copy's console may stand at another address than the one registered at
  the provider, and a break-glass administrator turns it on again, which confirms the addresses anew.

## Not in this task

SAML: it needs XML signatures and canonicalisation, and their known wrapping faults, which the standard library
does not give and `cryptography` does not cover - a dependency (a C library of XML security, or a large Python
one) and a threat entry of its own; OpenID Connect reaches the providers most organisations hold. Back-channel
and front-channel logout; SCIM; the userinfo endpoint; `private_key_jwt` and mutual TLS for the client
(open choice E); refresh tokens; the provider's own single sign-on for its operators; an API token made by a
person who came by the provider beyond what `guarded` allows; account removal and "the roles in full" (decision
13 adds the one change of role it needs); a provider's issuer that is a template (a multi-tenant "common"
issuer is refused, since `iss` must equal what is set).

## Measured and not measured

To be measured here, on SQLite and PostgreSQL, in process: a stand-in provider in the test process, over the
loopback with TLS and a certificate made for the test (the loopback refusal lifted for it as
tests/test_output.py does, and a test holding that it is refused otherwise): discovery, keys, the token
endpoint, RS256 and ES256 tokens it signs, every refusal of decisions 6, 9 and 13, keys turned over, a stream of
unknown key ids, two organisations alike. NOT measured, and said in README and on the Settings page: Microsoft
Entra ID, Okta, Keycloak, Google, AD FS, Auth0, and every other real provider; any real browser's handling of
the strict and lax cookies, of `form-action` and of the refresh. Most likely to differ among real providers: the
shape of the groups claim (ids or names, a list or a string, a path for Keycloak's roles, a reference instead of
values past a size); whether `prompt=login` and `max_age=0` are honoured and `auth_time` sent; when keys turn
over and how long the old stay; clock skew; whether `iss` is sent in the answer; which client authentication is
offered; trailing slashes in an issuer.

## For the builder

Files likely touched: raqib2/server/sso.py (new: the setting judged, discovery, the keys, the token reader, the
claims); raqib2/server/output.py (the outbound call generalised, `https_post` kept on it); raqib2/server/web.py
(the name-first page, `/sign-in/oidc/start`, `/sign-in/oidc/back`, `/sign-in/local`, `guarded` for a provider's
person, `CAN["sso_set"]`, Settings and Accounts, `PATHS`); raqib2/server/store.py (thirteenth form, the tables,
`account_role_set`, the break-glass count held in one write, `console_finding`'s two kinds);
raqib2/server/copy.py; raqib2/server/words.py; raqib2/cli.py (the step's words); templates; README.md;
tests/test_sso_*.py.

The tests' claims (each can go red):
- A token whose header says `none`, HS256, RS512 or ES256 over an RSA key is refused before any key is used.
- RFC 7515's published RS256 and ES256 examples verify with the reader; one byte changed in each part does not.
- A token with `iss`, `aud`, `azp`, `exp`, `nbf`, `iat` or `nonce` each wrong by one is refused, and each at
  the edge of its skew is taken.
- A header with `crit`, `jku`, `x5u` or `jwk` is refused and no call is made to anything it names.
- Two hundred tokens with unknown key ids in a minute make at most one call to the keys address.
- A return without the binding cookie, with another browser's cookie, with a state used once, or after ten
  minutes is refused with the one answer and no call to the token endpoint.
- A suffix not known and a suffix without single sign-on give byte-equal pages by the same store reads, and no
  account is read at `Continue`.
- No query string, code, state, token, secret or provider description appears in any log line, record line,
  page or kept answer (marked values looked for).
- A change of the issuer, trust or an endpoint without the secret is refused and nothing changes; with it, the
  record line holds no part of the secret.
- An address of loopback, link-local or the server's own for discovery, token or keys is refused; a private one
  is refused in a provider's installation without the operator's allowance.
- A redirect from the stand-in is not followed; an answer past its bound is cut and refused; a silent stand-in
  ends at the deadline.
- Turning single sign-on on with no break-glass account, or any act leaving none while on, is refused in one
  write.
- A break-glass sign-in while on writes a record line and a finding with an alarm; another local password is
  refused with the one answer.
- A person matched by no row gets the fixed words and no session; a row changed at the stand-in changes the role
  at the next sign-in and not before.
- A token naming an account bound to another `sub` is refused and is an alarm.
- A guarded act by a provider's person without a fresh mark is refused; a token with no `auth_time` or one older
  than the start makes no mark; a mark is spent once and only for its act.
- An operator typing `name@provider` never reaches the provider's road.
- The thirteenth form moved from the twelfth equals one made fresh; a copy arrives with single sign-on off and
  carries no pending row.
- Organisation B's pages, errors and logs hold nothing of organisation A's setting; A's silent provider does not
  delay B's sign-in.

## Ruled on the draft's open choices (the Table, under D-17)

- A: the token is read by a small reader of ours on `cryptography`'s primitives, held to the published examples
  and to a refusal test for each branch (decision 10). No dependency is added.
- B: an account is made first by an administrator (decision 12). Made at first sign-in is not built.
- C: a session that came by the provider runs to its end, eight hours at most, and an administrator can end an
  account's sessions at once (decision 14). The hourly re-check is the more careful side and is NOT taken: no
  provider and no browser is measured here, and a re-check that a provider answers differently would sign people
  out or be trusted where it does not work. Said in README; the commander's to overrule, and to be taken up when
  a real provider is measured.
- D: the console's own second factor is still asked (decision 16).
- E: a shared client secret, sealed (decision 3). `private_key_jwt` is the more careful side and is NOT taken in
  this task: not every provider offers it, and none is measured. Said; a later task's.
- F: the name is asked first in every installation (decision 5).

## Amendment A (the Table, 2026-12-14) - P9.1 reviewed: REDO, seven findings that must be fixed; ruled

The packet is docs/review/2026-12-14-P9.1.md; the builder's questions are
docs/review/2026-12-14-P9.1-questions.md. P9.1 landed as 454cd31: the gate green both ways by the builder's word
(1631 on SQLite, 1911 on PostgreSQL); GitHub is not running (ADR-0015 D-0). Ruled under D-17; each is the
commander's to overrule. P9.1b fixes what follows; its fixes are read with the next task's review. Part two is
of P8.1b (ADR-0021 Amendment A), whose fixes this review read.

- A-1 (F-1, must: a fresh sign-in is a sign-in). The return of a fresh sign-in judges the roles claim by the
  table exactly as a sign-in's return does, before any mark is made. No match ends the account's sessions and
  makes no mark. A role that changed is written, by `account_role_set`, before any mark, and the act that asked
  is then judged by the role as written. A test lowers a person at the stand-in between the sign-in and the
  fresh one.
- A-2 (F-2, must: break-glass is judged, never read off a mark). `/sign-in/local` lets in, while single sign-on
  is on, only an account that passes the one test the store counts break-glass by: the mark, the administrator's
  role, a confirmed second factor. The test is one function used by both. Taking the second factor or the
  administrator's role from a marked account takes the mark in the same write, and is refused where it would
  leave none. No session of a break-glass sign-in is whole before the second factor's code.
- A-3 (F-3, must; Q-11: one answer at one cost). While single sign-on is on, a right password that is refused
  costs what a wrong one costs: the same reads, the same counted try, the same writes, and no line of its own.
  The record line of Q-11 is taken out. A test holds that the store's writes of the two are equal.
- A-4 (F-4, must; Q-1: the RFC's printed examples). RFC 7515's A.2 and A.3 are verified as printed, by the
  reader's own function of signature, and one byte changed in each part of each fails. The values are filed in
  docs/review/2026-12-14-P9.1-rfc7515-examples.md, each checked by the Table to verify before it was filed. An
  ES256 signature of 63 or 65 bytes, and one in DER form, are refused by a test.
- A-5 (F-5). The public start makes the same reads of the store whatever the suffix: one that does not exist,
  one without single sign-on and one with it cost the same until the answer, held by a test of the reads.
- A-6 (F-6; Q-7: a sign-in passes what its start counted). Q-7 is changed. The pending row holds what its start
  counted, and a return that signs in passes each of them, as a password's success passes its counts (ADR-0020
  B-1, B-2). The fixture that raises the free tries is taken off the console's tests but where a test says why
  it needs it; a test signs twelve people in from one source in a row with no wait.
- A-7 (F-7: the return before its first write). The binding cookie carries the server's own seal, read before
  any read or write of the store; one without it is the one answer and writes nothing. A return is counted by
  its source before its first write, as a try is. A cookie that names no organisation, and two returns of one
  state at once, are the one answer on both databases: no fault leaves the handler.
- A-8 (F-8: the name claim). There is no default name claim: the administrator names it at the setting, and the
  page says, beside it, that it must be one the provider vouches for and a person cannot change. Where it is
  `email`, the token's `email_verified` must be true. The first binding of an administrator's account is a
  finding with an alarm that names the account, never the subject. README says all three. Taken under D-17.
- A-9 (F-9). One bound for `sub`, 255 bytes, in the reader and the store (the thirteenth form is changed in
  place: P9.1 was never merged or given a number). A subject refused for its form, a name bound to another
  subject, and two first sign-ins of one name at once are each recorded by a kind of their own; the last two
  raise the alarm.
- A-10 (F-10, F-12, F-14; Q-8, Q-9: who turns it off, and what ends). Turning single sign-on off, or changing
  its issuer, is a guarded act of a break-glass administrator in a session made at `/sign-in/local`, and of no
  one else at the console: not a provider's person, not a local session opened before it was turned on, not an
  entered operator. Turning it on ends every session of the organisation but the one that did it; turning it off
  or changing the issuer ends every session a provider made. The way out of Q-9's dead end is one command at the
  server's own machine, `raqib2 server sso-off`, for one organisation: it turns single sign-on off, ends the
  provider's sessions, and writes a record line and a finding with an alarm; README names it. `factor-reset`
  stays refused. After an issuer's change an account stays bound to the old issuer and is refused until an
  administrator unbinds it, one account at a time, by a guarded act of its own, recorded. Taken under D-17.
- A-11 (F-11; Q-14: a provider's silence, rule 4). Q-14 is changed. A failed daily fetch is a line in the
  organisation's own record. Two in a row are a finding with an alarm, once, until a fetch succeeds, which is
  recorded. The Settings page shows the last check's time and its word.
- A-12 (F-12: said). README and the Settings page say: no hourly re-check - a person taken out at the provider
  keeps a session to its end, eight hours at most, taken under D-17 not on the careful side and the commander's
  to overrule; a shared secret, not `private_key_jwt`, the same; what A-10 ends and does not; the command of the
  dead end; the unbinding after an issuer's change; that a header without `kid` is refused and that a claim's
  name is a plain path (Q-2, Q-13), as differences a real provider may show.
- A-13 (F-15: a change that changes who gets in). Every change of the setting that can change who gets in is a
  finding with an alarm: the issuer, the client's id, the trust, the confirmed addresses, the name claim, the
  roles claim, and each row of the role table, added, changed or taken out.
- A-14 (Q-5: a mark is for one act). Q-5 is changed. A fresh sign-in's mark names its session, its organisation
  and the one act it was asked for, by the act's own name; it is spent once and serves no other act of the same
  page. Tests give a mark to another act, another session and another organisation.
- A-15 (F-13, F-16, F-17 and the tests). F-13: the road's rule of addresses stays the output's one rule,
  unchanged here; it is the Table's for T-11. F-16: a provider's error is recorded under a kind of its own.
  F-17: the stand-in refuses a token call whose client's authentication is wrong; a test holds the Basic form
  and the posted form, each with the unsealed secret. Each line of the packet's "PART ONE tests" is mended: the
  refusals of `crit`, `jku`, `x5u`, `jwk` through the return with no call made; 200 unknown kids through the
  return; pages searched for code, state and token; issuer and endpoint without the secret at the console; the
  break-glass record line; `not before`; the moved form equal to a fresh one by its columns on PostgreSQL; the
  copy on both databases; what was built and has no test.
- A-16 (the builder's other questions). Q-2, Q-3, Q-4, Q-6, Q-10, Q-12, Q-13, Q-15, Q-16, Q-18, Q-20: confirmed.
  Q-17: confirmed, with A-15. Q-19: with A-15.
- A-17 (part two, G-1, must: the word beside the proof). Wherever a collection's proof is said, the word that
  the alarm lines were not checked, and why, is said with it: in the verifier's answer, in the head of the
  archive's proof file, and in the reading API, where a collection carries a field of its own for it, held by
  README's table. The verifier says that it takes that word from the console and does not judge it (G-10).
- A-18 (part two, G-2, must; G-3: the agent's own bounds, all of them). The agent holds its own copy of every
  bound of ADR-0021 decision 5, a part's lines, bytes and digests among them, and takes the smaller. The span's
  thirty days are measured from the agent's own clock at the request's arrival, never from a time the server
  says. A test asks each bound past its own.
- A-19 (part two, G-4, must: a line cannot break the file). A collected line that holds a line feed is refused
  at the part with the one answer and its finding, with an alarm; the store refuses it too. A test sends one and
  exports and verifies the case.
- A-20 (part two, G-5 to G-9). G-5: the word that the alarm lines were not checked is said for every reason the
  check was not made in full, the clock's places among them, each with a test. G-6: no fault of a collection's
  own work - a read of the file among them - reaches the lines' answer or pacing. G-7: the three tests named are
  made to fail where the product is wrong. G-8: README says the count lost past the bound of sources. G-9: a
  copy ends a collection's proof through `verify.proof_word`.

## Amendment B (the Table, 2026-12-14) - P9.1b landed; the next reviewer's reading; the questions ruled

- B-0. P9.1b landed as f4fa178: the gate green both ways by the builder's word (1657 on SQLite, 1961 on
  PostgreSQL); GitHub is not running (ADR-0015 D-0). Not measured: any real provider, any real browser, and two
  first sign-ins of one name at one instant by real threads.
- B-1 (what the next reviewer reads of P9.1b). A fresh sign-in judging the roles claim before any mark; break-
  glass by the store's one test, and the mark taken with the factor or the role; a right password refused at the
  cost of a wrong one; the RFC's printed examples; the start's reads whatever the suffix; a sign-in passing what
  its start counted; the binding cookie's seal read before the store, and the return counted before its first
  write; no default name claim, `email_verified`, the first binding's alarm; who turns single sign-on off, what
  ends, `raqib2 server sso-off`, the unbinding; a provider's silence; the alarms of a change; a mark for one
  act; and of P8.1b, the word of alarm lines not checked wherever the proof is said, the agent's own bounds of a
  part and its own clock, a line feed refused, a fault of a collection's own work kept from the lines.
- B-2 (the builder's questions). Q-1: confirmed. Q-2: confirmed on one condition the next reviewer checks - a
  pending row serves one return, right or wrong, so that a stranger's returns are bounded by the starts his
  source was counted for. Q-3 to Q-5, Q-7, Q-8, Q-10 to Q-15: confirmed. Q-6: the race of two first sign-ins is
  held by its code path alone, said as not measured. Q-9: changed - a provider's silence is a finding of a kind
  of its own, never of the kind that says the provider was changed; mended in P10.1's fixes.
