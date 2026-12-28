"""ADR-0029 W-1: what a refused act gives back, by the page and the act, written once more by hand for the tests
(test_given_back.py, test_console_forms.py) and not read from the console: a field that is added to the
console's own list turns them red, until a person who has asked of it whether it can hold a secret adds it here.
And the made-up text that is typed where a secret can be pasted by mistake."""

from raqib2.server import store

SSO_TEXTS = ("name_claim", "group_claim", "scope_more", "enabled", "scope_profile", "scope_email")
GIVEN = {
    "accounts": {"add": ("name", "role"), "provider": ("name", "provider_name", "role"), "unbind": ("name",),
                 "way": ("name", "glass"), "role": ("name", "role"), "require": ("required",),
                 "remove": ("name", "again_name", "reading"), "reset": ("name",)},
    "case": {"collect": ("endpoint", "since", "until"), "anew": ("name",)}, "cases": {"make": ("name",)},
    "endpoint": {"move": ("group", "reason")}, "groups": {"make": ("name", "reason")},
    "enrolment": {"make": ("hours", "uses"), "machine": ("address",)},
    "group": {"rename": ("name", "reason"), "remove": ("reason",), "switch": ("rule", "status", "reason"),
              "threshold": ("rule", "name", "value", "reason"), "beat": ("beat", "reason"),
              "add": ("id", "title", "when", "severity", "reason"), "remove-rule": ("rule", "reason"),
              "back": ("number", "reason"), "copy": ("group", "reason"),
              "place-add": ("label", "system", "path", "names", "reason"),
              "place-change": ("place", "path", "names", "reason"), "place-remove": ("place", "reason"),
              "notices": ("level", "places", "reason")},
    "installation": {"request": ("kind",), "certificate": ("reached",), "pair": ("reached",),
                     "back": ("reached",), "address": ("listen",), "trust": ("trust",), "letgo": ("kept",)},
    "output": {"set": ("line_form", "kind", "index", "source", "sourcetype", "enabled", "beginning")},
    "provider": {"enter": ("reason",), "private": ("allowed",), "sso_private": ("allowed",),
                 "customer": ("name", "suffix"), "remove": ("name",), "reset": ("name",)},
    "provider-reports": {"time": ("zone", "week")},
    "settings": {"time": ("zone", "week"), "sso_discover": SSO_TEXTS, "sso_set": SSO_TEXTS,
                 "read_make": ("name", "days", "quiet", "unset") + tuple(
                     "kind_" + kind for kind in store.READ_KINDS)}}


def made_up(word):
    """A certificate's block and a key's in one text, as some files hold them: letters of the tests between the
    two lines of each, no one's and no key; the lines are put together here, so that no file of the tree holds
    them. (the text, its parts that no page has a reason to hold)."""
    dashes, lines, inside = "-" * 5, [], [word + letter * 20 for letter in "xy"]
    secret = "PRIVATE" + " " + "KEY"
    for what, held in zip(("CERTIFICATE", secret), inside):
        lines += [dashes + "BEGIN " + what + dashes, held, dashes + "END " + what + dashes]
    return "\n".join(lines), inside + [dashes + "BEGIN " + secret + dashes, dashes + "END " + secret + dashes]
