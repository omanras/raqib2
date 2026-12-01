"""ADR-0010 decision 3, Amendment A-2: the judge of a path's owner and list, pure, tested on every system against the
texts GitHub's Windows machine printed (docs/measurements/2026-12-01-windows-runner.md, its lines B). The machine's
part of a SID is masked there as `<a machine>`, and so it is written here; the test fills it with made-up numbers
before the text is judged (the group, where it stands, is parsed and not judged). The reading by the system's calls
is Windows' alone: on Windows it is read here on a folder of the test's own, elsewhere it says so."""

import os
import re

import pytest

from raqib2 import winlist

MACHINE = "1000000001-1000000002-1000000003"   # made up, as the gate's own SID is

# B: a folder made by an administrator in a temporary place, a file in it, as made
MADE = "O:BAG:S-1-5-21-<a machine>-513D:(A;OICIID;FA;;;SY)(A;OICIID;FA;;;BA)(A;OICIID;FA;;;OW)"
MADE_FILE = "O:BAG:S-1-5-21-<a machine>-513D:(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;ID;FA;;;OW)"
# B: the folder after icacls cut its inheritance and granted the system and administrators alone; the file made
# before, after; a file made after
CUT = "O:BAG:S-1-5-21-<a machine>-513D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;IO;FA;;;OW)"
CUT_FILE_BEFORE = "O:BAG:S-1-5-21-<a machine>-513D:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;IOID;FA;;;OW)"
CUT_FILE_AFTER = "O:BAG:S-1-5-21-<a machine>-513D:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)"
# B: the folder the environment names ProgramData
PROGRAM_DATA = ("O:SYG:SYD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICIIO;GA;;;CO)(A;OICI;0x1200a9;;;BU)"
                "(A;CI;DCLCRPCR;;;BU)")
# B: the folders the environment names ProgramFiles and SystemRoot (the same text)
TI = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
PROGRAM_FILES = (
    "O:%(ti)sG:%(ti)sD:PAI(A;;FA;;;%(ti)s)(A;CIIO;GA;;;%(ti)s)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;SY)"
    "(A;;0x1301bf;;;BA)(A;OICIIO;GA;;;BA)(A;;0x1200a9;;;BU)(A;OICIIO;GXGR;;;BU)(A;OICIIO;GA;;;CO)"
    "(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)(A;;0x1200a9;;;S-1-15-2-2)(A;OICIIO;GXGR;;;S-1-15-2-2)") % {"ti": TI}
# written here: a folder that lets the ordinary users modify it (icacls's M, 0x1301bf), and the same by words
USERS_MODIFY = "O:BAG:SYD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1301bf;;;BU)"


# B-2, measured on GitHub's Windows: a folder Python makes for its user alone is that user's own (there the
# machine's administrator, LA); the account the process runs as is the gate's made-up user here
OWN_SID = "S-1-5-21-1000000001-1000000002-1000000003-1001"
OWN_MADE = "O:LAG:S-1-5-21-<a machine>-513D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;OW)"


def filled(text):
    return text.replace("<a machine>", MACHINE)


def windows_seams(monkeypatch, given=None, own=OWN_SID, cuts=None):
    """Windows as the agent reads its system, on any system: every path's list a cut folder's but those given (a
    text, or (text, owner, fault)); the account it runs as own (None: not read); the cut of a home recorded in
    cuts. Returns given."""
    from raqib2 import agent
    given = {} if given is None else given
    cuts = [] if cuts is None else cuts

    def reader(path):
        value = given.get(path, filled(CUT))
        return value if isinstance(value, tuple) else (value, None, None)
    monkeypatch.setattr(agent, "SYSTEM", "nt")
    monkeypatch.setattr(agent, "interpreter_words", lambda: None)   # the tests' interpreter stands for the bundle's
    monkeypatch.setattr(agent, "READ_LIST", reader)
    monkeypatch.setattr(agent, "OWN", lambda: (own, None) if own else (None, "OpenProcessToken answered 5"))
    monkeypatch.setattr(agent, "MAKE_HOME", lambda path, accounts: (os.mkdir(path), cuts.append((path, tuple(
        accounts))))[1])
    return given


def test_the_measured_texts_are_those_of_the_measurement():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "measurements",
                        "2026-12-01-windows-runner.md")
    with open(path, encoding="utf-8") as handle:
        measured = handle.read()
    for text in (MADE, MADE_FILE, CUT, CUT_FILE_BEFORE, CUT_FILE_AFTER, PROGRAM_DATA, PROGRAM_FILES):
        assert "('%s', None)" % text in measured


@pytest.mark.parametrize("text", [CUT, CUT_FILE_BEFORE, CUT_FILE_AFTER, MADE, MADE_FILE])
@pytest.mark.parametrize("secret", [False, True])
def test_a_place_of_the_system_and_administrators_alone_is_accepted_for_the_state_and_for_the_secret(text, secret):
    # the cut folder: its owner administrators, the system and administrators alone in force; the owner's entry
    # inherit-only, and so not in force on it. As made, the owner rights (OW) name whoever owns: administrators.
    assert winlist.judge(filled(text), secret=secret) is None


def test_the_folder_for_programs_data_lets_the_ordinary_users_add_files_and_is_refused_as_a_home():
    # A-3: ordinary users may add files and folders under it - not a place of ours
    said = winlist.judge(PROGRAM_DATA)
    assert said == ("its list lets BU (the ordinary users (S-1-5-32-545)) write data or add a file, append data or "
                    "add a folder, write extended attributes, write attributes (the entry (A;CI;DCLCRPCR;;;BU), in "
                    "force on it)")
    # their read and execute (0x1200a9) is no write: with secret it is refused too, said first
    secret = winlist.judge(PROGRAM_DATA, secret=True)
    assert secret.startswith("its list lets BU (the ordinary users (S-1-5-32-545)) read data or list the folder, "
                             "read extended attributes, execute or traverse, read attributes, read the list (the "
                             "entry (A;OICI;0x1200a9;;;BU), in force on it)")
    assert said in secret


def test_the_folder_for_programs_is_accepted_for_code_and_refused_for_a_secret():
    # its owner the installer service; the system and administrators may modify (0x1301bf); the ordinary users and
    # the application packages read and execute (0x1200a9), and no more; the rest inherit-only
    assert winlist.judge(PROGRAM_FILES) is None
    said = winlist.judge(PROGRAM_FILES, secret=True)
    assert said.split("; ") == [
        "its list lets %s read data or list the folder, read extended attributes, execute or traverse, read "
        "attributes, read the list (the entry (A;;0x1200a9;;;%s), in force on it)" % (named, trustee)
        for trustee, named in (("BU", "BU (the ordinary users (S-1-5-32-545))"),
                               ("AC", "AC (all application packages (S-1-15-2-1))"),
                               ("S-1-15-2-2", "S-1-15-2-2 (all restricted application packages)"))]


def test_a_folder_the_ordinary_users_may_modify_is_refused_naming_them_and_the_rights():
    said = winlist.judge(USERS_MODIFY)
    assert said == ("its list lets BU (the ordinary users (S-1-5-32-545)) write data or add a file, append data or "
                    "add a folder, write extended attributes, write attributes, delete (the entry "
                    "(A;OICI;0x1301bf;;;BU), in force on it)")
    by_words = USERS_MODIFY.replace("0x1301bf", "FA")
    assert "delete a child, write attributes, delete, change the list, take ownership" in winlist.judge(by_words)
    for word, right in (("GA", "take ownership"), ("GW", "write data or add a file"), ("FW", "append data"),
                        ("KA", "change the list"), ("WD", "change the list"), ("WO", "take ownership"),
                        ("SD", "delete"), ("DT", "delete a child"), ("0x2", "write data"), ("0x40000", "change")):
        assert right in winlist.judge(USERS_MODIFY.replace("0x1301bf", word)), word
    # a right to read alone is no write; a secret is refused it
    reading = USERS_MODIFY.replace("0x1301bf", "FR")
    assert winlist.judge(reading) is None
    assert "BU (the ordinary users (S-1-5-32-545)) read data" in winlist.judge(reading, secret=True)
    for word in ("GR", "GX", "FX", "CC", "RC", "0x1"):
        assert winlist.judge(USERS_MODIFY.replace("0x1301bf", word), secret=True) is not None, word
    assert winlist.judge(USERS_MODIFY.replace("0x1301bf", "0x100000"), secret=True) is None   # SYNCHRONIZE alone


@pytest.mark.parametrize("owner", ["BU", "S-1-5-21-%s-1001" % "<a machine>", "AU", "CO", "OW", "WD"])
def test_an_owner_but_the_system_administrators_or_the_installer_service_is_refused(owner):
    said = winlist.judge(filled(CUT.replace("O:BA", "O:" + owner)))
    assert said.startswith("its owner is %s" % filled(owner)) and said.endswith("not " + winlist.OWNERS_SAID)
    other = OWN_SID[:-4] + "1002"   # another account than the owner: nothing is widened for it
    assert winlist.judge(filled(CUT.replace("O:BA", "O:" + owner)), own=other) == said


@pytest.mark.parametrize("owner", ["SY", "BA", TI, "S-1-5-18", "S-1-5-32-544", "LA"])
def test_the_system_administrators_and_the_installer_service_may_own(owner):
    assert winlist.judge(CUT_FILE_AFTER.replace("O:BA", "O:" + owner).replace("<a machine>", MACHINE)) is None


@pytest.mark.parametrize("dacl", ["D:NO_ACCESS_CONTROL", ""])
def test_no_list_at_all_is_refused(dacl):
    text = "O:BAG:SY" + dacl
    assert winlist.judge(text) == "it has no access list at all: anyone may do anything to it"


def test_an_empty_list_lets_nobody_and_is_accepted():
    assert winlist.judge("O:BAG:SYD:P", secret=True) is None


def test_the_account_this_runs_as_owns_and_may_write_and_read_compared_whole_and_nothing_is_widened_unread():
    # B-2: measured, a folder Python makes for its user alone; the owner read whole beside the text
    assert winlist.judge(filled(OWN_MADE), secret=True) is None   # LA: the machine's administrator
    mine = filled(CUT).replace("O:BA", "O:" + OWN_SID)
    assert winlist.judge(mine, secret=True, own=OWN_SID) is None
    assert winlist.judge(mine, secret=True, own=OWN_SID.lower().replace("s-", "S-", 1)) is None
    assert winlist.judge(mine, secret=True).startswith("its owner is %s" % OWN_SID)   # own not read: not widened
    other = OWN_SID[:-4] + "1002"
    assert winlist.judge(mine, own=other).startswith("its owner is")
    assert winlist.judge(filled(CUT).replace("O:BA", "O:BU"), own=OWN_SID, owner=OWN_SID) is None   # read whole
    assert winlist.judge(filled(CUT).replace("O:BA", "O:BU"), own=OWN_SID, owner=other).startswith("its owner is BU")
    granted = USERS_MODIFY.replace(";;;BU)", ";;;%s)" % OWN_SID)
    assert winlist.judge(granted, secret=True, own=OWN_SID) is None
    assert "its list lets %s write data" % OWN_SID in winlist.judge(granted, own=other)
    assert winlist.judge(granted, own="BU").startswith("its owner and list are not a text this judge knows")
    assert winlist.judge(mine, owner="LA").startswith("its owner and list are not a text this judge knows")


def test_a_cut_list_must_not_inherit_and_a_folder_of_ours_judges_its_inherit_only_entries():
    assert winlist.judge(filled(CUT), secret=True, cut=True) is None
    assert winlist.judge(filled(MADE), cut=True) == "its list is not cut from what is above it: it inherits (not " \
                                                    "protected)"
    beneath = USERS_MODIFY.replace("(A;OICI;0x1301bf;;;BU)", "(A;OICIIO;0x1301bf;;;BU)")
    assert winlist.judge(beneath, secret=True) is None   # a file: not in force on it
    assert winlist.judge(beneath, ours=True) == (
        "its list lets BU (the ordinary users (S-1-5-32-545)) write data or add a file, append data or add a folder, "
        "write extended attributes, write attributes, delete what is made beneath it (the entry "
        "(A;OICIIO;0x1301bf;;;BU), inherit-only)")
    reading = beneath.replace("0x1301bf", "FR")
    assert winlist.judge(reading, ours=True) is None and "read data" in winlist.judge(reading, ours=True, secret=True)
    assert winlist.judge(PROGRAM_FILES, ours=True) is None   # beneath: CO, SY, BA, TI trusted; BU and AC read
    assert winlist.judge(beneath.replace("OICIIO", "IO"), ours=True) is None   # inherited by nothing


def test_one_function_reads_and_judges_a_path_and_no_fault_of_the_reading_escapes(tmp_path):
    there = tmp_path / "there"
    there.mkdir()
    (there / "a-file").write_bytes(b"x")
    texts = {str(there): filled(CUT), str(there / "a-file"): filled(CUT_FILE_AFTER)}
    reader = lambda path: (texts[path], None, None)   # noqa: E731
    assert winlist.judge_path(str(there), secret=True, cut=True, reader=reader) == (None, filled(CUT), None)
    texts[str(there)] = USERS_MODIFY.replace("(A;OICI;0x1301bf;;;BU)", "(A;OICIIO;0x1301bf;;;BU)")
    assert winlist.judge_path(str(there), reader=reader)[0].startswith("is not protected: its list lets BU")
    assert winlist.judge_path(str(there / "a-file"), reader=reader)[0] is None
    texts[str(there / "a-file")] = texts[str(there)]
    assert winlist.judge_path(str(there / "a-file"), reader=reader)[0] is None   # a file: nothing made beneath
    assert winlist.judge_path(str(there / "a-file"), reader=reader, ours=True)[0] is not None
    assert winlist.judge_path(str(there), reader=lambda p: (None, None, "GetNamedSecurityInfoW answered 5")) == (
        "could not have its owner and list read (GetNamedSecurityInfoW answered 5)", None, None)

    def raising(path):
        raise RuntimeError("a fault of the reading")
    assert winlist.judge_path(str(there), reader=raising)[0] == (
        "could not have its owner and list read (the reading failed (RuntimeError))")
    assert winlist.judge_path(str(tmp_path / "not-there"), reader=reader)[0] == "could not be looked at " \
                                                                                "(FileNotFoundError)"
    assert winlist.judge_path("a\0nul", reader=reader)[0].startswith("could not be looked at")
    linked = tmp_path / "linked"
    os.symlink(str(there), str(linked), target_is_directory=True)
    assert winlist.judge_path(str(linked), reader=reader) == ("is a link or a point of reparse", None, None)


def test_a_deny_entry_loosens_nothing_and_an_inherit_only_entry_is_not_in_force():
    assert winlist.judge(USERS_MODIFY.replace(")(A;OICI;0x1301bf;;;BU)", ")(D;OICI;FA;;;BU)(A;OICI;0x1301bf;;;BU)")) \
        == winlist.judge(USERS_MODIFY)
    assert winlist.judge(USERS_MODIFY.replace("(A;OICI;0x1301bf;;;BU)", "(D;;FA;;;WD)"), secret=True) is None
    assert winlist.judge(USERS_MODIFY.replace("(A;OICI;0x1301bf", "(A;OICIIO;0x1301bf"), secret=True) is None
    assert winlist.judge(USERS_MODIFY.replace("(A;OICI;0x1301bf", "(A;OICIID;0x1301bf")) is not None


@pytest.mark.parametrize("trustee", ["SY", "BA", TI, "OW", "CO", "S-1-5-18", "S-1-5-32-544", "S-1-3-4", "S-1-3-0"])
def test_the_trusted_may_hold_any_right(trustee):
    assert winlist.judge("O:BAG:SYD:P(A;;FA;;;%s)" % trustee, secret=True) is None


@pytest.mark.parametrize("text, words", [
    ("", "no text was given"),
    ("BAD:P", "does not begin with a part"),
    ("G:SYD:P", "the text says no owner"),
    ("O:BAD:P(A;;FA;;;SY)S:P", "the part 'S:' is not one this judge reads"),
    ("D:PO:BA", "the part 'O:' is not one this judge reads, or not in its place"),
    ("O:BAO:BA", "not in its place"),
    ("O:XYD:P", "the owner 'XY' is not a trustee"),
    ("O:BAG:S-1-5-21-<a machine>-513D:P", "not of printable ASCII"),   # the mask, unfilled
    ("O:BAG:S-1-5-21-x-513D:P", "the group 'S-1-5-21-x-513' is not a trustee"),
    ("O:BAD:PAI(A;;FA;;;SY", "not of the form flags and bracketed entries"),
    ("O:BAD:PQ(A;;FA;;;SY)", "the list's flags 'PQ': a flag this judge does not know"),
    ("O:BAD:P(XA;;FA;;;BU)", "its type 'XA' is not one this judge knows"),
    ("O:BAD:P(OA;;FA;;;BU)", "its type 'OA' is not one this judge knows"),
    ("O:BAD:P(AU;SA;FA;;;BU)", "its type 'AU' is not one this judge knows"),
    ("O:BAD:P(A;TP;FA;;;BU)", "a flag this judge does not know"),
    ("O:BAD:P(A;;FQ;;;BU)", "the rights 'FQ' of the entry (A;;FQ;;;BU) are not words"),
    ("O:BAD:P(A;;NW;;;BU)", "are not words this judge knows"),
    ("O:BAD:P(A;;0x200;;;BU)", "hold bits this judge does not know (0x200)"),
    ("O:BAD:P(A;;0x2000000;;;BU)", "hold bits this judge does not know"),
    ("O:BAD:P(A;;0xG;;;BU)", "are not words"),
    ("O:BAD:P(A;;FA;;;XY)", "its trustee 'XY' is not a trustee"),
    ("O:BAD:P(A;;FA;;;)", "its trustee '' is not a trustee"),
    ("O:BAD:P(A;;FA;;;SY;x)", "not of the six fields"),
    ("O:BAD:P(A;;FA;bf967aba-0de6-11d0-a285-00aa003049e2;;BU)", "names an object's type"),
    ("O:BAD:NO_ACCESS_CONTROL(A;;FA;;;SY)", "says no list (NO_ACCESS_CONTROL) and holds entries"),
    ("O:BA D:P", "not of printable ASCII"),
    ("O:baG:SYD:P", "the owner 'ba' is not a trustee"),
])
def test_a_text_the_parser_does_not_know_is_refused_in_words(text, words):
    said = winlist.judge(text)
    assert said.startswith("its owner and list are not a text this judge knows: ") and words in said, said
    assert winlist.judge(text, secret=True) == said


def test_what_is_not_a_text_is_refused():
    for given in (None, 7, b"O:BAD:P", "O:BAD:P" * 20000, "O:BAD:P(A;;FA;;;SY)\u00e9"):
        assert winlist.judge(given).startswith("its owner and list are not a text this judge knows")


def test_the_mask_bits_are_the_system_s_own():
    assert winlist.FILE_ALL_ACCESS == 0x1F01FF and winlist.FILE_GENERIC_READ == 0x120089
    assert winlist.FILE_GENERIC_WRITE == 0x120116 and winlist.FILE_GENERIC_EXECUTE == 0x1200A0
    assert winlist.mask_of("DCLCRPCR", "e") == winlist.FILE_WRITE_DATA | winlist.FILE_APPEND_DATA | \
        winlist.FILE_WRITE_EA | winlist.FILE_WRITE_ATTRIBUTES
    assert winlist.mask_of("GA", "e") == winlist.FILE_ALL_ACCESS
    assert winlist.mask_of("GXGR", "e") == winlist.FILE_GENERIC_READ | winlist.FILE_GENERIC_EXECUTE == 0x1200A9
    assert winlist.mask_of("0x1301bf", "e") == winlist.FILE_ALL_ACCESS & ~(
        winlist.FILE_DELETE_CHILD | winlist.WRITE_DAC | winlist.WRITE_OWNER)


def test_the_system_s_reading_on_windows_and_its_word_elsewhere(tmp_path):
    there = tmp_path / "a-folder"
    there.mkdir()
    if os.name != "nt":
        assert winlist.read(str(there)) == (None, None, winlist.NOT_WINDOWS)
        assert winlist.read("a\0nul", system="nt") == (None, None, "CreateFileW failed (the path holds a NUL)")
        assert winlist.make_closed(str(there), [winlist.SYSTEM_SID]) == winlist.NOT_WINDOWS
        assert winlist.own_account() == (None, winlist.NOT_WINDOWS)
        assert winlist.system_folder() == (None, winlist.NOT_WINDOWS)
        assert winlist.cut(str(there), [winlist.SYSTEM_SID]) == "the system's folder: " + winlist.NOT_WINDOWS
        return
    # Windows: the system's calls, on folders of the test's own; what they gave is said where an answer differs
    own, fault = winlist.own_account()
    assert fault is None and winlist.SID.match(own), fault
    text, owner, fault = winlist.read(str(there))
    assert fault is None and text.startswith("O:") and "D:" in text and winlist.SID.match(owner), (fault, text)
    assert winlist.parse(text)["list"] is not None
    assert winlist.judge(text, secret=True, own=own, owner=owner) is None, (text, owner, own)
    assert winlist.read(str(tmp_path / "not-there")) == (None, None, "CreateFileW answered 2")
    assert winlist.read("a\0nul")[2].startswith("CreateFileW failed")   # never raised
    assert winlist.read_whole(str(there))[3] & winlist.ATTRIBUTE_FOLDER   # D-11: the kind through the same handle
    closed = tmp_path / "made-closed"   # D-11: made with its list in the one call that makes it
    assert winlist.make_closed(str(closed), [winlist.SYSTEM_SID, winlist.ADMINISTRATORS_SID, own]) is None
    text, owner, fault = winlist.read(str(closed))
    # read on GitHub's Windows: made so, its list is written D:P(...) - PAI is how icacls leaves one (the engine
    # measured both forms)
    assert fault is None and re.search(r"D:P(AI)?\(A;OICI;FA;;;SY\)\(A;OICI;FA;;;BA\)", text), (fault, text)
    assert winlist.judge(text, secret=True, own=own, owner=owner, cut=True) is None, (text, owner)
    assert winlist.make_closed(str(closed), [winlist.SYSTEM_SID]) == "CreateDirectoryW answered 183"
    assert winlist.read(str(there), system="posix") == (None, None, winlist.NOT_WINDOWS)
    folder, fault = winlist.system_folder()
    assert fault is None and os.path.isfile(os.path.join(folder, "icacls.exe")), fault
    made = tmp_path / "made"
    made.mkdir()
    assert winlist.cut(str(made), [winlist.SYSTEM_SID, winlist.ADMINISTRATORS_SID, own]) is None
    answer, text, owner = winlist.judge_path(str(made), secret=True, own=own, cut=True)
    assert answer is None and text.split("D:")[1].startswith("PAI") or text.split("D:")[1].startswith("P("), (
        answer, text, owner)



def test_a_folder_of_ours_is_made_with_its_list_closed_in_the_one_call_and_the_kind_read_by_the_handle(tmp_path):
    # ADR-0010 D-11: the text a home is made with, and the kind the one handle gives, judged
    assert winlist.closed_text(["S-1-5-18", "S-1-5-32-544", "S-1-5-18"]) == (
        "D:PAI(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)")
    assert winlist.closed_text(["S-1-5-18", "not a SID"]) is None
    there = tmp_path / "x"
    there.mkdir()
    cut = filled(CUT)
    assert winlist.judge_path(str(there), reader=lambda p: (cut, None, None, 0x10))[0] is None
    assert winlist.judge_path(str(there), reader=lambda p: (cut, None, None, 0x410))[0] == (
        "is a link or a point of reparse")
    beneath = USERS_MODIFY.replace("(A;OICI;0x1301bf;;;BU)", "(A;OICIIO;0x1301bf;;;BU)")
    assert winlist.judge_path(str(there), reader=lambda p: (beneath, None, None, 0x10))[0] is not None   # a folder
    assert winlist.judge_path(str(there), reader=lambda p: (beneath, None, None, 0x20))[0] is None       # a file


def test_no_name_is_used_and_never_defined_in_the_modules_whose_windows_roads_linux_cannot_run():
    # read on GitHub's Windows (2026-12-01): two constants lost in a rewrite were a NameError there alone, in a road
    # that never raises - so every account "could not be read" and 37 tests and the install were red
    import ast
    import builtins
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raqib2")
    for name in ("winlist.py", "winnet.py", "winsvc.py", "wininstall.py", "service.py", "agent.py"):
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        known = set(dir(builtins)) | {"__file__"}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                known.add(node.name)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                known.update((alias.asname or alias.name).split(".")[0] for alias in node.names)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                known.add(node.id)
            elif isinstance(node, ast.arg):
                known.add(node.arg)
            elif isinstance(node, ast.ExceptHandler) and node.name:
                known.add(node.name)
        used = {(node.id, node.lineno) for node in ast.walk(tree)
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
        assert sorted(pair for pair in used if pair[0] not in known) == [], name


def test_a_private_file_is_written_byte_for_byte_on_every_system(tmp_path):
    # read on GitHub's Windows: opened without O_BINARY, every line's end was written there as two bytes
    from raqib2 import agent
    path = str(tmp_path / "a-file")
    agent.write_private(path, b"one\ntwo\n\x00three")
    with open(path, "rb") as handle:
        assert handle.read() == b"one\ntwo\n\x00three"
    assert sorted(os.listdir(str(tmp_path))) == ["a-file"]
