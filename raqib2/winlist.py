"""A path's owner and access list on Windows, and their judge (ADR-0010 decision 3, Amendment A-2): the standard
library alone.

read(path) - Windows alone - asks the system for the path's owner, group and access list (GetNamedSecurityInfoW,
SE_FILE_OBJECT, the owner, the group and the list) and has the system write them as text
(ConvertSecurityDescriptorToStringSecurityDescriptorW, SDDL revision 1) and the owner as its whole SID
(ConvertSidToStringSidW: the text names some accounts by a short name); what the system gave is freed with
LocalFree. It answers (text, owner, None), or (None, None, the fault in words with the system's code).
own_account() - Windows alone - answers (the SID of the process's own token's user, None) or (None, the fault):
never a thread's token, never a group (ADR-0010 B-2). cut(path, accounts) gives a folder of ours a list of its own,
inheritance cut, by the system's own icacls (B-4). None of them raises.

judge(text, secret=False, own=None, owner=None, ours=False, cut=False) is pure, and tested on every system against
the texts measured on GitHub's Windows machine (docs/measurements/2026-12-01-windows-runner.md). TRUSTED is the
system (SY), administrators (BA), the system's installer service (INSTALLER), the machine's built-in administrator
(LA: an administrator by definition), and own - the account the process runs as, given whole, compared whole with
the owner the reading gave whole and with a trustee's SID (where own was not read, nothing is widened). Also not
judged: the owner rights (OW), which name whoever owns, and the owner is judged; and the creator owner (CO), which
grants nothing in force - it is a placeholder, replaced by the creator's account when it is inherited. It answers
None (accepted) or the refusal's words:
- an owner that is not trusted (OW and CO are not owners);
- no list at all; where cut, a list that inherits from above (not protected, P);
- an entry in force on the thing itself (not inherit-only, IO) that allows one not trusted any right to write,
  append, delete, delete a child, change the list or take ownership (WRITE_RIGHTS, from the access mask); where
  ours (a folder of ours, B-3), an inherit-only entry that would allow it to what is made beneath;
- with secret, such an entry that allows any right to read (READ_RIGHTS);
- anything the parser does not know: a part, a flag of the list, an entry type, an entry flag, a right word, a bit
  of a mask, a trustee, a malformed text.
An entry that denies loosens nothing: it is parsed, and passes nothing. The group is parsed and not judged.

judge_path(path, ...) is the one function that reads and judges a path (B-5): what the agent, the rig and the
install call. A link or a point of reparse is refused, a reading that fails is refused with the system's code, and no
fault of the reading escapes it. Said, not judged (B-9): whoever holds the system's privilege to back up reads any
file whatever its list says, as root does on Linux.
"""

import os
import re
import stat
import subprocess

# Access-mask bits of a file or a folder (winnt.h). A folder's names of the same bits are said beside.
FILE_READ_DATA = 0x1            # a folder: list it
FILE_WRITE_DATA = 0x2           # a folder: add a file
FILE_APPEND_DATA = 0x4          # a folder: add a folder
FILE_READ_EA = 0x8
FILE_WRITE_EA = 0x10
FILE_EXECUTE = 0x20             # a folder: traverse it
FILE_DELETE_CHILD = 0x40
FILE_READ_ATTRIBUTES = 0x80
FILE_WRITE_ATTRIBUTES = 0x100
DELETE = 0x10000
READ_CONTROL = 0x20000
WRITE_DAC = 0x40000
WRITE_OWNER = 0x80000
SYNCHRONIZE = 0x100000
ACCESS_SYSTEM_SECURITY = 0x1000000
GENERIC_ALL = 0x10000000
GENERIC_EXECUTE = 0x20000000
GENERIC_WRITE = 0x40000000
GENERIC_READ = 0x80000000

FILE_ALL_ACCESS = 0x1F01FF       # STANDARD_RIGHTS_REQUIRED | SYNCHRONIZE | 0x1FF
FILE_GENERIC_READ = READ_CONTROL | FILE_READ_DATA | FILE_READ_ATTRIBUTES | FILE_READ_EA | SYNCHRONIZE   # 0x120089
FILE_GENERIC_WRITE = (READ_CONTROL | FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES | FILE_WRITE_EA | FILE_APPEND_DATA
                      | SYNCHRONIZE)                                                                  # 0x120116
FILE_GENERIC_EXECUTE = READ_CONTROL | FILE_READ_ATTRIBUTES | FILE_EXECUTE | SYNCHRONIZE                # 0x1200a0
GENERIC = ((GENERIC_ALL, FILE_ALL_ACCESS), (GENERIC_READ, FILE_GENERIC_READ), (GENERIC_WRITE, FILE_GENERIC_WRITE),
           (GENERIC_EXECUTE, FILE_GENERIC_EXECUTE))   # a generic right, as a file's rights
KNOWN_BITS = (0x1FF | DELETE | READ_CONTROL | WRITE_DAC | WRITE_OWNER | SYNCHRONIZE | ACCESS_SYSTEM_SECURITY
              | GENERIC_ALL | GENERIC_EXECUTE | GENERIC_WRITE | GENERIC_READ)

# The rights refused to another, in the order they are said.
WRITE_RIGHTS = ((FILE_WRITE_DATA, "write data or add a file"), (FILE_APPEND_DATA, "append data or add a folder"),
                (FILE_WRITE_EA, "write extended attributes"), (FILE_DELETE_CHILD, "delete a child"),
                (FILE_WRITE_ATTRIBUTES, "write attributes"), (DELETE, "delete"), (WRITE_DAC, "change the list"),
                (WRITE_OWNER, "take ownership"), (ACCESS_SYSTEM_SECURITY, "change the audit list"))
READ_RIGHTS = ((FILE_READ_DATA, "read data or list the folder"), (FILE_READ_EA, "read extended attributes"),
               (FILE_EXECUTE, "execute or traverse"), (FILE_READ_ATTRIBUTES, "read attributes"),
               (READ_CONTROL, "read the list"))

# The right words of the text (SDDL), each as its mask. The words of the directory service name the low bits of
# any object; on a file they are the file's rights (the measured (A;CI;DCLCRPCR;;;BU) is "add a file, add a folder,
# write extended attributes, write attributes"). The registry's words are their masks, judged as a file's bits.
RIGHT_WORDS = {
    "GA": GENERIC_ALL, "GR": GENERIC_READ, "GW": GENERIC_WRITE, "GX": GENERIC_EXECUTE,
    "RC": READ_CONTROL, "SD": DELETE, "WD": WRITE_DAC, "WO": WRITE_OWNER,
    "CC": 0x1, "DC": 0x2, "LC": 0x4, "SW": 0x8, "RP": 0x10, "WP": 0x20, "DT": 0x40, "LO": 0x80, "CR": 0x100,
    "FA": FILE_ALL_ACCESS, "FR": FILE_GENERIC_READ, "FW": FILE_GENERIC_WRITE, "FX": FILE_GENERIC_EXECUTE,
    "KA": 0xF003F, "KR": 0x20019, "KW": 0x20006, "KX": 0x20019,
}
LIST_FLAGS = ("NO_ACCESS_CONTROL", "AI", "AR", "P")   # the list's own flags; longest first
NO_LIST = "NO_ACCESS_CONTROL"
ENTRY_TYPES = ("A", "D")                               # allow, deny: the types of a file's list
ENTRY_FLAGS = ("OI", "CI", "NP", "IO", "ID")           # object and container inherit, no propagate, inherit-only,
INHERIT_ONLY = "IO"                                    # inherited

SYSTEM, ADMINISTRATORS, OWNER_RIGHTS, CREATOR_OWNER, ADMINISTRATOR = "SY", "BA", "OW", "CO", "LA"
SYSTEM_SID, ADMINISTRATORS_SID = "S-1-5-18", "S-1-5-32-544"
# NT SERVICE\TrustedInstaller: the system's installer service, the owner of the folder for programs (measured)
INSTALLER = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
OWNERS = (SYSTEM, ADMINISTRATORS, INSTALLER, ADMINISTRATOR)
TRUSTED = OWNERS + (OWNER_RIGHTS, CREATOR_OWNER)
OWNERS_SAID = ("the system, administrators, the system's installer service, the machine's administrator or the "
               "account this runs as")
NUMBERED = {"S-1-5-18": SYSTEM, "S-1-5-32-544": ADMINISTRATORS, "S-1-3-4": OWNER_RIGHTS, "S-1-3-0": CREATOR_OWNER}
# The SID strings of SDDL's own (the two letters a text may carry for a trustee); a few with their names.
ALIASES = frozenset((
    "AA AC AN AO AP AS AU BA BG BO BU CA CD CG CN CO CY DA DC DD DG DU EA ED EK ER ES HA HI IS IU KA LA LG LS LU LW "
    "ME MP MU NO NS NU OW PA PO PS PU RA RC RD RE RM RO RS RU SA SI SO SS SU SY UD WD WR").split())
NAMES = {
    "SY": "the system", "BA": "administrators", INSTALLER: "the system's installer service",
    "LA": "the machine's administrator",
    "BU": "the ordinary users (S-1-5-32-545)", "AU": "the authenticated users (S-1-5-11)",
    "WD": "everyone (S-1-1-0)", "IU": "the interactive users (S-1-5-4)", "BG": "the guests (S-1-5-32-546)",
    "AN": "the anonymous (S-1-5-7)", "AC": "all application packages (S-1-15-2-1)",
    "S-1-15-2-2": "all restricted application packages", "NU": "the network's logons (S-1-5-2)",
    "PU": "the power users (S-1-5-32-547)", "LS": "the local service (S-1-5-19)",
    "NS": "the network service (S-1-5-20)", "SU": "the service logons (S-1-5-6)",
}
SID = re.compile(r"S-1-[0-9]{1,12}(-[0-9]{1,10}){0,15}\Z")
HEX = re.compile(r"0[xX][0-9a-fA-F]{1,8}\Z")
TEXT_MOST = 64 * 1024   # a text longer is not one this judge reads


class Unknown(ValueError):
    """A text, or a part of one, the parser does not know: refused in its words."""


def named(trustee):
    """A trustee as the words say it: its text, and its name where it is known."""
    name = NAMES.get(trustee)
    return "%s (%s)" % (trustee, name) if name else trustee


def trustee_of(text, what):
    """A trustee's text: one of SDDL's aliases or a SID's string, the four this judge names by number as their
    aliases; anything else is not known."""
    if text in ALIASES:
        return text
    if SID.match(text):
        return NUMBERED.get(text, text)
    raise Unknown("%s %r is not a trustee this judge knows" % (what, text[:80]))


def mask_of(text, entry):
    """The access mask of an entry's rights: a hexadecimal mask, or SDDL's words, two letters each."""
    if HEX.match(text):
        mask = int(text, 16)
    elif text and len(text) % 2 == 0 and all(text[i:i + 2] in RIGHT_WORDS for i in range(0, len(text), 2)):
        mask = 0
        for i in range(0, len(text), 2):
            mask |= RIGHT_WORDS[text[i:i + 2]]
    else:
        raise Unknown("the rights %r of the entry %s are not words this judge knows" % (text[:80], entry))
    if mask & ~KNOWN_BITS & 0xFFFFFFFF:
        raise Unknown("the rights of the entry %s hold bits this judge does not know (0x%x)" % (
            entry, mask & ~KNOWN_BITS))
    for generic, specific in GENERIC:
        if mask & generic:
            mask = (mask & ~generic) | specific
    return mask


def flags_of(text, known, what):
    """A run of flags, each one of known (longest first, as SDDL writes them run together)."""
    found, rest = [], text
    while rest:
        word = next((k for k in known if rest.startswith(k)), None)
        if word is None:
            raise Unknown("%s %r: a flag this judge does not know" % (what, text[:80]))
        found.append(word)
        rest = rest[len(word):]
    return found


def entry_of(text):
    """One entry, (type, flags, mask, trustee), of its text between its brackets."""
    shown = "(%s)" % text[:120]
    fields = text.split(";")
    if len(fields) != 6:
        raise Unknown("the entry %s is not of the six fields of a file's entry" % shown)
    kind, flags, rights, guid, inherited_guid, trustee = fields
    if kind not in ENTRY_TYPES:
        raise Unknown("the entry %s: its type %r is not one this judge knows" % (shown, kind[:20]))
    if guid or inherited_guid:
        raise Unknown("the entry %s names an object's type, which a file's entry does not" % shown)
    return kind, flags_of(flags, ENTRY_FLAGS, "the entry %s, its flags" % shown), mask_of(rights, shown), \
        trustee_of(trustee, "the entry %s: its trustee" % shown), shown


def parse(text):
    """{"owner", "group", "list"} of a text: "list" None where the text holds no list, else (its flags, its
    entries). Unknown where any part of it is not known."""
    if not isinstance(text, str) or not text:
        raise Unknown("no text was given")
    if len(text) > TEXT_MOST or not text.isascii() or any(ord(ch) < 33 or ord(ch) == 127 for ch in text):
        raise Unknown("the text is not one this judge reads (too long, or not of printable ASCII)")
    colons = [i for i, ch in enumerate(text) if ch == ":"]
    if not colons or colons[0] != 1:
        raise Unknown("the text does not begin with a part (O:, G:, D:)")
    parts, keys = {}, []
    for n, at in enumerate(colons):
        key = text[at - 1]
        end = colons[n + 1] - 1 if n + 1 < len(colons) else len(text)
        if key not in "OGD" or (keys and "OGD".index(key) <= "OGD".index(keys[-1])):
            raise Unknown("the part %r is not one this judge reads, or not in its place" % text[at - 1:at + 1])
        keys.append(key)
        parts[key] = text[at + 1:end]
    if "O" not in parts:
        raise Unknown("the text says no owner")
    found = {"owner": trustee_of(parts["O"], "the owner"), "group": None, "list": None}
    if "G" in parts:
        found["group"] = trustee_of(parts["G"], "the group")
    if "D" in parts:
        whole = re.fullmatch(r"([A-Z_]*)((?:\([^()]*\))*)", parts["D"])
        if not whole:
            raise Unknown("the list %r is not of the form flags and bracketed entries" % parts["D"][:120])
        flags = flags_of(whole.group(1), LIST_FLAGS, "the list's flags")
        entries = [entry_of(one) for one in re.findall(r"\(([^()]*)\)", whole.group(2))]
        if NO_LIST in flags:
            if entries:
                raise Unknown("the list says no list (%s) and holds entries" % NO_LIST)
        else:
            found["list"] = (flags, entries)
    return found


def said(mask, rights):
    return [words for bit, words in rights if mask & bit]


def same(sid, own):
    """A trustee's or an owner's whole SID is the account this runs as (B-2): compared whole; never where own is
    not known."""
    return bool(own) and isinstance(sid, str) and bool(SID.match(sid)) and sid.upper() == own.upper()


def judge(text, secret=False, own=None, owner=None, ours=False, cut=False):
    """None where the text is accepted (A-2, B-2, B-3, B-4); else the refusal's words. secret: another may not read
    either. own: the account this runs as, whole (None: not read, nothing widened). owner: the owner as the reading
    gave it whole. ours: a folder of ours, whose inherit-only entries are judged for what is made beneath. cut: its
    list must not inherit from above."""
    try:
        found = parse(text)
        if own is not None and not SID.match(own):
            raise Unknown("the account this runs as %r is not a SID" % own[:80])
        if owner is not None and not SID.match(owner):
            raise Unknown("the owner %r, read whole, is not a SID" % owner[:80])
    except Unknown as exc:
        return "its owner and list are not a text this judge knows: %s" % exc
    refusals = []
    if found["owner"] not in OWNERS and not same(owner or found["owner"], own):
        refusals.append("its owner is %s, not %s" % (named(found["owner"]), OWNERS_SAID))
    if found["list"] is None:
        refusals.append("it has no access list at all: anyone may do anything to it")
        return "; ".join(refusals)
    flags, entries = found["list"]
    if cut and "P" not in flags:
        refusals.append("its list is not cut from what is above it: it inherits (not protected)")
    for kind, entry_flags, mask, trustee, shown in entries:
        if kind != "A" or trustee in TRUSTED or same(trustee, own):
            continue
        rights = said(mask, WRITE_RIGHTS) + (said(mask, READ_RIGHTS) if secret else [])
        if not rights:
            continue
        if INHERIT_ONLY not in entry_flags:
            refusals.append("its list lets %s %s (the entry %s, in force on it)" % (
                named(trustee), ", ".join(rights), shown))
        elif ours and ("OI" in entry_flags or "CI" in entry_flags):
            refusals.append("its list lets %s %s what is made beneath it (the entry %s, inherit-only)" % (
                named(trustee), ", ".join(rights), shown))
    return "; ".join(refusals) or None


def judge_path(path, secret=False, own=None, ours=None, cut=False, reader=None):
    """B-5: (None where accepted, else the refusal's words to follow the path; the text read; the owner read
    whole). A link or a point of reparse is refused; a reading that fails is refused with its code; no fault of the
    reading escapes. ours: None, a folder is ours (its inherit-only entries judged). reader: read_whole, or a test's (three items, or four with the kind)."""
    try:
        st = os.lstat(path)
    except (OSError, ValueError, TypeError) as exc:
        return "could not be looked at (%s)" % type(exc).__name__, None, None
    if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return "is a link or a point of reparse", None, None
    try:
        got = (reader or read_whole)(path)
        text, owner, fault = got[:3]
        kind = got[3] if len(got) > 3 else None
    except Exception as exc:   # no fault of the reading escapes it: it is a refusal
        text, owner, fault, kind = None, None, "the reading failed (%s)" % type(exc).__name__, None
    if fault is not None:
        return "could not have its owner and list read (%s)" % fault, None, None
    if kind is not None and kind & ATTRIBUTE_REPARSE:   # D-11: the kind read through the same handle
        return "is a link or a point of reparse", None, None
    folder = stat.S_ISDIR(st.st_mode) if kind is None else bool(kind & ATTRIBUTE_FOLDER)
    answer = judge(text, secret=secret, own=own, owner=owner, cut=cut, ours=folder if ours is None else ours)
    return (None if answer is None else "is not protected: %s" % answer), text, owner


# --- the reading, Windows alone -------------------------------------------------------------------------------------

SE_FILE_OBJECT = 1
OWNER_SECURITY_INFORMATION, GROUP_SECURITY_INFORMATION, DACL_SECURITY_INFORMATION = 0x1, 0x2, 0x4
ASKED = OWNER_SECURITY_INFORMATION | GROUP_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION
SDDL_REVISION_1 = 1
NOT_WINDOWS = "the system's access lists are read on Windows alone"


def windows(system):
    return (system or os.name) == "nt"


def calls():
    """The system's calls these readings make, with their signatures; raises where they cannot be had."""
    import ctypes
    from ctypes import wintypes
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    out = ctypes.POINTER(ctypes.c_void_p)

    def fn(dll, name, restype, *argtypes):
        f = getattr(dll, name)
        f.restype, f.argtypes = restype, list(argtypes)
        return f
    return {
        "ctypes": ctypes, "wintypes": wintypes,
        "get": fn(advapi, "GetNamedSecurityInfoW", wintypes.DWORD, wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD,
                  out, out, out, out, out),
        "text": fn(advapi, "ConvertSecurityDescriptorToStringSecurityDescriptorW", wintypes.BOOL, ctypes.c_void_p,
                   wintypes.DWORD, wintypes.DWORD, out, ctypes.POINTER(wintypes.ULONG)),
        "sid": fn(advapi, "ConvertSidToStringSidW", wintypes.BOOL, ctypes.c_void_p, out),
        "open_token": fn(advapi, "OpenProcessToken", wintypes.BOOL, wintypes.HANDLE, wintypes.DWORD,
                         ctypes.POINTER(wintypes.HANDLE)),
        "token_information": fn(advapi, "GetTokenInformation", wintypes.BOOL, wintypes.HANDLE, ctypes.c_int,
                                ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)),
        "process": fn(kernel, "GetCurrentProcess", wintypes.HANDLE),
        "close": fn(kernel, "CloseHandle", wintypes.BOOL, wintypes.HANDLE),
        "free": fn(kernel, "LocalFree", ctypes.c_void_p, ctypes.c_void_p),
        "system_folder": fn(kernel, "GetSystemDirectoryW", wintypes.UINT, wintypes.LPWSTR, wintypes.UINT),
        "open": fn(kernel, "CreateFileW", wintypes.HANDLE, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                   ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE),
        "info": fn(kernel, "GetFileInformationByHandle", wintypes.BOOL, wintypes.HANDLE, ctypes.c_void_p),
        "get_handle": fn(advapi, "GetSecurityInfo", wintypes.DWORD, wintypes.HANDLE, ctypes.c_int, wintypes.DWORD,
                         out, out, out, out, out),
        "descriptor": fn(advapi, "ConvertStringSecurityDescriptorToSecurityDescriptorW", wintypes.BOOL,
                         wintypes.LPCWSTR, wintypes.DWORD, out, ctypes.POINTER(wintypes.ULONG)),
        "make": fn(kernel, "CreateDirectoryW", wintypes.BOOL, wintypes.LPCWSTR, ctypes.c_void_p),
    }


def sid_text(c, sid):
    """A SID's whole text by ConvertSidToStringSidW, its string freed; (text, None) or (None, the fault)."""
    ctypes = c["ctypes"]
    if not sid:
        return None, "no SID was given"
    out = ctypes.c_void_p()
    if not c["sid"](sid, ctypes.byref(out)):
        return None, "ConvertSidToStringSidW answered %d" % ctypes.get_last_error()
    try:
        text = ctypes.wstring_at(out.value)[:200] if out.value else ""
    finally:
        c["free"](out)
    return (text, None) if SID.match(text) else (None, "ConvertSidToStringSidW gave no SID")


READ_ASKED = READ_CONTROL | FILE_READ_ATTRIBUTES          # the handle's rights: its list and its kind
SHARED = 0x7                                             # FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE
OPEN_EXISTING = 3
NOT_FOLLOWED = 0x02000000 | 0x00200000                   # FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT
ATTRIBUTE_FOLDER, ATTRIBUTE_REPARSE = 0x10, 0x400
INVALID = (1 << 64) - 1


def read(path, system=None):
    """(the path's owner, group and list as the system writes them, its owner's whole SID, None), or (None, None,
    the fault in words): never raises. system: os.name, as a test gives it. read_whole's first three."""
    return read_whole(path, system)[:3]


def read_whole(path, system=None):
    """ADR-0010 D-11: (text, owner, None, attributes) read through ONE handle on the name itself, a link not
    followed - CreateFileW with READ_CONTROL and the attributes' right, for a folder and for the name itself (backup
    semantics, the point of reparse opened as such); GetFileInformationByHandle for its kind; GetSecurityInfo on the
    handle for its owner, group and list; the same text as before. A point of reparse is a fault. (None, None, the
    fault, None) otherwise: never raises."""
    if not windows(system):
        return None, None, NOT_WINDOWS, None
    if "\0" in str(path):   # read on GitHub's Windows: the system's call reads such a path up to it - another path
        return None, None, "CreateFileW failed (the path holds a NUL)", None
    try:
        c = calls()
    except Exception as exc:   # the calls could not be had: said, never raised
        return None, None, "the system's calls could not be had (%s)" % type(exc).__name__, None
    ctypes, wintypes = c["ctypes"], c["wintypes"]
    try:
        handle = c["open"](str(path), READ_ASKED, SHARED, None, OPEN_EXISTING, NOT_FOLLOWED, None)
    except Exception as exc:   # ctypes.ArgumentError among them: a path the conversion refuses
        return None, None, "CreateFileW failed (%s)" % type(exc).__name__, None
    if not handle or handle in (INVALID, INVALID >> 32):
        return None, None, "CreateFileW answered %d" % ctypes.get_last_error(), None
    try:
        info = (wintypes.DWORD * 13)()
        if not c["info"](handle, ctypes.byref(info)):
            return None, None, "GetFileInformationByHandle answered %d" % ctypes.get_last_error(), None
        attributes = int(info[0])
        if attributes & ATTRIBUTE_REPARSE:
            return None, None, "it is a link or a point of reparse (read through its own handle)", attributes
        owner, group, dacl, sacl, descriptor = (ctypes.c_void_p() for _ in range(5))
        code = c["get_handle"](handle, SE_FILE_OBJECT, ASKED, ctypes.byref(owner), ctypes.byref(group),
                               ctypes.byref(dacl), ctypes.byref(sacl), ctypes.byref(descriptor))
        if code != 0:
            return None, None, "GetSecurityInfo answered %d" % code, None
        try:
            text, size = ctypes.c_void_p(), wintypes.ULONG()
            if not c["text"](descriptor, SDDL_REVISION_1, ASKED, ctypes.byref(text), ctypes.byref(size)):
                return None, None, ("ConvertSecurityDescriptorToStringSecurityDescriptorW answered %d"
                                    % ctypes.get_last_error()), None
            try:
                if not text.value:
                    return None, None, "ConvertSecurityDescriptorToStringSecurityDescriptorW gave no text", None
                written = ctypes.wstring_at(text.value)[:TEXT_MOST + 1]
            finally:
                c["free"](text)
            whole, fault = sid_text(c, owner.value)   # the owner points into the descriptor: freed with it alone
            if fault is not None:
                return None, None, "the owner's SID: %s" % fault, None
            return written, whole, None, attributes
        finally:
            c["free"](descriptor)
    except Exception as exc:
        return None, None, "the text of the list could not be had (%s)" % type(exc).__name__, None
    finally:
        c["close"](handle)


def closed_text(accounts):
    """The list a folder of ours is made with (D-11): protected, full control for each account given, inherited by
    what is made beneath; None where an account is not a SID."""
    entries = []
    for sid in accounts:
        if not isinstance(sid, str) or not SID.match(sid):
            return None
        if "(A;OICI;FA;;;%s)" % sid not in entries:
            entries.append("(A;OICI;FA;;;%s)" % sid)
    return "D:PAI" + "".join(entries)


def make_closed(path, accounts, system=None):
    """ADR-0010 D-11: a folder made with its list closed to the accounts given in the ONE call that makes it (the
    list's text made a descriptor by ConvertStringSecurityDescriptorToSecurityDescriptorW, then CreateDirectoryW
    with it); where it fails nothing is made. None, or the fault in words: never raises."""
    if not windows(system):
        return NOT_WINDOWS
    text = closed_text(accounts)
    if text is None:
        return "an account given is not a SID"
    try:
        c = calls()
        ctypes, wintypes = c["ctypes"], c["wintypes"]
        descriptor, size = ctypes.c_void_p(), wintypes.ULONG()
        if not c["descriptor"](text, SDDL_REVISION_1, ctypes.byref(descriptor), ctypes.byref(size)):
            return "the list's text was not taken (%d)" % ctypes.get_last_error()
        try:
            class Attributes(ctypes.Structure):
                _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p),
                            ("bInheritHandle", wintypes.BOOL)]
            given = Attributes(ctypes.sizeof(Attributes), descriptor, False)
            if not c["make"](str(path), ctypes.byref(given)):
                return "CreateDirectoryW answered %d" % ctypes.get_last_error()
            return None
        finally:
            c["free"](descriptor)
    except Exception as exc:
        return "the folder could not be made closed (%s)" % type(exc).__name__


ERROR_INSUFFICIENT_BUFFER = 122


TOKEN_QUERY = 0x0008            # the right to ask a token what it is
TOKEN_USER = 1                  # GetTokenInformation's class TokenUser


def own_account(system=None):
    """B-2: (the SID of the process's own token's user, None), or (None, the fault): never raises. Never a thread's
    token, never a group."""
    if not windows(system):
        return None, NOT_WINDOWS
    try:
        c = calls()
    except Exception as exc:
        return None, "the system's calls could not be had (%s)" % type(exc).__name__
    ctypes, wintypes = c["ctypes"], c["wintypes"]
    try:
        token = wintypes.HANDLE()
        if not c["open_token"](c["process"](), TOKEN_QUERY, ctypes.byref(token)):
            return None, "OpenProcessToken answered %d" % ctypes.get_last_error()
        try:
            needed = wintypes.DWORD(0)
            c["token_information"](token, TOKEN_USER, None, 0, ctypes.byref(needed))
            if not 0 < needed.value <= 4096:
                return None, "GetTokenInformation answered %d" % ctypes.get_last_error()
            buffer = ctypes.create_string_buffer(needed.value)
            if not c["token_information"](token, TOKEN_USER, buffer, needed, ctypes.byref(needed)):
                return None, "GetTokenInformation answered %d" % ctypes.get_last_error()
            sid = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0]   # TOKEN_USER.User.Sid, its first field
            return sid_text(c, sid)
        finally:
            c["close"](token)
    except Exception as exc:
        return None, "the process's account could not be read (%s)" % type(exc).__name__


def system_folder(system=None):
    """(the system's own folder of programs, by GetSystemDirectoryW, None) or (None, the fault): never raises."""
    if not windows(system):
        return None, NOT_WINDOWS
    try:
        c = calls()
        ctypes = c["ctypes"]
        buffer = ctypes.create_unicode_buffer(1024)
        length = c["system_folder"](buffer, 1024)
        if not 0 < length < 1024:
            return None, "GetSystemDirectoryW answered %d" % ctypes.get_last_error()
        return buffer.value, None
    except Exception as exc:
        return None, "the system's folder could not be read (%s)" % type(exc).__name__


def cut(path, accounts, system=None, run=None):
    """B-4: the list of a folder of ours made its own - inheritance cut, full control for each account given,
    inherited by what is made beneath - by the system's own icacls, named by its whole path; None, or the fault in
    words. run: subprocess.run, or a test's."""
    folder, fault = system_folder(system)
    if fault is not None:
        return "the system's folder: %s" % fault
    grants = []
    for sid in accounts:
        if not isinstance(sid, str) or not SID.match(sid):
            return "%r is not an account's SID" % (sid,)
        if "*%s:(OI)(CI)F" % sid not in grants:
            grants.append("*%s:(OI)(CI)F" % sid)
    try:
        done = (run or subprocess.run)([os.path.join(folder, "icacls.exe"), str(path), "/inheritance:r", "/grant:r"]
                                       + grants, capture_output=True, timeout=60)
    except Exception as exc:
        return "icacls could not be run (%s)" % type(exc).__name__
    return None if done.returncode == 0 else "icacls answered %d" % done.returncode
