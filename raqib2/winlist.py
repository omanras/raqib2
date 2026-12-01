"""A path's owner and access list on Windows, and their judge (ADR-0010 decision 3, Amendment A-2): the standard
library alone.

read(path) - Windows alone - asks the system for the path's owner, group and access list (GetNamedSecurityInfoW,
SE_FILE_OBJECT, the owner, the group and the list) and has the system write them as text
(ConvertSecurityDescriptorToStringSecurityDescriptorW, SDDL revision 1); what the system gave is freed with
LocalFree. It answers (text, None), or (None, the fault in words with the system's code): it never raises.

judge(text, secret=False) is pure, and tested on every system against the texts measured on GitHub's Windows
machine (docs/measurements/2026-12-01-windows-runner.md). It answers None (accepted) or the refusal's words:
- an owner that is not the system (SY), administrators (BA) or the system's installer service (INSTALLER);
- no list at all;
- an entry in force on the thing itself (not inherit-only, IO) that allows a trustee other than SY, BA, INSTALLER,
  the owner rights (OW) or the creator owner (CO) - those two name whoever owns, and the owner is judged - any right
  to write, append, delete, delete a child, change the list or take ownership (WRITE_RIGHTS, from the access mask);
- with secret, such an entry that allows any right to read (READ_RIGHTS);
- anything the parser does not know: a part, a flag of the list, an entry type, an entry flag, a right word, a bit
  of a mask, a trustee, a malformed text.
An entry that denies loosens nothing: it is parsed, and passes nothing. The group is parsed and not judged.
"""

import re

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

SYSTEM, ADMINISTRATORS, OWNER_RIGHTS, CREATOR_OWNER = "SY", "BA", "OW", "CO"
# NT SERVICE\TrustedInstaller: the system's installer service, the owner of the folder for programs (measured)
INSTALLER = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
OWNERS = (SYSTEM, ADMINISTRATORS, INSTALLER)
TRUSTED = (SYSTEM, ADMINISTRATORS, INSTALLER, OWNER_RIGHTS, CREATOR_OWNER)
NUMBERED = {"S-1-5-18": SYSTEM, "S-1-5-32-544": ADMINISTRATORS, "S-1-3-4": OWNER_RIGHTS, "S-1-3-0": CREATOR_OWNER}
# The SID strings of SDDL's own (the two letters a text may carry for a trustee); a few with their names.
ALIASES = frozenset((
    "AA AC AN AO AP AS AU BA BG BO BU CA CD CG CN CO CY DA DC DD DG DU EA ED EK ER ES HA HI IS IU KA LA LG LS LU LW "
    "ME MP MU NO NS NU OW PA PO PS PU RA RC RD RE RM RO RS RU SA SI SO SS SU SY UD WD WR").split())
NAMES = {
    "SY": "the system", "BA": "administrators", INSTALLER: "the system's installer service",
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


def judge(text, secret=False):
    """None where the text is accepted (A-2); else the refusal's words. secret: another may not read either."""
    try:
        found = parse(text)
    except Unknown as exc:
        return "its owner and list are not a text this judge knows: %s" % exc
    refusals = []
    if found["owner"] not in OWNERS:
        refusals.append("its owner is %s, not the system, administrators or the system's installer service" %
                        named(found["owner"]))
    if found["list"] is None:
        refusals.append("it has no access list at all: anyone may do anything to it")
        return "; ".join(refusals)
    _flags, entries = found["list"]
    for kind, flags, mask, trustee, shown in entries:
        if kind != "A" or INHERIT_ONLY in flags or trustee in TRUSTED:
            continue
        rights = said(mask, WRITE_RIGHTS) + (said(mask, READ_RIGHTS) if secret else [])
        if rights:
            refusals.append("its list lets %s %s (the entry %s, in force on it)" % (
                named(trustee), ", ".join(rights), shown))
    return "; ".join(refusals) or None


# --- the reading, Windows alone -------------------------------------------------------------------------------------

SE_FILE_OBJECT = 1
OWNER_SECURITY_INFORMATION, GROUP_SECURITY_INFORMATION, DACL_SECURITY_INFORMATION = 0x1, 0x2, 0x4
ASKED = OWNER_SECURITY_INFORMATION | GROUP_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION
SDDL_REVISION_1 = 1
NOT_WINDOWS = "the system's access lists are read on Windows alone"


def read(path, system=None):
    """(the path's owner, group and list as the system writes them, None), or (None, the fault in words): never
    raises. system: os.name, as a test gives it."""
    import os
    if (system or os.name) != "nt":
        return None, NOT_WINDOWS
    try:
        import ctypes
        from ctypes import wintypes
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        get = advapi.GetNamedSecurityInfoW
        get.restype = wintypes.DWORD
        get.argtypes = [wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
                        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
                        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p)]
        convert = advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW
        convert.restype = wintypes.BOOL
        convert.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
                            ctypes.POINTER(wintypes.ULONG)]
        free = kernel.LocalFree
        free.restype = ctypes.c_void_p
        free.argtypes = [ctypes.c_void_p]
    except (OSError, AttributeError, ImportError) as exc:
        return None, "the system's calls could not be had (%s)" % type(exc).__name__
    owner, group, dacl, sacl, descriptor = (ctypes.c_void_p() for _ in range(5))
    try:
        code = get(str(path), SE_FILE_OBJECT, ASKED, ctypes.byref(owner), ctypes.byref(group), ctypes.byref(dacl),
                   ctypes.byref(sacl), ctypes.byref(descriptor))
    except (OSError, ValueError, TypeError) as exc:
        return None, "GetNamedSecurityInfoW failed (%s)" % type(exc).__name__
    if code != 0:
        return None, "GetNamedSecurityInfoW answered %d" % code
    try:
        text, size = ctypes.c_void_p(), wintypes.ULONG()
        if not convert(descriptor, SDDL_REVISION_1, ASKED, ctypes.byref(text), ctypes.byref(size)):
            return None, "ConvertSecurityDescriptorToStringSecurityDescriptorW answered %d" % ctypes.get_last_error()
        try:
            if not text.value:
                return None, "ConvertSecurityDescriptorToStringSecurityDescriptorW gave no text"
            return ctypes.wstring_at(text.value), None
        finally:
            free(text)
    except (OSError, ValueError, TypeError) as exc:
        return None, "the text of the list could not be had (%s)" % type(exc).__name__
    finally:
        free(descriptor)
