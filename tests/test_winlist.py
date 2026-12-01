"""ADR-0010 decision 3, Amendment A-2: the judge of a path's owner and list, pure, tested on every system against the
texts GitHub's Windows machine printed (docs/measurements/2026-12-01-windows-runner.md, its lines B). The machine's
part of a SID is masked there as `<a machine>`, and so it is written here; the test fills it with made-up numbers
before the text is judged (the group, where it stands, is parsed and not judged). The reading by the system's calls
is Windows' alone: on Windows it is read here on a folder of the test's own, elsewhere it says so."""

import os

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


def filled(text):
    return text.replace("<a machine>", MACHINE)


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
    assert said.startswith("its owner is %s" % filled(owner)) and said.endswith(
        "not the system, administrators or the system's installer service")


@pytest.mark.parametrize("owner", ["SY", "BA", TI, "S-1-5-18", "S-1-5-32-544"])
def test_the_system_administrators_and_the_installer_service_may_own(owner):
    assert winlist.judge(CUT_FILE_AFTER.replace("O:BA", "O:" + owner).replace("<a machine>", MACHINE)) is None


@pytest.mark.parametrize("dacl", ["D:NO_ACCESS_CONTROL", ""])
def test_no_list_at_all_is_refused(dacl):
    text = "O:BAG:SY" + dacl
    assert winlist.judge(text) == "it has no access list at all: anyone may do anything to it"


def test_an_empty_list_lets_nobody_and_is_accepted():
    assert winlist.judge("O:BAG:SYD:P", secret=True) is None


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
        assert winlist.read(str(there)) == (None, winlist.NOT_WINDOWS)
        return
    text, fault = winlist.read(str(there))   # Windows: the system's calls (the probe's), on a folder of the test's
    assert fault is None and text.startswith("O:") and "D:" in text
    assert winlist.parse(text)["list"] is not None
    assert winlist.read(str(tmp_path / "not-there")) == (None, "GetNamedSecurityInfoW answered 2")
    assert winlist.read(str(there), system="posix") == (None, winlist.NOT_WINDOWS)
