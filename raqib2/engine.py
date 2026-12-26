"""The engine Raqib 2 is built on: its code is in this tree, under engine/ (ADR-0006 with its Amendment A; D-9).

It was brought from the public repository at one commit, byte for byte, and is developed here from then on: what
it is, is that base (engine/BASE.sha256) and the changes this repository's ADRs name. Its version says both: the
base's version and this repository's own count of changes, BASE + "+r2." + CHANGES. engine/raqib/__init__.py says
the same; the gate's check (e) and a test hold the two equal. There is no pin: nothing is fetched or installed from
the public repository, and the endpoint's bundle carries a wheel of the engine built from engine/.
"""

REPOSITORY = "https://github.com/omanras/raqib"          # where the base came from, once
COMMIT = "5ed39bd2a619bf5585da7fc131891926ed43b02a"      # the base's commit (ADR-0006 decision 1)
BASE = "0.19.0"                                           # the version the base says of itself
CHANGES = 7                                               # 1: ADR-0006 decision 4, the record of rounds bounded;
#                                                           2: ADR-0014, protected paths watched (Linux);
#                                                           3: ADR-0014 decision 4, protected paths watched (Windows);
#                                                           4: ADR-0014 E-2, the names inside a place kept on the
#                                                              machine (a line of no path, the watch's own record);
#                                                           5: ADR-0014 C-9 and H-0 (P4.4), one vocabulary of what
#                                                              was done for both systems, and a mark that joins a
#                                                              letter taken in a label after a letter;
#                                                           6: ADR-0015 decision 1 (P4.5), whose each tree is, by the
#                                                              system's own word, kept in the watch's home alone;
#                                                           7: ADR-0015 C-1, C-2 and C-4 (P4.6), the reaches' rules
#                                                              on the watch's own feed alone, an asking's repeats in
#                                                              its state, a menu of the tray's owner's own
VERSION = "0.19.0+r2.7"
