"""ADR-0006 with its Amendments A, B and C: the engine of engine/ is the base brought from the public repository, byte
for byte, and the changes this repository's ADRs name (decision 1, A-2, B-1, C-1); the gate holds the base's list and
the allowance as they were fixed at the bringing, and an allowed line passes no more often than the base held it (A-1,
B-2, D-15); the engine's two documents are read as documents while the base holds them (C-1); the tests left are named
(A-3, C-2); the engine imported is the tree's, its version says the base and the count, and the count moves with the
code (decision 3, A-4, B-4, B-7)."""

import hashlib
import os
import subprocess
import sys
import tomllib

import pytest

import gate
import raqib
import raqib2
from raqib import event
from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
R = "Raqib 2, ADR-0014 (P4.1): "   # the second count's changes, each with why
R3 = "Raqib 2, ADR-0014 decision 4 (P4.2): "   # the third count's, each with why
R4 = "Raqib 2, ADR-0014 E-2 (P4.3): "   # the fourth count's: the names inside a place kept on the machine
R4b = "P4.3b (ADR-0014 G): "   # its fixes, in the same count
R5 = "P4.4 (ADR-0014 C-9, H-0): "   # the fifth count's: one vocabulary of what was done; a label's joining marks
R5b = "P4.4b (ADR-0014 I): "   # its fixes, in the same count
R6 = "P4.5 (ADR-0015 decision 1): "   # the sixth count's: whose each tree is, kept on the machine alone
R6b = "P4.5b (ADR-0015 A): "   # its fixes, in the same count
R7 = "P4.6 (ADR-0015 C): "   # the seventh count's: the reaches' rules on the watch's own feed; the asking; the tray
# The files of the base this repository has changed, each with the ADR that names the change.
CHANGED = {
    "engine/raqib/__init__.py": "ADR-0006 decision 3: the version says the base and this repository's count",
    "engine/raqib/host.py": "ADR-0006 decision 4 and B-5: the record of rounds bounded, turned over, said, read;"
                            " ADR-0014 (P4.1): the protected places read, asked, placed, written and said;"
                            " ADR-0014 (P4.2): Windows' feed made on Windows, its holes, words and counts said, the"
                            " program a Windows event names kept on the line; P4.2b (C-10): reaches waiting for a"
                            " place no longer named counted and said; " + R4 + "the whole of each reach whose names"
                            " may not leave kept in the watch's own record on the machine (appended, bounded, turned"
                            " over, its user's own), never sent, its counts said; " + R4b + "nothing said of the"
                            " places made from an error's own text, the record judged on Windows by the feed and a cut"
                            " line ended; " + R5 + "the words of what is judged of a protected place in the one"
                            " vocabulary of both systems; " + R5b + "I-2: the watch asked to end by its service - a"
                            " file in its own home naming its process number, looked at between its ticks, a stale one"
                            " removed and said - and ended as at a person's interrupt, its feeds closed; " + R6 + "the owner of each tree's first"
                            " process read once by the system's own word (raqib/owner.py), kept in the watch's own home"
                            " (owners.json) and in nothing it writes or says, a file not written said by its kind; " + R6b + "G-1: an asking"
                            " that stays said once for its reason and its repeats counted, said at the end; G-2: by"
                            " its kind, never an owner's number; A-8: the owners' words as the code does; " + R7 +
                            "C-1: in the host's watch the rules of a protected place's reach judge its own feed of"
                            " reaches alone, a line of a tree's other feeds they would match counted and said in a"
                            " note, never a finding; C-2: the count of an asking's repeats in the watch's state;"
                            " P4.6b (D-8, D-9): the words of what C-1 covers, its count in the state for the beat, and"
                            " what it keeps bounded, the rest counted and said",
    "engine/raqib/tray.py": R7 + "C-4: a menu of the tray's owner's own - lines said (grayed), a separator, its items"
    " and actions, made safe to show - and a left click that opens it; the engine's own menu as before",
    "engine/raqib/cli.py": "ADR-0006 decision 4: the watch's flag of the bound, --record-most",
    "engine/raqib/event.py": "ADR-0006 decision 3 and B-4: the version of this build read as its base's numbers",
    "engine/tests/fixtures/rules/generate.py": R + "the two rules' fixtures written by the generator; " + R4 +
    "a reach says whether its names may leave, and the fixtures of names kept on the machine written; " + R4b +
    "PERSIST-AUTOSTART's fixtures of the protected places' feed, each way; " + R5 + "the protected places' fixtures"
    " in the one vocabulary, Windows' words among them",
    "engine/raqib/rules/catalog/PERSIST-AUTOSTART.yaml": R4b + "G-6: a line of the protected places' feed whose names"
    " are kept passed over, unsaid; its evasion named and a fixture each way",
    "engine/tests/test_behaviour_rules.py": R4b + "G-6: PERSIST-AUTOSTART's count of fixtures with its two new ones",
    "engine/tests/test_event.py": R + "B5's table holds the two rules' ATT&CK ids",
    "engine/tests/test_field_run.py": R + "the catalog's kinds counted with the two signatures",
    "engine/tests/test_libraries.py": R + "the helper's load of the program's own symbols held, and its tables; " +
    R3 + "the Windows feed's loader of advapi32 and kernel32 held in the tables, as the scan finds it; " + R5b +
    "I-2: the watch's Running given the asking beside its environment, the statement held as it now is",
    "engine/tests/test_own_env.py": R3 + "the Security log's reading (wevtutil) among the starts that name their"
    " environment",
    "engine/tests/test_host.py": R6 + "the watch's home holds the file of whose each tree is (owners.json)",
    "engine/raqib/procevents.py": R6b + "A-10: its helper started without writing bytecode (-B)",
    "engine/tests/test_procevents_helper.py": R6b + "A-10: the helper's command holds -B",
    "engine/tests/test_winservice.py": R3 + "the drive's two calls declared by the Windows feed's own System too",
    "engine/tests/test_procevents.py": R + "the protected places' helper imports procevents for its Helper",
    "engine/tests/test_report.py": R + "the report's rule lists hold the two rules",
    "engine/tests/test_rules.py": R + "the shipped rule set holds the two rules",
    "engine/tests/test_thresholds.py": R + "the catalog's kinds counted with the two signatures",
    "engine/README.md": R + "the sample report's count of rules, which the code prints (ADR-0006 E-1; the Table)",
    "engine/tests/test_readme_top.py": R + "the count of rules the sample report holds (the Table)",
}
# The files this repository has added under engine/, each with why.
ADDED = {
    "engine/BASE.sha256": "decision 1: the digests of the base, written at the bringing",
    "engine/ALLOWED": "A-1: the allowance, written at the bringing",
    "engine/LEFT": "A-3, C-2: the engine's tests not brought, and those not run, each with its reason",
    "engine/tests/test_record_bound.py": "decision 4 and B-5: the bound tested in the engine's own run",
    "engine/tests/test_reach_own_feed.py": R7 + "C-1 both sides, C-2's count in the state, C-4's menu of the owner's"
    " own; P4.6b: D-9's bounds, and D-11's feeds made by the watch's own roads",
    "engine/raqib/protected.py": R + "the protected places: the helper, its client, the placing, the lines; " + R3 +
    "the places' form of Windows, a start that is a UTC time placed, the line's program and time from a Windows reach"
    "; P4.2b (C-10): a record with no beginning heard and a member with no start not believed, an answer not of its"
    " line a hole; " + R4 + "a place's names_leave in the file's form, carried on its reaches, and the line of a reach"
    " whose names may not leave holding no path nor anything made from it; " + R4b + "errors said by their kind"
    " alone; one reach one act; the program inside the place held back; roots, the kernel's trees and the system's"
    " folder refused; a label's letters; one strict encoding; a place of the watch's own home NOT protected; " + R5 +
    "the one vocabulary of what was done for both systems (VOCABULARY; Linux's DONE in it, each word once); a mark that"
    " joins a letter taken in a label directly after a letter; " + R5b + "I-6: a run of at most four such marks, the"
    " label in its composed form (NFC), marks that show nothing refused; I-10: the watch's own home compared by what"
    " it resolves to, and the root of another mounted file system said as not refused by name; " + R6b + "G-3: every"
    " character that shows nothing by itself refused in a label (Default_Ignorable_Code_Point, the engine's list);"
    " A-10: its helper started without writing bytecode (-B)",
    "engine/raqib/rules/catalog/PROTECTED-PATH.yaml": R + "decision 6, the rule; " + R3 + "Windows' evasions; " +
    R4 + "the line of names kept said, and its fixtures listed; " + R5 + "what was done said in the one vocabulary; " +
    R5b + "I-10: the root of another mounted file system, not refused by name, among its evasions",
    "engine/raqib/rules/catalog/PROTECTED-PATH-UNPLACED.yaml": R + "decision 6, the second rule; " + R3 +
    "Windows' evasions; " + R4 + "the line of names kept said, and its fixtures listed",
    "engine/raqib/winprotected.py": R3 + "the protected places on Windows: the audit, the entry, the log, the feed;"
    " P4.2b (Amendment C): the place held by one handle, what was set kept until undone, the mark read first; " + R4 +
    "a place's names_leave carried on its reaches; " + R4b + "errors said by their kind alone, the program inside the"
    " place told, the watch's home and a file system not NTFS NOT protected, the places' marks with a cleared log, a"
    " claim not known not undone, a handle not given back said, the record judged; " + R5 + "what was done said in the"
    " one vocabulary of both systems, by the kind of the thing the event names (an append a write, said once); " +
    R5b + "I-10: the watch's own home compared by what it resolves to",
    "engine/tests/test_winprotected.py": R3 + "the units and the watch's side, the system passed in; " + R4 +
    "a Windows reach's line of names kept, and its record; " + R4b + "no name in what the watch writes, the count"
    " and the look made to fail; the four small things; the record judged; " + R5 + "the one vocabulary, by kind",
    "engine/tests/fixtures/rules/PROTECTED-PATH/positive-names-kept.json": R4 + "a fixture of PROTECTED-PATH",
    "engine/tests/fixtures/rules/PROTECTED-PATH/negative-names-kept-unplaced.json": R4 + "a fixture of PROTECTED-PATH",
    "engine/tests/fixtures/rules/PROTECTED-PATH-UNPLACED/positive-names-kept.json": R4 + "a fixture of the second rule",
    "engine/tests/fixtures/rules/PROTECTED-PATH-UNPLACED/negative-names-kept-placed.json": R4 +
    "a fixture of the second rule",
    "engine/tests/fixtures/rules/PERSIST-AUTOSTART/positive-names-leave.json": R4b + "a fixture of PERSIST-AUTOSTART",
    "engine/tests/fixtures/rules/PERSIST-AUTOSTART/negative-names-kept.json": R4b + "a fixture of PERSIST-AUTOSTART",
    "engine/tests/fixtures/rules/PROTECTED-PATH/positive-reaches.json": R + "a fixture of PROTECTED-PATH",
    "engine/tests/fixtures/rules/PROTECTED-PATH/positive-folder-and-names.json": R + "a fixture of PROTECTED-PATH; " +
    R5 + "in the one vocabulary, Windows' words among its lines",
    "engine/tests/fixtures/rules/PROTECTED-PATH/negative-unplaced.json": R + "a fixture of PROTECTED-PATH",
    "engine/tests/fixtures/rules/PROTECTED-PATH/negative-no-label.json": R + "a fixture of PROTECTED-PATH",
    "engine/tests/fixtures/rules/PROTECTED-PATH-UNPLACED/positive-unplaced.json": R + "a fixture of the second rule",
    "engine/tests/fixtures/rules/PROTECTED-PATH-UNPLACED/negative-placed.json": R + "a fixture of the second rule",
    "engine/tests/fixtures/rules/PROTECTED-PATH-UNPLACED/negative-no-label.json": R + "a fixture of the second rule",
    "engine/tests/test_protected.py": R + "the units, the kernel's side passed in; " + R4 + "the places' form with"
    " names_leave, and the line of names kept; " + R4b + "no error's text in a reason, one reach one act, the"
    " program's place, what may not be named, a label's letters, the watch's home; " + R5 + "the one vocabulary, and a"
    " label's joining marks each way; " + R5b + "a run of marks, the composed form and marks that show nothing each way;"
    " a program not read held on a reach of a watched place",
    "engine/tests/test_protected_helper.py": R + "the real helper, as root where it can run; " + R5 + "its words of a"
    " rename in the one vocabulary",
    "engine/tests/test_protected_watch.py": R + "the watch's side: the placing, the lines, the rules, the holes; " +
    R4 + "the lines of no path, the watch's own record of the whole reach, its bound and its closing; " + R4b +
    "the watch's home NOT protected, a cut line of the record ended; " + R5b + "the watch's home reached by a link,"
    " and no secret name in anything the host's watch writes or sends for the Linux feed",
    "engine/tests/test_asked_stop.py": R5b + "I-2: the asking read, a stale one removed and said, and a real watch"
    " ended by it as at a person's interrupt, with no signal; " + R6b + "G-1, G-2: one that stays said once and"
    " counted, and by its kind",
    "engine/raqib/owner.py": R6 + "whose each tree is: the readers of Linux (/proc, the real user id) and of Windows (the"
    " token's user, through the engine's own calls), the system's own accounts no person, the file of the owners",
    "engine/tests/test_owner.py": R6 + "the readers by stand-ins, and a watch that keeps each owner in its home alone:"
    " nothing of an owner in its events, state, inventory, record, output or errors",
}
# B-7: for each count of changes the engine's version says, the digests of the changed files at that count. A change
# of an engine file is a new count: the version, this list and raqib2/engine.py move together.
HISTORY = [
    {"engine/raqib/__init__.py": "6650a53353c6f5b96dc2bad2f7c529425d851ab0fd4eccb594dc7595a4c1feb4", "engine/raqib/host.py": "58bab87a150e375a351323929458df6010ace94d6f588e63b602e9b76b156cd1", "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213"},
    {"engine/raqib/__init__.py": "eec54368edd19a74c8bee22e09d203cf24ece755ac28fed6eebb2da7afb42ae3",
     "engine/raqib/host.py": "94150b08120945aaac6a0ee31794869799a0534d36128827d9b97276647055c8",
     "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213",
     "engine/tests/fixtures/rules/generate.py": "b85997ec4651d621ab335b4ac608871cf12f609ab70ec82438dc322f7a06e361",
     "engine/tests/test_event.py": "1fb20f35a7afa49841ca6dbee7f77a4b81ee6bcd137c4b16f05ecaeaabc44c06",
     "engine/tests/test_field_run.py": "73e4ac0f576a313d5b7ed0662ab70073c59af0ebce1c21e351e83a6273d14066",
     "engine/tests/test_libraries.py": "a392afcc7433dcd6854d9ff3a4fbeedd08dd3ce47f5d9ce43ee1f52a7039d6ab",
     "engine/tests/test_procevents.py": "b036d12c1fd929b6df28f13349f3e29ac98905fc70384426156bff63222960ea",
     "engine/tests/test_report.py": "b3f4c5de05943cdd23fd8637b8011ac58597df56a8820324c17d53932c03e951",
     "engine/tests/test_rules.py": "2ca8ad097dfb799e1433ce79361dacd3eb0f848a7291e0a3d246cfb407a07d12",
     "engine/tests/test_thresholds.py": "3dae48d5c61117003acc075529885bdd35f0174c0d361268444e937ea6f2d59e",
     "engine/README.md": "e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",
     "engine/tests/test_readme_top.py": "fc5992835eec43f5028fa8f1845b23af842109df9ed59104dfde88fe58eea581"},
    {"engine/raqib/__init__.py": "47238424a0e87a22f3dc0101a42b033f85a7d78fb04cb36ec9f8cf7ded6e83c1",
     "engine/raqib/host.py": "71f0cf444d8058fb8d2e506a2fce5ea55df1b8fa61d7503cd882223c75a4b7df",
     "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213",
     "engine/tests/fixtures/rules/generate.py": "b85997ec4651d621ab335b4ac608871cf12f609ab70ec82438dc322f7a06e361",
     "engine/tests/test_event.py": "1fb20f35a7afa49841ca6dbee7f77a4b81ee6bcd137c4b16f05ecaeaabc44c06",
     "engine/tests/test_field_run.py": "73e4ac0f576a313d5b7ed0662ab70073c59af0ebce1c21e351e83a6273d14066",
     "engine/tests/test_libraries.py": "f6a3e51fc9ad36c03dc9fee076f2f06288b93624e28e961b0fa32998329d34a8",
     "engine/tests/test_own_env.py": "8d995118096d2486c1fbdf38bc920d959be6346f158c67f8089c685d4977435b",
     "engine/tests/test_winservice.py": "ef33c1efb8e854be2184dc08b6f8220a2fa7f05d1dfc1b3da3f34c1a905e670f",
     "engine/tests/test_procevents.py": "b036d12c1fd929b6df28f13349f3e29ac98905fc70384426156bff63222960ea",
     "engine/tests/test_report.py": "b3f4c5de05943cdd23fd8637b8011ac58597df56a8820324c17d53932c03e951",
     "engine/tests/test_rules.py": "2ca8ad097dfb799e1433ce79361dacd3eb0f848a7291e0a3d246cfb407a07d12",
     "engine/tests/test_thresholds.py": "3dae48d5c61117003acc075529885bdd35f0174c0d361268444e937ea6f2d59e",
     "engine/README.md": "e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",
     "engine/tests/test_readme_top.py": "fc5992835eec43f5028fa8f1845b23af842109df9ed59104dfde88fe58eea581"},
    {"engine/raqib/__init__.py": "023cd773043354aa1e51836a4436e0fb4154ea4db187b7485e201a2f1aaeac39",
     "engine/raqib/host.py": "3dd4fbb1f15ad9b3d9b90f981db69bd22c3d4b664e250aac841765cf94befdc4",
     "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213",
     "engine/tests/fixtures/rules/generate.py": "62b82f5d045d7970dd9ad5cb74e3756e42f3153cd551432abbdc692707e8bb60",
     "engine/raqib/rules/catalog/PERSIST-AUTOSTART.yaml": "b234e5830336e5c1ab395b8423a5930b02455c42af386cc7e0b874467002c79b",
     "engine/tests/test_behaviour_rules.py": "2b9467fba758bf70b8ffa0d043f090b533b1d670d48479f5a091699dabfcc383",
     "engine/tests/test_event.py": "1fb20f35a7afa49841ca6dbee7f77a4b81ee6bcd137c4b16f05ecaeaabc44c06",
     "engine/tests/test_field_run.py": "73e4ac0f576a313d5b7ed0662ab70073c59af0ebce1c21e351e83a6273d14066",
     "engine/tests/test_libraries.py": "f6a3e51fc9ad36c03dc9fee076f2f06288b93624e28e961b0fa32998329d34a8",
     "engine/tests/test_own_env.py": "8d995118096d2486c1fbdf38bc920d959be6346f158c67f8089c685d4977435b",
     "engine/tests/test_winservice.py": "ef33c1efb8e854be2184dc08b6f8220a2fa7f05d1dfc1b3da3f34c1a905e670f",
     "engine/tests/test_procevents.py": "b036d12c1fd929b6df28f13349f3e29ac98905fc70384426156bff63222960ea",
     "engine/tests/test_report.py": "b3f4c5de05943cdd23fd8637b8011ac58597df56a8820324c17d53932c03e951",
     "engine/tests/test_rules.py": "2ca8ad097dfb799e1433ce79361dacd3eb0f848a7291e0a3d246cfb407a07d12",
     "engine/tests/test_thresholds.py": "3dae48d5c61117003acc075529885bdd35f0174c0d361268444e937ea6f2d59e",
     "engine/README.md": "e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",
     "engine/tests/test_readme_top.py": "fc5992835eec43f5028fa8f1845b23af842109df9ed59104dfde88fe58eea581"},
    {"engine/raqib/__init__.py": "686ffc439acc23208f3006e218a263cf187fec75a65478d17662c1130eef15e4",
     "engine/raqib/host.py": "8cf47bb1b35611252c3f0ae0bb2a81fd92acc46025e781e2472cba5c3ef4d0ae",
     "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213",
     "engine/tests/fixtures/rules/generate.py": "1ad60f8bf80d765873ee76c317b78f0330be3dc43a48a5c4a5ad588310e7ad30",
     "engine/raqib/rules/catalog/PERSIST-AUTOSTART.yaml": "b234e5830336e5c1ab395b8423a5930b02455c42af386cc7e0b874467002c79b",
     "engine/tests/test_behaviour_rules.py": "2b9467fba758bf70b8ffa0d043f090b533b1d670d48479f5a091699dabfcc383",
     "engine/tests/test_event.py": "1fb20f35a7afa49841ca6dbee7f77a4b81ee6bcd137c4b16f05ecaeaabc44c06",
     "engine/tests/test_field_run.py": "73e4ac0f576a313d5b7ed0662ab70073c59af0ebce1c21e351e83a6273d14066",
     "engine/tests/test_libraries.py": "70938e69ea65c27db3cb7d98a2e1dde466592264ba1d57e63a0005e321eecae2",
     "engine/tests/test_own_env.py": "8d995118096d2486c1fbdf38bc920d959be6346f158c67f8089c685d4977435b",
     "engine/tests/test_winservice.py": "ef33c1efb8e854be2184dc08b6f8220a2fa7f05d1dfc1b3da3f34c1a905e670f",
     "engine/tests/test_procevents.py": "b036d12c1fd929b6df28f13349f3e29ac98905fc70384426156bff63222960ea",
     "engine/tests/test_report.py": "b3f4c5de05943cdd23fd8637b8011ac58597df56a8820324c17d53932c03e951",
     "engine/tests/test_rules.py": "2ca8ad097dfb799e1433ce79361dacd3eb0f848a7291e0a3d246cfb407a07d12",
     "engine/tests/test_thresholds.py": "3dae48d5c61117003acc075529885bdd35f0174c0d361268444e937ea6f2d59e",
     "engine/README.md": "e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",
     "engine/tests/test_readme_top.py": "fc5992835eec43f5028fa8f1845b23af842109df9ed59104dfde88fe58eea581"},
    {"engine/raqib/__init__.py": "0db19a189ed9ba7f32fce23b8efd497be4564c0ca9c35052b89f9e31ccbe4b0d",
     "engine/raqib/host.py": "0c902309a59783f61c1f7da0c09a92eaf602d12e8d1e9b53f3f3293d269a5f76",
     "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213",
     "engine/tests/fixtures/rules/generate.py": "1ad60f8bf80d765873ee76c317b78f0330be3dc43a48a5c4a5ad588310e7ad30",
     "engine/raqib/rules/catalog/PERSIST-AUTOSTART.yaml": "b234e5830336e5c1ab395b8423a5930b02455c42af386cc7e0b874467002c79b",
     "engine/tests/test_behaviour_rules.py": "2b9467fba758bf70b8ffa0d043f090b533b1d670d48479f5a091699dabfcc383",
     "engine/tests/test_event.py": "1fb20f35a7afa49841ca6dbee7f77a4b81ee6bcd137c4b16f05ecaeaabc44c06",
     "engine/tests/test_field_run.py": "73e4ac0f576a313d5b7ed0662ab70073c59af0ebce1c21e351e83a6273d14066",
     "engine/tests/test_libraries.py": "70938e69ea65c27db3cb7d98a2e1dde466592264ba1d57e63a0005e321eecae2",
     "engine/tests/test_own_env.py": "8d995118096d2486c1fbdf38bc920d959be6346f158c67f8089c685d4977435b",
     "engine/tests/test_host.py": "89e3628c64e2b5afaba72713c4e6a4bf0c8dd25b23c4495d7294e782a6046f9f",
     "engine/raqib/procevents.py": "e99017f7e9bd2025208ae3e03b57b24b0333df51504bc1010322db57b372c4fc",
     "engine/tests/test_procevents_helper.py": "9ff1d3bc2298f95fd41e834296d9088f044977ad2e9777bfef37e38e85d0b9f0",
     "engine/tests/test_winservice.py": "ef33c1efb8e854be2184dc08b6f8220a2fa7f05d1dfc1b3da3f34c1a905e670f",
     "engine/tests/test_procevents.py": "b036d12c1fd929b6df28f13349f3e29ac98905fc70384426156bff63222960ea",
     "engine/tests/test_report.py": "b3f4c5de05943cdd23fd8637b8011ac58597df56a8820324c17d53932c03e951",
     "engine/tests/test_rules.py": "2ca8ad097dfb799e1433ce79361dacd3eb0f848a7291e0a3d246cfb407a07d12",
     "engine/tests/test_thresholds.py": "3dae48d5c61117003acc075529885bdd35f0174c0d361268444e937ea6f2d59e",
     "engine/README.md": "e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",
     "engine/tests/test_readme_top.py": "fc5992835eec43f5028fa8f1845b23af842109df9ed59104dfde88fe58eea581"},
    {"engine/raqib/__init__.py": "c82c4140bb13f4057d383577a5a7b9b764d1d0bdc10770fc80e53524c405e8a5",
     "engine/raqib/host.py": "6f094b7ad202e1e827d677d1801e34fa6170fb3cfa43a29b0ce92141038797bf",
     "engine/raqib/tray.py": "1ce3b9bf2c342d39bb6d734e770a008b3f7c0db45f532d9cb71c73efca4ef390",
     "engine/raqib/cli.py": "d390a07d39afdeb2bb9cb905bdd0b7a98ef8b2984b4b9fc0d33a9fcd62988af0",
     "engine/raqib/event.py": "402324cc6e4c9ed1f50d9c076b991da37727e5c8f7eebefb2183b9ae30f83213",
     "engine/tests/fixtures/rules/generate.py": "1ad60f8bf80d765873ee76c317b78f0330be3dc43a48a5c4a5ad588310e7ad30",
     "engine/raqib/rules/catalog/PERSIST-AUTOSTART.yaml": "b234e5830336e5c1ab395b8423a5930b02455c42af386cc7e0b874467002c79b",
     "engine/tests/test_behaviour_rules.py": "2b9467fba758bf70b8ffa0d043f090b533b1d670d48479f5a091699dabfcc383",
     "engine/tests/test_event.py": "1fb20f35a7afa49841ca6dbee7f77a4b81ee6bcd137c4b16f05ecaeaabc44c06",
     "engine/tests/test_field_run.py": "73e4ac0f576a313d5b7ed0662ab70073c59af0ebce1c21e351e83a6273d14066",
     "engine/tests/test_libraries.py": "70938e69ea65c27db3cb7d98a2e1dde466592264ba1d57e63a0005e321eecae2",
     "engine/tests/test_own_env.py": "8d995118096d2486c1fbdf38bc920d959be6346f158c67f8089c685d4977435b",
     "engine/tests/test_host.py": "89e3628c64e2b5afaba72713c4e6a4bf0c8dd25b23c4495d7294e782a6046f9f",
     "engine/raqib/procevents.py": "e99017f7e9bd2025208ae3e03b57b24b0333df51504bc1010322db57b372c4fc",
     "engine/tests/test_procevents_helper.py": "9ff1d3bc2298f95fd41e834296d9088f044977ad2e9777bfef37e38e85d0b9f0",
     "engine/tests/test_winservice.py": "ef33c1efb8e854be2184dc08b6f8220a2fa7f05d1dfc1b3da3f34c1a905e670f",
     "engine/tests/test_procevents.py": "b036d12c1fd929b6df28f13349f3e29ac98905fc70384426156bff63222960ea",
     "engine/tests/test_report.py": "b3f4c5de05943cdd23fd8637b8011ac58597df56a8820324c17d53932c03e951",
     "engine/tests/test_rules.py": "2ca8ad097dfb799e1433ce79361dacd3eb0f848a7291e0a3d246cfb407a07d12",
     "engine/tests/test_thresholds.py": "3dae48d5c61117003acc075529885bdd35f0174c0d361268444e937ea6f2d59e",
     "engine/README.md": "e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",
     "engine/tests/test_readme_top.py": "fc5992835eec43f5028fa8f1845b23af842109df9ed59104dfde88fe58eea581"}
]
LINE = "ADDRESS = '%s'" % ".".join(["10", "1", "2", "3"])
KIND = "an IPv4 address outside the documentation ranges"


def digest(path):
    with open(os.path.join(ROOT, path), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def base():
    with open(os.path.join(ENGINE, "BASE.sha256"), encoding="ascii") as handle:
        return dict(reversed(line.split("  ", 1)) for line in handle.read().splitlines())


def under_engine():
    return sorted(os.path.relpath(os.path.join(top, name), ROOT).replace(os.sep, "/")
                  for top, folders, names in os.walk(ENGINE) if "__pycache__" not in top for name in names)


def test_every_file_of_the_base_is_there_and_unchanged_but_those_named_changed():
    held = base()
    assert len(held) == 441 and under_engine() == sorted(set(held) | set(ADDED))
    for path, was in held.items():
        if path in CHANGED:
            assert digest(path) != was, "%s is named as changed and is not" % path
        else:
            assert digest(path) == was, path
    assert set(CHANGED) <= set(held) and not set(ADDED) & set(held)
    assert {"engine/README.md", "engine/docs/GUIDE.md", "engine/tools/event_examples.py",
            "engine/tools/siem_content.py", "engine/LICENSE"} <= set(held)   # B-1, C-1: brought (the README
    #                                                                          changed since: ADR-0006 E-1)


def test_the_gate_holds_the_lists_fixed_at_the_bringing_and_this_tree_passes_them():
    with open(os.path.join(ENGINE, "ALLOWED"), "rb") as handle:
        lines = handle.read().count(b"\n")
    assert gate.FIXED == (digest("engine/ALLOWED"), lines, digest("engine/BASE.sha256"))
    engine_files = [path for path in under_engine()]
    result = gate.check_names(ROOT, engine_files)
    assert result.ok, result.offences[:5]
    assert gate.check_ascii(ROOT, engine_files).ok


def test_the_allowance_holds_the_base_s_lines_as_often_as_the_base_held_them():
    entries = gate.read_allowance(ROOT)
    held = base()
    assert {path for _d, path, _k in entries} <= set(held) - set(ADDED)
    for path in held:
        with open(os.path.join(ROOT, path), "rb") as handle:
            now = gate.allowance_of(path, handle.read())
        mine = {key: count for key, count in entries.items() if key[1] == path}
        if path in CHANGED:   # a changed file holds no line, nor any more often, than the base did
            assert all(count <= mine.get(key, 0) for key, count in now.items()), path
        else:
            assert dict(now) == mine, path


def lists(entries, base_text="a made-up base\n"):
    text = gate.allowance_text(entries)
    fixed = (hashlib.sha256(text.encode("ascii")).hexdigest(), text.count("\n"),
             hashlib.sha256(base_text.encode("ascii")).hexdigest())
    return {"engine/ALLOWED": text, "engine/BASE.sha256": base_text}, fixed


def names(make_tree, files, fixed):
    return gate.check_names(make_tree(files), sorted(files), fixed=fixed)


def test_an_allowed_line_passes_in_its_own_file_as_often_as_the_base_held_it_and_no_more(make_tree):
    key = (hashlib.sha256(LINE.encode("ascii")).hexdigest(), "engine/raqib/a.py", KIND)
    files, fixed = lists({key: 1})
    files["engine/raqib/a.py"] = LINE + "\n"
    result = names(make_tree, files, fixed)
    assert result.ok and result.detail.endswith("; 1 line(s) of the engine passed by the allowance fixed at its "
                                                "bringing (ADR-0006 A-1, D-15)")
    for path, text in (("engine/raqib/a.py", LINE + "\n" + LINE + "\n"),       # a line doubled
                       ("engine/raqib/b.py", LINE + "\n"),                     # a base line moved to another file
                       ("pkg/a.py", LINE + "\n"),                              # out of the engine
                       ("engine/raqib/a.py", LINE + "  # changed\n")):         # the line changed
        files, fixed = lists({key: 1})
        files[path] = text
        result = names(make_tree, files, fixed)
        assert not result.ok and len(result.offences) == 1 and KIND in result.offences[0], (path, text)


@pytest.mark.parametrize("change", ["an entry added", "the base changed", "the allowance absent", "a count raised"])
def test_lists_that_are_not_those_the_gate_holds_are_red(make_tree, change):
    key = (hashlib.sha256(LINE.encode("ascii")).hexdigest(), "engine/raqib/a.py", KIND)
    files, fixed = lists({key: 1})
    files["engine/raqib/a.py"] = LINE + "\n"
    if change == "an entry added":
        files["engine/ALLOWED"] += "%s  engine/raqib/b.py  1  %s\n" % ("0" * 64, KIND)
    elif change == "the base changed":
        files["engine/BASE.sha256"] = "another base\n"
    elif change == "the allowance absent":
        del files["engine/ALLOWED"]
    else:
        files["engine/ALLOWED"] = files["engine/ALLOWED"].replace("  1  ", "  2  ")
    result = names(make_tree, files, fixed)
    assert not result.ok and any("fixed at the engine's bringing" in o for o in result.offences), result.offences


def test_the_engine_s_two_documents_are_read_as_documents_while_the_base_holds_them_and_no_other(make_tree):
    text = "# a document\nwith a letter not ASCII: " + chr(0x0639) + "\n"
    held = "%s  engine/README.md\n" % hashlib.sha256(text.encode("utf-8")).hexdigest()
    files = {"engine/BASE.sha256": held, "engine/README.md": text, "engine/docs/GUIDE.md": text,
             "engine/raqib/notes.md": text}
    result = gate.check_ascii(make_tree(files), sorted(files))
    assert sorted(o.split(":")[0] for o in result.offences) == ["engine/docs/GUIDE.md", "engine/raqib/notes.md"]
    files["engine/README.md"] = text + "changed\n"
    result = gate.check_ascii(make_tree(files), sorted(files))
    assert "engine/README.md" in [o.split(":")[0] for o in result.offences]


def test_the_tests_left_are_named_with_a_reason_and_those_not_brought_are_not_in_the_tree():
    left = gate.read_left(ROOT)
    assert all(why.startswith(("not brought: ", "not run: ")) for _name, why in left)
    for name, why in left:
        path = os.path.join(ENGINE, *name.partition("::")[0].split("/"))
        assert os.path.exists(path) == why.startswith("not run: "), name
        assert ("::" in name) == why.startswith("not run: "), name
    brought_not = {name for name, why in left if why.startswith("not brought: ")}
    assert {"tests/test_gate.py", "tests/test_packaging.py", "tests/test_siem_content.py"} <= brought_not
    assert "tests/test_event.py" not in brought_not and "tests/test_eventlog.py" not in brought_not   # B-4


def test_b4_the_version_s_suffix_of_this_repository_s_own_form_is_read_and_no_other():
    assert event.version_of(engine.VERSION) == (0, 19, 0) and event.version_of("0.19.0") == (0, 19, 0)
    assert event.version_of("0.19.0+r2.12") == (0, 19, 0)
    for other in ("0.19.0+r3.1", "0.19.0+local", "0.19.0+r2.", "0.19.0+r2.1.2", "0.19.0-r2.1", "0.19.0+r2.x",
                  "0.19+r2.1", " 0.19.0+r2.1"):
        assert event.version_of(other) is None, other


def test_b7_the_count_in_the_version_moves_with_the_digests_of_the_changed_files():
    assert engine.CHANGES == len(HISTORY) and engine.VERSION == "%s+r2.%d" % (engine.BASE, engine.CHANGES)
    assert set(HISTORY[-1]) == set(CHANGED)
    for path, was in HISTORY[-1].items():
        assert digest(path) == was, "%s changed: the count of changes, raqib2/engine.py and HISTORY move with it" % path


def test_the_engine_imported_is_the_tree_s_and_its_version_says_the_base_and_the_count():
    assert os.path.dirname(os.path.abspath(raqib.__file__)) == os.path.join(ENGINE, "raqib")
    assert raqib.__version__ == engine.VERSION == "0.19.0+r2.7"
    assert engine.COMMIT == "5ed39bd2a619bf5585da7fc131891926ed43b02a" and engine.REPOSITORY.endswith("/raqib")
    assert gate.read_words(ROOT) == (engine.REPOSITORY, engine.COMMIT, engine.VERSION)


def test_pyproject_names_no_engine_and_the_tests_find_the_tree_s():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        data = tomllib.load(handle)
    assert data["project"]["dependencies"] == [] and "git+" not in str(data)
    assert data["tool"]["pytest"]["ini_options"]["pythonpath"] == [".", "tools", "engine"]
    assert data["tool"]["setuptools"]["packages"] == ["raqib2", "raqib2.server"]
    assert raqib2.__version__ == data["project"]["version"] == "0.24.0" and data["project"]["requires-python"] == ">=3.11"


def test_a_console_command_with_no_engine_to_import_names_the_engine(tmp_path):
    done = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                           "from raqib2 import cli; print(cli._server_modules('server init'))", ROOT],
                          capture_output=True, text=True, cwd=str(tmp_path), timeout=60)
    assert done.stdout.strip() == "None"
    assert "raqib2 server init: the engine (raqib) cannot be imported" in done.stderr and "PYTHONPATH=engine" in (
        done.stderr)
