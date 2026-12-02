"""Windows: the protected places, watched (Raqib 2, ADR-0014 decisions 2, 4, 5 and 7 with Amendments A, B, C and F;
tasks P4.2, P4.2b, P4.2c and P4.2d) - the Windows side of the one feed raqib/protected.py is on Linux: one form of the
places file, one form of the line, one placing, the same two rules.

P4.2d (F-2, decision D-1): two opens of a place, and when each is made. The HOLD (HOLD_ACCESS:
ACCESS_SYSTEM_SECURITY, READ_CONTROL, FILE_READ_ATTRIBUTES and FILE_READ_DATA; shared to read and write, not to
delete) is weighed by the system against other programs' opens: while it lasts, an open of the place that does not
share reading, and a rename or a removal of it, are refused. It is taken around the setting of the watch's entry and
the taking of it back alone, and the watch says so each time (HELD_SAID). The LOOK (LOOK_ACCESS:
ACCESS_SYSTEM_SECURITY, to read the audit list, and FILE_READ_ATTRIBUTES, for the identity - no right of data, no
DELETE; shared to read, write and delete) is what a round asks of a place set, what a setting asks first to judge
the list, and what a taking back asks first to find the very place: the system never weighs it, and it refuses
nobody. Between a look and a later setting the place may be swapped: the setting's hold reads it again held to the
look's identity, and the path once more after, before the place is said watched. Measured on GitHub's Windows (the
rig's fifth part): for P4.2b, a handle of ACCESS_SYSTEM_SECURITY, READ_CONTROL and FILE_READ_ATTRIBUTES read a
place's identity and audit list, and did not stop a child's rename of it; for P4.2c, the hold with FILE_READ_DATA
did (exit 1: another process holds it), and clear_held_list left the place and a child with no list and the mark as
found. The identity through a handle of FILE_READ_ATTRIBUTES alone is measured too: ident() asks it so, and read it
at every setting. For P4.2d the look first asked ACCESS_SYSTEM_SECURITY and FILE_READ_ATTRIBUTES alone, and on
the machine a reading through it of a place's owner, access list and audit list was refused (GetSecurityInfo,
error 5): the look asks READ_CONTROL again, as the handle measured for P4.2b did. READ_CONTROL is no right of data:
the system weighs FILE_READ_DATA, _WRITE_DATA, _APPEND_DATA, _EXECUTE and DELETE against another's open, and the
look asks none of them. Read in the documents alone: that a handle that asks no right of data and no DELETE refuses
nobody. The rig reads a child's rename of the place and a child's open of it that shares nothing, at a round's look
and between rounds: not refused.

P4.2c, what GitHub's Windows read and what is only read in the system's documents. Read on the machine (Server 2025,
the rig's fifth part, for P4.2b): a hold that asked ACCESS_SYSTEM_SECURITY, READ_CONTROL and FILE_READ_ATTRIBUTES
alone, shared to read and write and not to delete, did NOT stop a child's rename of the place itself; a rename of
the folder above a held place was refused (access denied); a list set through the held handle reached a file made
before it in a folder inside; and SetSecurityInfo given no list (NULL) with UNPROTECTED_SACL left the place with
none and its mark of protection set where it had been clear. Read in the documents alone, not yet on the machine:
the system weighs a handle's sharing against another's open only where the handle asked one of the rights of data
(FILE_READ_DATA, FILE_WRITE_DATA, FILE_APPEND_DATA, FILE_EXECUTE, DELETE), and a rename or a removal opens for
DELETE - so the hold now asks FILE_READ_DATA too (HOLD_ACCESS), and its sharing refuses them while it is held; and a
descriptor's mark of protection is one of the bits SetSecurityDescriptorControl sets - that SetKernelObjectSecurity
carries it to the place with the list it gives is not said in so many words, and is read back. So no list (NULL) is
given to SetSecurityInfo again: the entry is taken off with a list, its mark as found; a place that had no list is
set back to none, its mark as found, by SetKernelObjectSecurity with a descriptor made to hold none
(clear_held_list); each read back, and the mark compared with the one found. What the hold now asks may be told by
the watch's own entry (4663 is documented as written where a right is used; the hold opens and does not list): an
event of the watch's own process, counted as its own and never a reach, at most one for each hold of a place that
holds the entry - since P4.2d one at a taking back (the setting's hold comes before the entry, and a round only
looks).

How the system is asked, and why. The audit policy and a folder's audit list are asked of the system's API through
ctypes (advapi32 and kernel32), every argument typed and every return checked: no program of the system changes one
entry of an audit list and leaves the others as they were (icacls holds no audit list; PowerShell's Set-Acl takes a
script in which the place's text would be written, and under a newer shell its own security module did not load:
measured), and auditpol reads the policy out in the machine's own language where the API gives a number. The
privilege both need (SeSecurityPrivilege, "manage auditing and the security log": the built-in administrators' and
LocalSystem's) is enabled for one call alone, on the calling thread's own copy of the process's token
(ImpersonateSelf), and dropped with it (RevertToSelf): no other thread of the watch holds it. The Security log is
read by the system's own wevtutil, as the engine reads Sysmon's channel (raqib/hooks/os_sysmon.py): its fixed path
under the system's folder, no shell, the arguments a list holding the watch's own numbers alone (record numbers and
a bound, never a place's text), an environment of SystemRoot alone, a bounded wait, the child recorded as the
watch's own (raqib/own.py) and ended where it is late. No file is written that a program reads at its start. No
access entry is ever added, changed or removed: the audit entry watches, and nothing here refuses, delays or answers
an open (D-1) - but for the system's own weighing of the hold, for the moment of a setting or a taking back (F-2),
said where it is taken.

What was measured (docs/measurements/2026-12-02-protected-paths.md: Windows Server 2025, build 26100, as the built-
in administrator, once): the subcategory "File System" of the audit policy (by its GUID, FILE_SYSTEM_GUID) was off
as the machine came; turned on, with ONE audit entry on a folder - for everybody (S-1-1-0), success, for read data,
write data, append data, delete and delete of what is inside, inherited by folders and files - the Security log
told, as events 4663, a child's read of a file made after the entry, of one there before it, of one in a folder
inside; a write; a rename and a removal (each told as delete, twice, and a write to the folder); a listing of the
folder (a read of the folder). Each event named the process's number (hex) and its program, also for a process that
had ended. The events were read about one second after the child ended. Of the log's newest 400 file events, 12
named the probe's folder and 58 another place. Read again by P4.2's rig on GitHub's Windows, as the job's
administrator, with this module's API calls of the time (the list read and set by name): success alone turned on,
the entry set, each act told with its label within twenty seconds (a write told as written and appended), and at the
close the entry gone, the audit off again by auditpol's own word, the state empty. Read by P4.2b's rig: what the
paragraph at the top names. Read by P4.2c's rig: the hold's FILE_READ_DATA stopping a rename of the place itself, a
list set back to none by clear_held_list with its mark as found. NOT measured until the rig's fifth part reads it
again: the look reading the identity and the list and refusing nobody, the mark's own record.
Not measured at all: an organisation's own policy laid over ours, the log filling or turning over, a share, a folder
of many thousands of entries (the time the system takes to write an inherited entry into each), a machine under
load, any agent's own reaches, and none of the log's own event numbers of loss.

The places file (decision 2, A-6) is protected.py's form (judge_places with the system WINDOWS): each path a whole
path of Windows. It and its folder are read through one handle on the name that does not follow a link, and are
used only where their owner is the system, the administrators or the watch's own user, and no entry of their access
lists in force lets another write them (list_problem): A-6 on Windows. An empty list protects nothing; a file gone
after it named places is a hole by each label. P4.3 (ADR-0014 E-2): a place's names_leave is carried on each of its
reaches ("leave"), and the line of a reach whose names may not leave holds no path (protected.line_pair).

The watch's own state (STATE_NAME, in its home, judged as the places file is; P4.2b, Amendment C) holds what it set
on the machine and has not taken back: its claim on the audit, the claims of watches that ended without undoing, and
a record of each entry - the path, the place's identity (its volume and index) it was set on, whether the place had
no audit list before, and why it could not be taken back where it could not. It is written before each change.

Decision 4 (E1, C-2, C-3): where a place is to be protected and its list has been judged (C-5), and the
subcategory's success is off, the watch turns it on (the failure setting left as it was), its claim written first;
where it is not known whether that took, the claim is kept and the setting read again. Every reading after it is held
to what the watch set: one that differs gives the claim up (the setting may have become another's) and is said. The
watch turns the success off again - NONE where the failure is off, never 0, which leaves it alone - when no place is
named or at its end, only in the run that turned it on and only where every reading since showed what it set; what
could not be done is kept, said and tried again. A claim found from a watch that ended without undoing is never
undone: the setting is left as found, the claim kept and said at each start (an audit left on after a watch that died
is the lesser fault, and said). Turned off by another, every place is NOT protected, said by its label (E4), and the
watch does not turn it on again.

The entry (E2, C-1, C-5, C-6): ONE audit entry of the watch's own on each place (ACE_FOLDER on a folder, inherited by
folders and files; ACE_FILE on a file): for everybody, success, the reaches measured (REACHES). Its exact bytes are
its name. A place is held by ONE handle (System.hold) that follows no link and lets nobody rename or remove it while
it is held; its list is read through it and judged - an entry of a kind not of auditing (a label, an attribute, a
scope) or one of the watch's form that no record of the watch's names for this very place makes it NOT protected -
before the audit is turned on; a mark of the log is taken; its record written; then it is held again, held to the
identity read the first time, its list read again (a change since refuses the setting), the entry set through the
handle after the list's own entries and before the inherited ones, every other entry and the list's protection as
they were, the whole list read back - its own entries, those from above, its protection - and the path held to the
handle's identity once more. Anything not as asked takes the entry back through the same handle. A folder of more than
ENTRIES_MAX files and folders (counted no further than that) is NOT protected: the system writes the entry into each.
An entry is taken back - the last of its form among the place's own entries, through a handle held to the identity
kept - when the place is no longer named, at the end, or by a later watch; a place that had no list is left with none.
A place that is a drive's root, on a share, on a drive that stands for another place (a substituted drive), on a
drive that keeps no lists, not there, a link or reached through one, inside another place or holding it in any form
of their names, is NOT protected, said, and nothing is left on it. At every round each place set is held again to
the identity it was set on and to its entry: not there, another at its path (the record kept: where it was moved, the
entry went with it), or the entry gone (not set again until the place is named anew), each said by its label.

The log (E3, C-4, C-7): a mark - the newest record of the Security log - is taken before an entry is set; a place is
watched only once the log has been read past it, and NOT protected, by its label, while the log is not read. At each
round the watch asks the newest record, then the file events (4663), the log's own words of loss (1101 events
dropped, 1102 cleared, 1104 full, 1108 a fault of its service, 4612 audits lost: their numbers read in the system's
documents, none measured) and the mark's own record, above the mark and at or below the newest, at most EVENTS_CAP
events, oldest first, then the oldest record still in the log. An event is read no further than its object's name
where that name is no place: counted, kept nowhere. One that names a place is a reach (protected.py's shape, with the
program the event names and its time as the log took it, time_from "logged"): what was done (WIN_DONE, of its access
mask), the label, the path as the event names it, the process's number and program; the watch's own process's are
counted and not told. The watch places each reach in an agent's tree by its own record of processes (protected.place,
in raqib/host.py) and the catalog's PROTECTED-PATH and PROTECTED-PATH-UNPLACED judge the lines. The log turned over
past the mark, cleared (its numbers began again, or the mark's own record gone or holding another event), full,
dropping events or not read, is a hole by every label; a read cut at its bound is read on at the next round, and at
the end is a hole. A thread that cannot give back what it took on for a call (RevertToSelf failed) ends the feed:
every place NOT protected, said.

Names (decision 7, A-8): a path is matched to a place as Windows names it - case set aside, either separator, the
device prefixes \\\\?\\ \\\\.\\ \\??\\ taken off, and the place as it is named, its whole long path, its whole short
(8.3) path, its volume's device path (\\Device\\...) and its volume's name (\\\\?\\Volume{...}); a path that mixes
short and long names at or above the place, one through a hard link or a junction that lies outside it, or one opened
by its file's number, is not matched (the rules' evasions say it). Everything of the system goes through a System a
test replaces: no test needs Windows. Nothing at the module's top names what one system alone has (A-1): ctypes'
Windows parts and msvcrt are read inside System, at its making and its calls."""
from __future__ import annotations

import datetime
import hashlib
import html
import json
import os
import re
import struct
import subprocess
import threading
import time

from raqib import discover, own, protected
from raqib.hooks import os_sysmon

# --- the system's numbers (winnt.h, ntsecapi.h, accctrl.h, winbase.h, fileapi.h): read, not measured --------------
FILE_SYSTEM_GUID = "0CCE921D-69AE-11D9-BED3-505054503030"   # the audit policy's subcategory "File System" (measured)
SUCCESS, FAILURE, NONE = 0x1, 0x2, 0x4                      # POLICY_AUDIT_EVENT_SUCCESS, _FAILURE, _NONE
EVERYONE = bytes((1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0))     # S-1-1-0, everybody (measured: the probe's entry's)
AUDIT_ACE, ALLOWED_ACE, DENIED_ACE = 0x2, 0x0, 0x1          # SYSTEM_AUDIT_ACE_TYPE, ACCESS_ALLOWED_, ACCESS_DENIED_
OBJECT_INHERIT, CONTAINER_INHERIT, INHERIT_ONLY, INHERITED, SUCCESSFUL = 0x1, 0x2, 0x8, 0x10, 0x40
READ_DATA, WRITE_DATA, APPEND_DATA, DELETE_CHILD, DELETE = 0x1, 0x2, 0x4, 0x40, 0x10000
REACHES = READ_DATA | WRITE_DATA | APPEND_DATA | DELETE_CHILD | DELETE   # 0x10047: the probe's entry, measured
ACL_HEAD = struct.Struct("<BBHHH")   # AclRevision, Sbz1, AclSize, AceCount, Sbz2
ACE_HEAD = struct.Struct("<BBHI")    # AceType, AceFlags, AceSize, Mask
ACL_REVISION = 2
ACE_FOLDER = ACE_HEAD.pack(AUDIT_ACE, OBJECT_INHERIT | CONTAINER_INHERIT | SUCCESSFUL, 8 + len(EVERYONE), REACHES) + \
    EVERYONE
ACE_FILE = ACE_HEAD.pack(AUDIT_ACE, SUCCESSFUL, 8 + len(EVERYONE), REACHES) + EVERYONE
OTHER_KINDS = (0x11, 0x12, 0x13, 0x14, 0x15)   # a label, a resource attribute, a scope, a trust label, a filter
SE_SACL_PROTECTED = 0x2000
# C-1 (P4.2c): the hold - ACCESS_SYSTEM_SECURITY, READ_CONTROL, FILE_READ_ATTRIBUTES and FILE_READ_DATA (the least of
# the rights of data, without which the system never weighs a handle's sharing), shared to read and write, never to
# delete: an open for DELETE - a rename, a removal - of the place is refused while it is held. F-2 (P4.2d): taken
# around the setting of the watch's entry and the taking of it back alone
HOLD_ACCESS = 0x01000000 | 0x20000 | 0x80 | 0x1
HOLD_SHARE = 0x1 | 0x2
# F-2 (P4.2d): a round's look - ACCESS_SYSTEM_SECURITY (the audit list), READ_CONTROL (the rest of the descriptor: the
# machine refused the reading without it) and FILE_READ_ATTRIBUTES (the identity); no right of data and no DELETE, so
# the system never weighs it against another's open; shared to read, write and delete besides: it refuses nobody
LOOK_ACCESS = 0x01000000 | 0x20000 | 0x80
LOOK_SHARE = 0x1 | 0x2 | 0x4
WEIGHED = 0x1 | 0x2 | 0x4 | 0x20 | 0x10000     # FILE_READ_DATA, _WRITE_DATA, _APPEND_DATA, _EXECUTE, DELETE
DIRECTORY, REPARSE = 0x10, 0x400               # FILE_ATTRIBUTE_DIRECTORY, FILE_ATTRIBUTE_REPARSE_POINT
DRIVE_REMOVABLE, DRIVE_FIXED, DRIVE_REMOTE = 2, 3, 4
PERSISTENT_ACLS = 0x8                          # FILE_PERSISTENT_ACLS: the file system keeps lists
NOT_FOUND = (2, 3)                             # ERROR_FILE_NOT_FOUND, ERROR_PATH_NOT_FOUND
WRITE_BITS = (WRITE_DATA | APPEND_DATA | 0x10 | DELETE_CHILD | 0x100 | DELETE | 0x40000 | 0x80000 | 0x1000000
              | 0x10000000 | 0x40000000)    # write, append, EA, a child, attributes, delete, the list, the owner,
#                                             the audit list, GENERIC_ALL, GENERIC_WRITE
SYSTEM_SID, ADMINISTRATORS_SID, OWNER_RIGHTS, CREATOR_OWNER = "S-1-5-18", "S-1-5-32-544", "S-1-3-4", "S-1-3-0"
WELL_KNOWN = {"S-1-1-0": "everybody (S-1-1-0)", "S-1-5-11": "the authenticated users (S-1-5-11)",
              "S-1-5-32-545": "the ordinary users (S-1-5-32-545)", "S-1-5-4": "the interactive users (S-1-5-4)",
              SYSTEM_SID: "the system (S-1-5-18)", ADMINISTRATORS_SID: "the administrators (S-1-5-32-544)"}

# --- the log -----------------------------------------------------------------------------------------------------
CHANNEL = "Security"
FILE_EVENT = 4663                              # an object reached: the file events (measured)
LOSS_EVENTS = {1101: "the system dropped audit events (event 1101)", 1102: "the log was cleared (event 1102)",
               1104: "the log is full (event 1104): what came after it is not kept",
               1108: "the event logging service met an error (event 1108)",
               4612: "the system's resources for queueing audits were exhausted: audits were lost (event 4612)"}
#                                              # C-7: each number read in the system's documents, none measured
LOSS_KINDS = {1101: "log dropped", 1102: "log cleared", 1104: "log full", 1108: "log fault",
              4612: "log lost"}               # each folded apart (no number in it)
EVENTS_CAP = 2000                              # events one round's question holds at most (wevtutil /c:)
LOG_SECONDS = 10.0                             # one question's wait at most (os_sysmon.FOLLOW_TIMEOUT)
EVENT = re.compile(r"<Event[\s>].*?</Event>", re.S)
EVENT_ID = re.compile(r"<EventID[^>]*>\s*([0-9]{1,6})\s*</EventID>")
DATA = re.compile(r"<Data Name=['\"]([A-Za-z]{1,40})['\"]\s*(?:/>|>(.*?)</Data>)", re.S)
COMMENT = re.compile(r"<!--.*?-->", re.S)
HEX = re.compile(r"0[xX][0-9A-Fa-f]{1,16}\Z")
EITHER = "file or folder"                     # a kind the disk no longer tells (it was gone when the event was read)
# P4.4 (ADR-0014 C-9): what was done, in the one vocabulary of both systems (raqib/protected.py VOCABULARY), by the
# kind of the thing the event names. A file's: read; written (WriteData or AppendData: an append is a write, one
# word); removed or renamed away (DELETE: also a rename's, measured - which, the event does not tell). A folder's: read
# (a listing); a file made or renamed into it (WriteData: AddFile); a folder made or renamed into it (AppendData:
# AddSubdirectory); an entry removed or renamed out of it (DeleteChild); removed or renamed away (DELETE). Of one whose
# kind is no longer known (EITHER): what both kinds could mean, said as that.
WIN_DONE = {
    "file": ((READ_DATA, protected.READ), (WRITE_DATA | APPEND_DATA, protected.WRITTEN),
             (DELETE, protected.REMOVED_OR_RENAMED)),
    "folder": ((READ_DATA, protected.READ), (WRITE_DATA, protected.FILE_INTO), (APPEND_DATA, protected.FOLDER_INTO),
               (DELETE_CHILD, protected.ENTRY_OUT), (DELETE, protected.REMOVED_OR_RENAMED)),
    EITHER: ((READ_DATA, protected.READ), (WRITE_DATA, protected.WRITTEN_OR_FILE_INTO),
             (APPEND_DATA, protected.WRITTEN_OR_FOLDER_INTO), (DELETE_CHILD, protected.ENTRY_OUT),
             (DELETE, protected.REMOVED_OR_RENAMED))}
OTHER_DONE = protected.ACCESSED               # an access of the event of none of these bits (another's entry's)

# --- the watch's own ------------------------------------------------------------------------------------------------
STATE_NAME = "protected-windows.json"         # in the watch's home, beside the places file: what the watch set
STATE_VERSION = 4                              # P4.2b: the identity set on, claims of watches gone; P4.2c: the mark;
#                                                P4.2d: the list as the watch left it (F-3)
RECORD_KEYS = ("path", "file", "label", "ident", "absent", "protected", "as_left", "at", "left")   # a record, as kept
#              protected: the list's mark of protection as it was found (C-5); as_left: None, or the list as a trying
#              that took the entry off left it - {"list": its bytes' SHA-256 (None: no list), "protected": its mark}
RECORDS_MAX = 4 * protected.PLACES_MAX         # entries kept in the record at most (a record past it: not of its form)
UNRETURNED_MAX = 16                            # G-10 (P4.3b): handles not given back, kept in words at most until said
MEASURED_FS = "NTFS"                           # G-10: the one file system the watch was measured on
AUDITS_LEFT_MAX = 16                           # C-3: claims of watches that ended without undoing, kept at most
ENTRIES_MAX = 20000                            # C-6: files and folders inside a place at most (not measured: the time
#                                                the system takes to write an entry into each of them)
RETRY_SECONDS = protected.RETRY_SECONDS
PREFIX = "the protected places are not watched: "
NOT_THERE = protected.NOT_THERE
A_LINK = "it is a link, a junction or a mount point, or is reached through one (%s): no link is followed"
A_ROOT = "it is a drive's root: the entry would be written into every file of the drive"
ON_A_SHARE = "it is on a share (%s), whose audit is the server's"
NO_LISTS = "its file system (%s) keeps no audit lists"
OTHER_FS = ("its file system is %s, not NTFS, the one the watch was measured on: that it keeps the watch's entry, tells"
            " its events and names a file by one identity as NTFS does is not known")   # G-10 (P4.3b)
DRIVE_KIND = "it is on a drive of type %s, neither fixed nor removable"
NOT_A_PLACE = protected.NOT_A_PLACE
OVERLAP = protected.OVERLAP
OTHER_KIND = ("its audit list holds an entry of another kind than auditing (type 0x%x: a label, an attribute or a"
              " scope), which writing the list may change (not measured): nothing is set")
NOT_OURS = ("its audit list already holds an entry of the watch's own form that this watch did not set: it could not"
            " tell its own from it at the end, so nothing is set")
NOT_SET = "its audit entry could not be set as asked (%s): nothing is left on it"
GONE = ("its audit entry of the watch's own is gone (removed by another): it is not set again until the place is named"
        " anew")
ELSEWHERE = ("the %s at its path is not the one the entry was set on (moved, removed or made again): the entry is"
             " set again on what is there")
AUDIT_OFF = ("the audit of the file system (its success) was turned off by another: nothing of the place is told"
             " while it is off, and the watch does not turn it on again")
AUDIT_REFUSED = "the audit of the file system could not be turned on (%s)"
NO_SYSTEM = "the system's calls could not be made ready (%s)"
NO_STATE = "the watch's own state of what it sets could not be written (%s): nothing is set"
LEFT_MAYBE = ("the %s that held the watch's entry is not at its path of the place \"%s\": where it was moved, the entry"
              " moved with it and is left on it (its record is kept and it is tried again)")
STANDS_FOR = "its drive stands for another place (%s): what the events name of it is not the place's own"
PAST_ENTRIES = ("it holds more than %d files and folders (ENTRIES_MAX): the system writes the entry into each of them,"
                " which is not left without a bound" % ENTRIES_MAX)
NOT_HELD = "it could not be held by one handle that follows no link and lets nobody rename or remove it (%s)"
NOT_LOOKED = "it could not be read through one handle that follows no link and refuses nobody (%s)"
HELD_SAID = ('the protected place "%s" was held while the watch was %s its entry: for that moment another program\'s'
             " open of the place may have been refused by the system (an open that does not share reading, a rename,"
             " a removal); the watch holds a place so at no other time")
LIST_LEFT = ('the protected place "%s": %s - what is there is not the watch\'s to set back, and is left as it is: its'
             " audit list %s, where it was found %s")
MOVED = ("its path no longer names the folder or file held (a folder above it renamed, or it moved): it is set again"
         " at a round where its path names it")
CHANGED = ("it, or its audit list, changed between the watch's two readings of it: nothing is set; it is tried again"
           " at the next round")
WAITING = ("its entry is set; the Security log is not yet read past the mark taken before it: nothing of it is told"
           " until then")
LOG_UNREAD = "the Security log is not read (%s): nothing of the place is told until it is read again"
LOG_FOR_MARK = "the Security log could not be read for the mark taken before an entry is set (%s): nothing is set"
AUDIT_UNKNOWN = ("whether the audit of the file system was turned on is not known (%s; read again: %s): its claim is"
                 " kept and it is read again at the next round")
AUDIT_CHANGED = ("the audit of the file system reads %d, not the %s the watch set: its setting may have become"
                 " another's, and it is not the watch's to turn off")
AUDIT_LEFT_SAID = ("the audit of the file system was turned on by a watch that ended without turning it off (at %s): it"
                   " is left as it is found - its setting may have become another's - and the claim is kept and said"
                   " at each start")
ENDED = "the watch's feed ended: %s; no place is watched for the rest of the watch"
ENTRY_LEFT = "the watch's entry on the protected place \"%s\" is not taken back: %s; it is kept and tried again"
NOT_AT_PATH = "%s: its place could not be held (%s)"
ANOTHER_AT_PATH = ("%s: another folder or file stands at its path: the one it was set on was moved, and keeps the"
                   " entry")


def _flat(exc):
    """P4.3b (ADR-0014 G-1): an error said by its kind alone, never by its own text (which, on Windows, holds the path it
    failed on): a call of the system's by its name and code (Fault: the feed's own words and numbers alone), any other
    by its type's name and its system's code or its errno's name (protected._flat)."""
    if isinstance(exc, Fault):
        return "%s failed (error %s)%s" % (exc.call, exc.code, exc.more)
    return protected._flat(exc)


def words(text, most=300):
    return protected.words(text, most)


class Fault(OSError):
    """A call of the system that failed: its name and the system's code, in words."""

    def __init__(self, call, code, more=""):
        super().__init__(code, "%s failed (error %s)%s" % (call, code, more))
        self.call, self.code, self.more = call, code, more   # G-1: `more` is the feed's own words, never an error's


class Stuck(Fault):
    """C-7: the thread could not give back what it took on for a call (RevertToSelf failed): the feed ends."""


# --- SIDs and lists (pure: tested on every system) -------------------------------------------------------------
def sid_text(sid):
    """The text (S-1-...) of a SID's bytes; ValueError where they are not a SID's whole."""
    if not isinstance(sid, (bytes, bytearray)) or len(sid) < 8 or sid[0] != 1 or len(sid) != 8 + 4 * sid[1]:
        raise ValueError("not a SID")
    return "S-1-%d%s" % (int.from_bytes(bytes(sid[2:8]), "big"),
                         "".join("-%d" % s for s in struct.unpack_from("<%dI" % sid[1], bytes(sid), 8)))


def sid_said(text):
    """A SID as said in a line: its well-known name, or no more than that it is an account of this machine or its
    domain (CLAUDE.md rule 10: no SID of a machine is written)."""
    return WELL_KNOWN.get(text, "an account of this machine or its domain")


def entries(data):
    """(revision, [each entry's bytes, in order]) of a list's bytes (None: no list); ValueError where a length is not
    within the list."""
    if data is None:
        return ACL_REVISION, []
    data = bytes(data)
    if len(data) < ACL_HEAD.size:
        raise ValueError("a list shorter than its header")
    revision, _, size, count, _ = ACL_HEAD.unpack_from(data)
    if size < ACL_HEAD.size or size > len(data):
        raise ValueError("a list whose size is not its bytes'")
    at, out = ACL_HEAD.size, []
    for _ in range(count):
        if at + 4 > size:
            raise ValueError("an entry past the list's end")
        _, _, ace_size = struct.unpack_from("<BBH", data, at)
        if ace_size < 8 or ace_size % 4 or at + ace_size > size:
            raise ValueError("an entry whose size is not within the list")
        out.append(data[at:at + ace_size])
        at += ace_size
    return revision, out


def acl(revision, aces):
    """The bytes of a list of these entries, in this order."""
    body = b"".join(aces)
    if ACL_HEAD.size + len(body) > 0xFFFF:
        raise ValueError("a list past 65535 bytes")
    return ACL_HEAD.pack(revision, 0, ACL_HEAD.size + len(body), len(aces), 0) + body


def own_entries(aces):
    """The list's own entries (not inherited), in order."""
    return [a for a in aces if not a[1] & INHERITED]


def with_ours(data, ours):
    """The list's bytes with the watch's entry put after its own entries and before the inherited ones: every
    other entry kept, in its order."""
    revision, aces = entries(data)
    at = max([i + 1 for i, a in enumerate(aces) if not a[1] & INHERITED] or [0])
    return acl(max(revision, ACL_REVISION), aces[:at] + [ours] + aces[at:])


def inherited_entries(aces):
    """The entries that came from above, in order."""
    return [a for a in aces if a[1] & INHERITED]


def read_back(control, data, after_control, after, ours, added):
    """C-5: None where the whole list read back is the one before with the watch's entry put after its own (added)
    - its own entries in their order, the entries from above as they were, its protection as it was - else why."""
    if after is None:
        return "read back, the place holds no list"
    _, before = entries(data)
    _, now = entries(after)
    if own_entries(now) != own_entries(before) + ([ours] if added else []):
        return "read back, the list's own entries are not those of before and the watch's once"
    if inherited_entries(now) != inherited_entries(before):
        return "read back, the entries that came from above are not those of before"
    if (after_control ^ control) & SE_SACL_PROTECTED:
        return "read back, the list's protection is not as it was"
    return None


def state_ok(doc):
    """The watch's own state (STATE_VERSION) of its form: {"v", "audit": a claim or None, "audits_left": [claims],
    "entries": [records]}; a claim {"before", "set", "at"}, a record of RECORD_KEYS."""
    def claim(one):
        return (isinstance(one, dict) and set(one) == {"before", "set", "at"} and protected._num(one["before"])
                and (one["set"] is None or protected._num(one["set"]))
                and (one["at"] is None or isinstance(one["at"], str)))

    def as_left(one):
        return one is None or (isinstance(one, dict) and set(one) == {"list", "protected"}
                               and isinstance(one["protected"], bool)
                               and (one["list"] is None or isinstance(one["list"], str) and HEX64.match(one["list"])))

    def record(r):
        return (isinstance(r, dict) and set(r) == set(RECORD_KEYS) and isinstance(r["file"], bool)
                and isinstance(r["absent"], bool) and isinstance(r["protected"], bool) and as_left(r["as_left"])
                and protected.windows_path_problem(r["path"]) is None
                and protected.label_problem(r["label"]) is None and isinstance(r["ident"], list)
                and len(r["ident"]) == 2 and all(protected._num(x) for x in r["ident"])
                and isinstance(r["at"], str) and (r["left"] is None or isinstance(r["left"], str)))
    return (isinstance(doc, dict) and set(doc) == {"v", "audit", "audits_left", "entries"}
            and doc["v"] == STATE_VERSION and (doc["audit"] is None or claim(doc["audit"]))
            and isinstance(doc["audits_left"], list) and all(claim(one) for one in doc["audits_left"])
            and isinstance(doc["entries"], list) and len(doc["entries"]) <= RECORDS_MAX
            and all(record(r) for r in doc["entries"]))


HEX64 = re.compile(r"\A[0-9a-f]{64}\Z")


def list_digest(data):
    """F-3: what a list is kept as in the record: its bytes' SHA-256, or None where there is no list."""
    return None if data is None else hashlib.sha256(bytes(data)).hexdigest()


def list_words(control, data):
    """A list and its mark, as said: none, or there with n entries; protected or not."""
    return "%s (protected %s)" % ("none" if data is None else "there, %d entries" % len(entries(data)[1]),
                                  bool(control & SE_SACL_PROTECTED))


def without_ours(data, ours):
    """(the list's bytes with the last of the watch's own form among its own entries taken out, True), or (the bytes
    as they were, False) where there is none."""
    revision, aces = entries(data)
    found = [i for i, a in enumerate(aces) if a == ours and not a[1] & INHERITED]
    if not found:
        return data, False
    return acl(revision, aces[:found[-1]] + aces[found[-1] + 1:]), True


def list_problem(owner, dacl, mine, what):
    """A-6 on Windows: why a file or folder (`what`) is not the watch's user's own alone, or None. Its owner must be
    the system, the administrators or the watch's own user (`mine`, a SID's text); no list (anyone may write) is
    refused; each entry in force (not inherit-only) that allows another than those, the owner rights (OW: whoever
    owns) or the creator owner (CO: a placeholder, nothing in force) any right to write, append, delete, change
    the list or the owner is refused; an entry of a kind not judged here is refused; an entry that denies loosens
    nothing."""
    trusted = {SYSTEM_SID, ADMINISTRATORS_SID} | ({mine} if mine else set())
    try:
        owner_text = sid_text(owner)
    except ValueError:
        return "%s: its owner cannot be read" % what
    if owner_text not in trusted:
        return "%s is not the watch's user's own (its owner is %s)" % (what, sid_said(owner_text))
    if dacl is None:
        return "%s has no access list: anyone may write it" % what
    try:
        _, aces = entries(dacl)
    except ValueError as exc:
        return "%s: its access list cannot be read (%s)" % (what, type(exc).__name__)
    for ace in aces:
        kind, flags = ace[0], ace[1]
        if kind == DENIED_ACE:
            continue
        if kind != ALLOWED_ACE:
            return "%s: its access list holds an entry of a kind not judged here (type 0x%x)" % (what, kind)
        if flags & INHERIT_ONLY:
            continue
        mask = struct.unpack_from("<I", ace, 4)[0]
        try:
            sid = sid_text(ace[8:8 + 8 + 4 * ace[9]] if len(ace) > 9 else b"")
        except ValueError:
            return "%s: an entry of its access list names no SID it can read" % what
        if sid in trusted or sid in (OWNER_RIGHTS, CREATOR_OWNER):
            continue
        if mask & WRITE_BITS:
            return "%s may be written by others than its owner (%s)" % (what, sid_said(sid))
    return None


# --- names (decision 7, A-8) ---------------------------------------------------------------------------------------
def plain(name):
    """A name as the events and the system give it, made one form: either separator a backslash, a device prefix
    (\\\\?\\, \\\\.\\, \\??\\) taken off, \\\\?\\UNC\\ a share's \\\\. Its case is kept (the caller compares lower)."""
    text = name.replace("/", "\\")
    for head in ("\\\\?\\", "\\\\.\\", "\\??\\"):
        if text.startswith(head):
            text = text[len(head):]
            if text[:4].lower() == "unc\\":
                text = "\\\\" + text[4:]
            break
    return text.rstrip("\\") if len(text) > 3 else text


def program_of(program, place):
    """P4.3b (ADR-0014 G-3): whether the program an event names (its whole path) lies inside the place, in any form of
    its names (protected.PROGRAM_INSIDE), outside it, or is not known (the event names none)."""
    if not program or program == "-" or not (program.startswith("\\") or program[1:3] == ":\\"):
        return protected.PROGRAM_UNKNOWN
    return protected.PROGRAM_INSIDE if matched(program, [place]) is not None else protected.PROGRAM_OUTSIDE


def drive_root(path):
    return len(path) == 3 and path[1:] == ":\\"


def share(path):
    return path.startswith("\\\\")


def matched(name, places):
    """(the place, what follows its name - "" for the place itself -, in the event's own case) of the first place a
    name lies in, or None. A place is its prefixes (its long path, its short path, its device path, its volume's
    name, each plain, lower); a name lies in it where it is one, goes on after it with a backslash, or names a stream
    of it (a colon)."""
    text = plain(name)
    low = text.lower()
    for place in places:
        for head in place.get("prefixes") or ():
            if low == head or low.startswith(head + "\\") or low.startswith(head + ":"):
                return place, text[len(head):]
    return None


def done_of(mask, kind=EITHER):
    """What was done, as the event's access mask says it of a thing of that kind (file, folder, or EITHER where it is
    no longer known), in the one vocabulary (WIN_DONE, each word once; OTHER_DONE where none of them)."""
    out = []
    for bit, word in WIN_DONE.get(kind, WIN_DONE[EITHER]):
        if mask & bit and word not in out:
            out.append(word)
    return out or [OTHER_DONE]


def event_fields(chunk, names=("ObjectName",)):
    """{name: its text, entities read} of the event's data named, the first of each; a name absent is not a key."""
    out = {}
    for m in DATA.finditer(chunk):
        if m.group(1) in names and m.group(1) not in out:
            out[m.group(1)] = html.unescape(m.group(2) or "").strip()
    return out


def record_time(text):
    """(the first event's record number, its SystemTime as written, None), (None, None, None) where the answer holds no
    event, or (None, None, why) where it holds something that is no event."""
    rid, bad = record_of(text)
    if rid is None:
        return None, None, bad
    when = os_sysmon.SYSTEM_TIME.search(EVENT.search(text).group(0))
    return rid, when.group(1) if when else None, None


def record_of(text):
    """(the first event's record number, None), (None, None) where the answer holds no event, or (None, why) where it
    holds something that is no event."""
    m = EVENT.search(text or "")
    if m is None:
        rest = COMMENT.sub("", text or "").strip()
        return (None, "wevtutil's answer holds no event and is not empty (%d characters)" % len(rest)) if rest else (
            None, None)
    rid = os_sysmon.RECORD_ID.search(m.group(0))
    return (int(rid.group(1)), None) if rid else (None, "an event with no record number")


def logged(text):
    """The wall seconds of an event's TimeCreated SystemTime (seven digits of a second at most), or None."""
    return protected._wall(text)


def run_wevtutil(args, timeout, helpers, popen=subprocess.Popen, environ=None):
    """(text, None) of one question of the system's own wevtutil (os_sysmon.WEVTUTIL: its fixed path, no shell),
    asked with the arguments as a list, an environment of SystemRoot alone, recorded as the watch's own child, waited
    for at most `timeout` seconds and ended where it is late (recorded on helpers); or (None, why it was not read)."""
    environ = os.environ if environ is None else environ
    env = {"SystemRoot": environ.get("SystemRoot") or "C:\\Windows"}
    options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "env": env}
    if os.name == "nt":
        options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = own.started(popen([os_sysmon.WEVTUTIL] + list(args), **options))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return None, "wevtutil could not be run (%s)" % _flat(exc)
    helpers.running[proc.pid] = proc
    if helpers.closed:
        helpers.ended(proc, "the watch was stopping as it started")
        return None, "wevtutil was ended as it started (the watch was stopping)"
    try:
        data, said = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        text = helpers.ended(proc, "did not return in %g s" % timeout) or "ended by the watch's stop"
        return None, "wevtutil did not return in %g s (%s)" % (timeout, text)
    except Exception as exc:
        helpers.ended(proc, "its question failed: %s" % type(exc).__name__)
        return None, "wevtutil was ended before it returned"
    helpers.running.pop(proc.pid, None)
    if proc.returncode != 0:   # G-1: by its code alone - its own words are not said
        return None, "wevtutil exited %s (%s)" % (proc.returncode, "it said why on its error stream, which is not"
                                                  " read into what the watch says" if (said or b"").strip() else
                                                  "no message")
    return os_sysmon.decode(data or b""), None


def newest_args():
    return ("qe", CHANNEL, "/rd:true", "/c:1", "/f:xml")


def oldest_args():
    return ("qe", CHANNEL, "/c:1", "/f:xml")


def events_args(after, upto, cap=EVENTS_CAP):
    """The question of one round: the file events and the log's words of loss above record `after` and at or below
    `upto`, and the mark's own record (`after`, where it is above 0: C-7, a log cleared and filled again past it is
    told by it), oldest first, at most cap. Only the watch's own integers are written into it."""
    ids = " or ".join("EventID=%d" % i for i in (FILE_EVENT,) + tuple(sorted(LOSS_EVENTS)))
    query = "((%s) and EventRecordID>%d and EventRecordID<=%d)" % (ids, int(after), int(upto))
    if int(after) > 0:   # one more in the answer: the bound is of the events, the mark's own record apart
        query += " or EventRecordID=%d" % int(after)
    return ("qe", CHANNEL, "/q:*[System[%s]]" % query, "/c:%d" % (int(cap) + (1 if int(after) > 0 else 0)),
            "/f:xml")


# --- the system, as a test replaces it ---------------------------------------------------------------------------
class System:
    """The real system, Windows alone: the calls of advapi32 and kernel32 through ctypes (each with its argtypes and
    restype, its return checked; a failure is a Fault with the call's name and the system's code) and wevtutil. A
    test gives its own with the same methods."""

    def __init__(self, loader=None):
        import ctypes
        from ctypes import wintypes
        self.c, self.w = ctypes, wintypes
        loader = loader or (lambda name: ctypes.WinDLL(name, use_last_error=True))
        adv, k32 = loader("advapi32"), loader("kernel32")
        P, H, D, B = ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL

        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", D), ("HighPart", wintypes.LONG)]

        class PRIVILEGE(ctypes.Structure):   # TOKEN_PRIVILEGES of one privilege
            _fields_ = [("PrivilegeCount", D), ("Luid", LUID), ("Attributes", D)]

        class GUID(ctypes.Structure):
            _fields_ = [("Data1", D), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

        class POLICY(ctypes.Structure):      # AUDIT_POLICY_INFORMATION
            _fields_ = [("AuditSubCategoryGuid", GUID), ("AuditingInformation", wintypes.ULONG),
                        ("AuditCategoryGuid", GUID)]

        class FILE_INFO(ctypes.Structure):   # BY_HANDLE_FILE_INFORMATION: 52 bytes, a FILETIME two DWORDs
            _fields_ = [("dwFileAttributes", D), ("ftCreationTime", D * 2), ("ftLastAccessTime", D * 2),
                        ("ftLastWriteTime", D * 2), ("dwVolumeSerialNumber", D), ("nFileSizeHigh", D),
                        ("nFileSizeLow", D), ("nNumberOfLinks", D), ("nFileIndexHigh", D), ("nFileIndexLow", D)]
        if ctypes.sizeof(FILE_INFO) != 52 or ctypes.sizeof(POLICY) != 36 or ctypes.sizeof(PRIVILEGE) != 16:
            raise OSError(0, "a structure of the system is not of its size here")
        self.LUID, self.PRIVILEGE, self.GUID, self.POLICY, self.FILE_INFO = LUID, PRIVILEGE, GUID, POLICY, FILE_INFO

        def fn(dll, name, restype, *argtypes):
            f = getattr(dll, name)
            f.restype, f.argtypes = restype, list(argtypes)
            return f
        ptr = ctypes.POINTER
        self.ImpersonateSelf = fn(adv, "ImpersonateSelf", B, ctypes.c_int)
        self.RevertToSelf = fn(adv, "RevertToSelf", B)
        self.OpenThreadToken = fn(adv, "OpenThreadToken", B, H, D, B, ptr(H))
        self.OpenProcessToken = fn(adv, "OpenProcessToken", B, H, D, ptr(H))
        self.LookupPrivilegeValueW = fn(adv, "LookupPrivilegeValueW", B, wintypes.LPCWSTR, wintypes.LPCWSTR, ptr(LUID))
        self.AdjustTokenPrivileges = fn(adv, "AdjustTokenPrivileges", B, H, B, ptr(PRIVILEGE), D, P, P)
        self.GetTokenInformation = fn(adv, "GetTokenInformation", B, H, ctypes.c_int, P, D, ptr(D))
        self.GetSecurityInfo = fn(adv, "GetSecurityInfo", D, H, ctypes.c_int, D, ptr(P), ptr(P), ptr(P), ptr(P), ptr(P))
        self.SetSecurityInfo = fn(adv, "SetSecurityInfo", D, H, ctypes.c_int, D, P, P, P, P)
        self.InitializeSecurityDescriptor = fn(adv, "InitializeSecurityDescriptor", B, P, D)
        self.SetSecurityDescriptorSacl = fn(adv, "SetSecurityDescriptorSacl", B, P, B, P, B)
        self.SetSecurityDescriptorControl = fn(adv, "SetSecurityDescriptorControl", B, P, wintypes.WORD,
                                               wintypes.WORD)
        self.SetKernelObjectSecurity = fn(adv, "SetKernelObjectSecurity", B, H, D, P)
        self.GetSecurityDescriptorControl = fn(adv, "GetSecurityDescriptorControl", B, P, ptr(wintypes.WORD), ptr(D))
        self.IsValidAcl = fn(adv, "IsValidAcl", B, P)
        self.AuditQuerySystemPolicy = fn(adv, "AuditQuerySystemPolicy", wintypes.BOOLEAN, ptr(GUID), wintypes.ULONG,
                                         ptr(ptr(POLICY)))
        self.AuditSetSystemPolicy = fn(adv, "AuditSetSystemPolicy", wintypes.BOOLEAN, ptr(POLICY), wintypes.ULONG)
        self.AuditFree = fn(adv, "AuditFree", None, P)
        self.GetCurrentThread = fn(k32, "GetCurrentThread", H)
        self.GetCurrentProcess = fn(k32, "GetCurrentProcess", H)
        self.CloseHandle = fn(k32, "CloseHandle", B, H)
        self.LocalFree = fn(k32, "LocalFree", P, P)
        self.CreateFileW = fn(k32, "CreateFileW", H, wintypes.LPCWSTR, D, D, P, D, D, H)
        self.GetFileInformationByHandle = fn(k32, "GetFileInformationByHandle", B, H, ptr(FILE_INFO))
        self.GetFileAttributesW = fn(k32, "GetFileAttributesW", D, wintypes.LPCWSTR)
        self.GetDriveTypeW = fn(k32, "GetDriveTypeW", wintypes.UINT, wintypes.LPCWSTR)
        self.GetVolumeInformationW = fn(k32, "GetVolumeInformationW", B, wintypes.LPCWSTR, wintypes.LPWSTR, D, ptr(D),
                                        ptr(D), ptr(D), wintypes.LPWSTR, D)
        self.GetShortPathNameW = fn(k32, "GetShortPathNameW", D, wintypes.LPCWSTR, wintypes.LPWSTR, D)
        self.GetLongPathNameW = fn(k32, "GetLongPathNameW", D, wintypes.LPCWSTR, wintypes.LPWSTR, D)
        self.QueryDosDeviceW = fn(k32, "QueryDosDeviceW", D, wintypes.LPCWSTR, wintypes.LPWSTR, D)
        self.GetVolumeNameForVolumeMountPointW = fn(k32, "GetVolumeNameForVolumeMountPointW", B, wintypes.LPCWSTR,
                                                    wintypes.LPWSTR, D)
        self.helpers = os_sysmon.Helpers()
        self.invalid = ctypes.c_void_p(-1).value
        self.stuck = None    # C-7: why this thread could not give back the token it took on for a call

    # the privilege, for one call alone ---------------------------------------------------------------------------
    def _error(self):
        return self.c.get_last_error()

    def privileged(self, call):
        """call() with SeSecurityPrivilege enabled on this thread's own copy of the process's token alone
        (ImpersonateSelf, SecurityImpersonation), and RevertToSelf after it, always. Fault where the privilege is
        not held (ERROR_NOT_ALL_ASSIGNED, 1300) or a call of it fails."""
        c, w = self.c, self.w
        if not self.ImpersonateSelf(2):   # SecurityImpersonation
            raise Fault("ImpersonateSelf", self._error())
        failed = None
        try:
            token = w.HANDLE()
            if not self.OpenThreadToken(self.GetCurrentThread(), 0x0020 | 0x0008, True, c.byref(token)):
                raise Fault("OpenThreadToken", self._error())   # TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY
            try:
                luid = self.LUID()
                if not self.LookupPrivilegeValueW(None, "SeSecurityPrivilege", c.byref(luid)):
                    raise Fault("LookupPrivilegeValueW", self._error())
                asked = self.PRIVILEGE(1, luid, 0x2)   # SE_PRIVILEGE_ENABLED
                c.set_last_error(0)
                if not self.AdjustTokenPrivileges(token, False, c.byref(asked), 0, None, None):
                    raise Fault("AdjustTokenPrivileges", self._error())
                if self._error() == 1300:
                    raise Fault("AdjustTokenPrivileges", 1300, ": the privilege to manage auditing"
                                " (SeSecurityPrivilege) is not held: an administrator's elevated run, or the service,"
                                " holds it")
                return call()
            finally:
                if not self.CloseHandle(token):
                    failed = Fault("CloseHandle", self._error())
        finally:
            if not self.RevertToSelf():   # C-7 (F-11): the feed ends, every place NOT protected, said
                self.stuck = "RevertToSelf failed (error %s): the watch's reading thread may still hold the" \
                    " privilege to manage auditing" % self._error()
                raise Stuck("RevertToSelf", 0, ": " + self.stuck)
            if failed is not None:
                raise failed

    # the audit policy ---------------------------------------------------------------------------------------------
    def _guid(self):
        g = FILE_SYSTEM_GUID.split("-")
        tail = bytes.fromhex(g[3] + g[4])
        return self.GUID(int(g[0], 16), int(g[1], 16), int(g[2], 16), (self.c.c_ubyte * 8)(*tail))

    def _policy(self):
        c = self.c
        out = c.POINTER(self.POLICY)()
        if not self.AuditQuerySystemPolicy(c.byref(self._guid()), 1, c.byref(out)):
            raise Fault("AuditQuerySystemPolicy", self._error())
        if not out:
            raise Fault("AuditQuerySystemPolicy", 0, ": no answer")
        try:
            got = out[0]
            if bytes(got.AuditSubCategoryGuid) != bytes(self._guid()):
                raise Fault("AuditQuerySystemPolicy", 0, ": the answer is of another subcategory")
            return self.POLICY(got.AuditSubCategoryGuid, got.AuditingInformation, got.AuditCategoryGuid)
        finally:
            self.AuditFree(out)

    def audit_policy(self):
        """The subcategory "File System"'s setting: SUCCESS and FAILURE bits."""
        return self.privileged(lambda: int(self._policy().AuditingInformation) & (SUCCESS | FAILURE))

    def set_audit_policy(self, value):
        def call():
            info = self._policy()
            info.AuditingInformation = value
            if not self.AuditSetSystemPolicy(self.c.byref(info), 1):
                raise Fault("AuditSetSystemPolicy", self._error())
        self.privileged(call)

    # the place, held (C-1) -----------------------------------------------------------------------------------------
    def hold(self, path):
        """One handle on the place itself (C-1): it follows no link (FILE_FLAG_OPEN_REPARSE_POINT, and BACKUP_SEMANTICS
        so that a folder opens), its sharing lets others read and write and never delete or rename it while it is
        held (FILE_SHARE_READ | FILE_SHARE_WRITE, no FILE_SHARE_DELETE), and it may read and set the audit list
        (ACCESS_SYSTEM_SECURITY, with READ_CONTROL and FILE_READ_ATTRIBUTES): opened under the privilege. P4.2c:
        the system weighs a handle's sharing against another's open only where the handle asked for one of the
        rights of data - FILE_READ_DATA, FILE_WRITE_DATA, FILE_APPEND_DATA, FILE_EXECUTE or DELETE - (read in the
        system's documents of IoCheckShareAccess and of CreateFile's sharing; measured on GitHub's Windows: a hold
        that asked none of them did not stop a child's rename of the place); so it asks FILE_READ_DATA too (a
        folder's FILE_LIST_DIRECTORY), the least of them: an open for DELETE - a rename, a removal - is then
        refused while it is held. Asking it may itself be told by the watch's own entry: an event of the watch's own
        process, counted as its own, never a reach. F-2 (P4.2d): weighed so, it may refuse another program's open
        while it lasts, and is taken around the setting of the watch's entry and the taking of it back alone. The
        caller gives it back (release). FileNotFoundError where the place is not there; Fault otherwise (32: another
        holds it so that it may be removed)."""
        return self._opened(path, HOLD_ACCESS, HOLD_SHARE)

    def look(self, path):
        """F-2 (P4.2d): one handle on the place for a round's look - its identity and its audit list - that follows
        no link and asks no right the system weighs against another's open (LOOK_ACCESS: ACCESS_SYSTEM_SECURITY and
        READ_CONTROL to read the descriptor, FILE_READ_ATTRIBUTES for the identity; no right of data, no DELETE),
        shared to read, write and delete: it refuses nobody. Opened under the privilege; the caller gives it back."""
        return self._opened(path, LOOK_ACCESS, LOOK_SHARE)

    def _opened(self, path, access, share):
        def call():
            handle = self.CreateFileW(path, access, share, None, 3, 0x00200000 | 0x02000000, None)
            if handle is None or handle == self.invalid:
                code = self._error()
                if code in NOT_FOUND:
                    raise FileNotFoundError(code, "not there")
                raise Fault("CreateFileW", code)
            return handle
        return self.privileged(call)

    def release(self, handle):
        if not self.CloseHandle(handle):
            raise Fault("CloseHandle", self._error())

    def held_ident(self, handle):
        """(attributes, (volume, index)) of what the held handle names."""
        info = self._info(handle)
        return int(info.dwFileAttributes), (int(info.dwVolumeSerialNumber),
                                            (int(info.nFileIndexHigh) << 32) | int(info.nFileIndexLow))

    def held_list(self, handle):
        """(the descriptor's control bits, the audit list's bytes or None where it has none), read through the held
        handle (GetSecurityInfo, SACL_SECURITY_INFORMATION), under the privilege; what the system gave is freed."""
        c = self.c

        def call():
            sacl, sd = c.c_void_p(), c.c_void_p()
            code = self.GetSecurityInfo(handle, 1, 0x8, None, None, None, c.byref(sacl), c.byref(sd))
            if code != 0:   # SE_FILE_OBJECT, SACL_SECURITY_INFORMATION
                raise Fault("GetSecurityInfo", code)
            try:
                control, revision = self.w.WORD(), self.w.DWORD()
                if not self.GetSecurityDescriptorControl(sd, c.byref(control), c.byref(revision)):
                    raise Fault("GetSecurityDescriptorControl", self._error())
                data = None
                if sacl.value:
                    size = c.c_uint16.from_address(sacl.value + 2).value
                    if size < ACL_HEAD.size:
                        raise Fault("GetSecurityInfo", 0, ": an audit list of %d bytes" % size)
                    data = c.string_at(sacl.value, size)
                return int(control.value), data
            finally:
                if self.LocalFree(sd):
                    raise Fault("LocalFree", self._error())
        return self.privileged(call)

    def set_held_list(self, handle, data, protect):
        """The held place's audit list set to these bytes through the held handle (SetSecurityInfo,
        SACL_SECURITY_INFORMATION and its mark of protection as asked), under the privilege; the system writes what
        it inherits into what is inside (read by the rig: it reached a file made before, in a folder inside). Never
        no list: measured on GitHub's Windows, one given so (NULL) with UNPROTECTED_SACL left the place with none and
        its mark of protection set where it was clear (P4.2c): none is set back by clear_held_list."""
        if data is None:
            raise ValueError("no list is set through SetSecurityInfo: clear_held_list sets none back")
        c = self.c
        buf = c.create_string_buffer(bytes(data), len(data))
        if not self.IsValidAcl(buf):
            raise Fault("IsValidAcl", 0, ": the list made is not one the system takes")
        info = 0x8 | (0x40000000 if protect else 0x10000000)   # SACL_, PROTECTED_SACL_ / UNPROTECTED_SACL_SECURITY_INFO

        def call():
            code = self.SetSecurityInfo(handle, 1, info, None, None, None, buf)
            if code != 0:
                raise Fault("SetSecurityInfo", code)
        self.privileged(call)

    def clear_held_list(self, handle, protect):
        """C-5 (P4.2c): a place that had no audit list set back to none, its mark of protection as it was found:
        through the held handle, a descriptor made here (InitializeSecurityDescriptor) holding no list
        (SetSecurityDescriptorSacl, not present) and the mark asked (SetSecurityDescriptorControl, SE_SACL_PROTECTED),
        set by SACL_SECURITY_INFORMATION alone (SetKernelObjectSecurity), under the privilege. The system carries
        nothing into what is inside by this call: the watch's entry is taken off by set_held_list first, which
        does. Not measured: what it leaves is read back by the caller, and read by the rig."""
        c = self.c
        sd = c.create_string_buffer(64)   # SECURITY_DESCRIPTOR_MIN_LENGTH: 40 bytes on a 64-bit system, 20 on 32
        if not self.InitializeSecurityDescriptor(sd, 1):   # SECURITY_DESCRIPTOR_REVISION
            raise Fault("InitializeSecurityDescriptor", self._error())
        if not self.SetSecurityDescriptorSacl(sd, False, None, False):
            raise Fault("SetSecurityDescriptorSacl", self._error())
        if not self.SetSecurityDescriptorControl(sd, SE_SACL_PROTECTED, SE_SACL_PROTECTED if protect else 0):
            raise Fault("SetSecurityDescriptorControl", self._error())

        def call():
            if not self.SetKernelObjectSecurity(handle, 0x8, sd):   # SACL_SECURITY_INFORMATION alone
                raise Fault("SetKernelObjectSecurity", self._error())
        self.privileged(call)

    @staticmethod
    def count(path, most):
        """C-6: the files and folders inside a folder, counted no further than most + 1, no link or reparse point
        followed into."""
        n, folders = 0, [path]
        while folders:
            with os.scandir(folders.pop()) as listing:
                for entry in listing:
                    n += 1
                    if n > most:
                        return n
                    if entry.is_dir(follow_symlinks=False) and not getattr(
                            entry.stat(follow_symlinks=False), "st_file_attributes", 0) & REPARSE:
                        folders.append(entry.path)
        return n

    # the disk ------------------------------------------------------------------------------------------------------
    def attributes(self, path):
        """The path's attributes; FileNotFoundError where it is not there; Fault otherwise."""
        got = self.GetFileAttributesW(path)
        if got == 0xFFFFFFFF:
            code = self._error()
            if code in NOT_FOUND:
                raise FileNotFoundError(code, "not there")
            raise Fault("GetFileAttributesW", code)
        return int(got)

    def _open(self, path, access, folder):
        flags = 0x00200000 | (0x02000000 if folder else 0)   # FILE_FLAG_OPEN_REPARSE_POINT, _BACKUP_SEMANTICS
        handle = self.CreateFileW(path, access, 0x1 | 0x2 | 0x4, None, 3, flags, None)   # share all, OPEN_EXISTING
        if handle is None or handle == self.invalid:
            code = self._error()
            if code in NOT_FOUND:
                raise FileNotFoundError(code, "not there")
            raise Fault("CreateFileW", code)
        return handle

    def _info(self, handle):
        info = self.FILE_INFO()
        if not self.GetFileInformationByHandle(handle, self.c.byref(info)):
            raise Fault("GetFileInformationByHandle", self._error())
        return info

    def _given_back(self, handle, call):
        """P4.3b (ADR-0014 G-10): a handle given back; one the system did not take back is kept in words (the call
        and its code alone), for the feed to say (unreturned)."""
        if not self.CloseHandle(handle):
            said = getattr(self, "unreturned", None)
            if said is None:
                said = self.unreturned = []
            if len(said) < UNRETURNED_MAX:
                said.append("CloseHandle failed (error %s) after %s" % (self._error(), call))

    def ident(self, path):
        """(attributes, (volume, index)) of the path itself, through one handle that does not follow a link."""
        handle = self._open(path, 0x80, True)   # FILE_READ_ATTRIBUTES
        try:
            info = self._info(handle)
            return int(info.dwFileAttributes), (int(info.dwVolumeSerialNumber),
                                                (int(info.nFileIndexHigh) << 32) | int(info.nFileIndexLow))
        finally:
            self._given_back(handle, "the reading of a place's identity")

    def secured(self, path, folder, most=0):
        """{"attributes", "owner" (a SID's bytes), "list" (the access list's bytes or None), "data" (a file's first
        `most` bytes, else None)} of a path, all through one handle on the name itself that does not follow a link."""
        c = self.c
        handle = self._open(path, 0x20000 | 0x80 | (0 if folder else 0x1), folder)   # READ_CONTROL, attributes, data
        closed = False
        try:
            info = self._info(handle)
            owner, dacl, sd = c.c_void_p(), c.c_void_p(), c.c_void_p()
            code = self.GetSecurityInfo(handle, 1, 0x1 | 0x4, c.byref(owner), None, c.byref(dacl), None, c.byref(sd))
            if code != 0:   # OWNER_ and DACL_SECURITY_INFORMATION
                raise Fault("GetSecurityInfo", code)
            try:
                sid = c.string_at(owner.value, 8 + 4 * c.c_ubyte.from_address(owner.value + 1).value) \
                    if owner.value else b""
                listed = None
                if dacl.value:
                    listed = c.string_at(dacl.value, c.c_uint16.from_address(dacl.value + 2).value)
            finally:
                if self.LocalFree(sd):
                    raise Fault("LocalFree", self._error())
            data = None
            attributes = int(info.dwFileAttributes)
            if not folder and not attributes & (DIRECTORY | REPARSE):
                import msvcrt
                fd = msvcrt.open_osfhandle(handle, os.O_RDONLY)
                closed = True   # the descriptor owns the handle now
                try:
                    data = b""
                    while len(data) < most:
                        got = os.read(fd, most - len(data))
                        if not got:
                            break
                        data += got
                finally:
                    os.close(fd)
            return {"attributes": attributes, "owner": sid, "list": listed, "data": data}
        finally:
            if not closed:
                self._given_back(handle, "the reading of a file of the watch's own")

    def facts(self, path):
        """{"type": the drive's type, "fs": its file system's name, "flags": its flags, "device", "volume", "short",
        "long"} of a place on a drive: the first three required (Fault), the rest None where the system gives none."""
        c, w = self.c, self.w
        root = path[:3]
        out = {"type": int(self.GetDriveTypeW(root)), "device": None, "volume": None, "short": None, "long": None}
        flags, name = w.DWORD(), c.create_unicode_buffer(64)
        if not self.GetVolumeInformationW(root, None, 0, None, None, c.byref(flags), name, 64):
            raise Fault("GetVolumeInformationW", self._error())
        out.update(fs=name.value, flags=int(flags.value))
        buf = c.create_unicode_buffer(1024)
        if self.QueryDosDeviceW(path[:2], buf, 1024):
            out["device"] = buf.value or None
        buf = c.create_unicode_buffer(64)
        if self.GetVolumeNameForVolumeMountPointW(root, buf, 64):
            out["volume"] = buf.value or None
        buf = c.create_unicode_buffer(32768)
        got = self.GetShortPathNameW(path, buf, 32768)
        if 0 < got < 32768:
            out["short"] = buf.value
        buf = c.create_unicode_buffer(32768)
        got = self.GetLongPathNameW(path, buf, 32768)
        if 0 < got < 32768:
            out["long"] = buf.value
        return out

    def own_sid(self):
        """The SID's text of the process's own user (its token's TokenUser), or None."""
        c, w = self.c, self.w
        token = w.HANDLE()
        if not self.OpenProcessToken(self.GetCurrentProcess(), 0x0008, c.byref(token)):   # TOKEN_QUERY
            return None
        try:
            size = w.DWORD()
            self.GetTokenInformation(token, 1, None, 0, c.byref(size))   # TokenUser: its size first
            if not 0 < size.value <= 4096:
                return None
            buf = c.create_string_buffer(size.value)
            if not self.GetTokenInformation(token, 1, buf, size.value, c.byref(size)):
                return None
            at = c.c_void_p.from_buffer(buf).value
            if not at:
                return None
            return sid_text(c.string_at(at, 8 + 4 * c.c_ubyte.from_address(at + 1).value))
        except ValueError:
            return None
        finally:
            self.CloseHandle(token)

    # the log -------------------------------------------------------------------------------------------------------
    def log(self, args, timeout):
        return run_wevtutil(args, timeout, self.helpers)

    def close(self, why):
        return self.helpers.end(why)

    @staticmethod
    def pid():
        return os.getpid()

    @staticmethod
    def wall():
        return time.time()

    @staticmethod
    def mono():
        return time.monotonic()


# --- the feed: one per watch --------------------------------------------------------------------------------------
class Feed:
    """The watch's side on Windows, one per watch, with the face of protected.Feed: round() from the reader's thread
    (its dict: "file", "places", "reaches", "episode", "counts", "left", "changed", "gone", "said", and "holes":
    [(label or None, kind, words)], each a hole of the result said by the watch), close() from any thread. path: the
    places file; system: the System (a test's), or None: one made at the first round that needs it, by make()."""

    SECTION = "PROTECTED PATHS (Windows; ADR-0014):"
    HOW = ("an audit entry of the watch's own on each place, set and read back through one held handle, and the"
           " Security log's file events read each round by wevtutil; it tells, it refuses nothing")
    WHO = "the watch's reading"
    UNREAD_WHAT = "event(s) of the Security log"
    STOP_WORDS = "the protected places at the stop: %s"
    COUNT_KEYS = ("read", "named", "others", "own", "cut", "mark", "audit", "entries", "left", "audits_left",
                  "not_seen")
    JUDGED = ("judged: a reach of a protected place (in the one vocabulary of both systems: read, written, removed or"
              " renamed away; of a folder, read is a listing, and a file or a folder made or renamed into it, an entry"
              " removed or renamed out of it; a rename is told as removed or renamed away of the old name and a file"
              " made or renamed into it of the folder) by a process of a tree the"
              " watch holds - its root, a process act of it at the round's sample, a child it kept, or on Windows"
              " with Sysmon a child its events 1 tell - is a line of the tree's own (source os, tool file) and"
              " PROTECTED-PATH (high); a reach by a process the watch's record of processes does not hold, after one"
              " round's wait, is a line of the record and PROTECTED-PATH-UNPLACED; a reach by a process of no tree"
              " the watch holds is not kept; an event that names no place is read no further. A place is watched only"
              " once the log has been read past a mark taken before its entry was set, and NOT protected while the"
              " log is not read. Not judged: a name the event gives that mixes short and long names, that folds"
              " outside ASCII otherwise than the language folds it, or that reaches the place through a hard link or"
              " a junction outside it; a file inside whose audit list takes nothing from the place's; a short process"
              " that ended before the round where no Sysmon tells its start (not placed, said). Each reach's time is"
              " the log's; nothing here refuses an open (D-1)")

    def __init__(self, path, system=None, make=None, timeout=None):
        self.path = path
        self.home = None   # P4.3b (G-7): the watch's own home (its watch sets it): a place of it is NOT protected
        self.state_path = os.path.join(os.path.dirname(path), STATE_NAME)
        self.system, self.make, self.system_why = system, make or System, None
        self.timeout = LOG_SECONDS if timeout is None else timeout
        self.lock = threading.Lock()
        self.closed = self.ended = None
        self.ident = self.problem = None
        self.read_once, self.gone = False, []
        self.places = []
        self.claim = None            # C-3: this run's own claim on the audit: {"before", "set", "at", "known"}
        self.audits_left = []        # C-3: the claims of watches that ended without undoing: never undone, kept, said
        self.records = []            # C-2, C-5: each entry set and not yet taken back, with the identity it was set on
        self.left_read = False
        self.audit = None            # the subcategory's success: True, False, or None not read
        self.audit_why = None
        self.audit_taken = False     # E4: another turned it off after this watch saw it on: not turned on again
        self.mine = None             # the watch's own user's SID text (A-6), read once
        self.mark = self.mark_time = None   # the Security log's record the next reading starts above, and its time
        self.log_why = None          # C-4: why the log was not read this round (None: read, or nothing to read)
        self.holes, self.said = [], []
        self.since = None
        self.cut_last = False
        self.close_holes = []
        self.counts = {"read": 0, "named": 0, "others": 0, "own": 0, "cut": 0, "unread": {}}

    def set_every(self, every):
        """One question of the log waits at most half the watch's interval, and LOG_SECONDS (not measured: how long
        wevtutil takes on a busy Security log; a late one is ended and said, and the next round asks again)."""
        if isinstance(every, (int, float)) and every > 0:
            self.timeout = min(LOG_SECONDS, every / 2.0)

    # the system ----------------------------------------------------------------------------------------------------
    def _ready(self):
        """The system made once (None) or why not (every place NOT protected, said)."""
        if self.system is None and self.system_why is None:
            try:
                self.system = self.make()
            except Exception as exc:
                self.system_why = NO_SYSTEM % words(_flat(exc))
        if self.system is not None and self.mine is None:
            try:
                self.mine = self.system.own_sid() or ""
            except Exception:
                self.mine = ""
        return self.system_why

    def _now(self):
        return self.system.mono() if self.system is not None else time.monotonic()

    def _stamp(self):
        return protected.stamp(self.system.wall() if self.system is not None else time.time())

    def _hole(self, label, kind, text):
        self.holes.append((label, kind, text))

    def _stuck(self):
        """C-7: where the thread could not give back what it took on for a call, the feed ends."""
        why = getattr(self.system, "stuck", None) if self.system is not None else None
        if why and self.ended is None:
            self.ended = ENDED % words(why)
            self._hole(None, "ended", self.ended)
        return self.ended

    # the places file and the watch's own state (A-6) ------------------------------------------------------------
    def read_judged(self, path, most):
        """(the bytes of a file of the watch's home, None), (None, None) where it is not there, or (None, why it is
        not used): it and its folder read through one handle that follows no link, each the watch's user's own
        alone (list_problem)."""
        try:
            folder = self.system.secured(os.path.dirname(path), True)
        except FileNotFoundError:
            return None, "its folder is not there"
        except OSError as exc:
            return None, "its folder cannot be read (%s)" % _flat(exc)
        if folder["attributes"] & REPARSE or not folder["attributes"] & DIRECTORY:
            return None, "its folder is a link, or not a folder (a link is not followed)"
        why = list_problem(folder["owner"], folder["list"], self.mine, "its folder")
        if why:
            return None, why
        try:
            got = self.system.secured(path, False, most + 1)
        except FileNotFoundError:
            return None, None
        except OSError as exc:
            return None, "it cannot be opened (%s)" % _flat(exc)
        if got["attributes"] & REPARSE:
            return None, "it is a link (a link is not followed)"
        if got["attributes"] & DIRECTORY or got["data"] is None:
            return None, "it is not a regular file"
        why = list_problem(got["owner"], got["list"], self.mine, "it")
        if why:
            return None, why
        if len(got["data"]) > most:
            return None, "it holds more than %d bytes" % most
        return got["data"], None

    def judge_own(self, path):
        """P4.3b (ADR-0014 G-8): a file of the watch's own in its home - the record of the reaches whose names are kept
        - judged as its file of places is (read_judged: it and its folder through one handle that follows no link,
        the watch's user's own, no other may write them); a file not there yet by its folder alone. None, or why."""
        if self.system is None or self.system_why is not None:
            return "the system's calls to judge it are not ready"
        _data, why = self.read_judged(path, 0)
        return why

    def read_places(self):
        """(places, None) where the file is read and of its form; ([], None) where there is none; (None, why)."""
        data, why = self.read_judged(self.path, protected.PLACES_FILE_MAX)
        if why is not None:
            return None, why
        if data is None:
            return [], None
        try:
            doc = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None, "it is not JSON in UTF-8"
        return protected.judge_places(doc, protected.WINDOWS)

    def _file(self):
        """Reads the places file where it changed (its identity, size and time, read without following a link);
        True where the places changed."""
        try:
            st = os.lstat(self.path)
            ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        except FileNotFoundError:
            ident = None
        except OSError as exc:
            ident = ("unreadable", exc.errno)
        if self.read_once and ident == self.ident:
            return False
        self.read_once, self.ident = True, ident
        if ident is None:   # no file: nothing is named, and nothing of the system is made for it
            places, problem = [], None
        elif self._ready() is not None:
            places, problem = None, self.system_why
        else:
            places, problem = self.read_places()
        before = [(p["label"], p["key"]) for p in self.places]
        if ident is None and problem is None and before:   # A-6: gone after it named places: a hole by each label
            self.gone = [label for label, _ in before]
        self.problem = problem
        now, kept = [], {p["key"]: p for p in self.places}
        for p in (places if problem is None else []):
            key = p["path"].lower()
            old = kept.get(key)
            if old is not None and old["label"] == p["label"]:
                old["leave"] = p[protected.NAMES_LEAVE] is True   # P4.3 (E-2): the place's word as the file says it now
                now.append(old)
                continue
            now.append({"label": p["label"], "path": p["path"], "leave": p[protected.NAMES_LEAVE] is True,
                        "key": key, "state": protected.NOT_PROTECTED,
                        "why": "not set yet", "since": self._stamp(), "file": None, "set": False, "record": None,
                        "ident": None, "prefixes": [plain(p["path"]).lower()], "retry_at": None, "held": False,
                        "mark": None, "marked": False, "ready": False})
        self.places = now
        return before != [(p["label"], p["key"]) for p in self.places]

    def _state_doc(self):
        return {"v": STATE_VERSION, "audit": None if self.claim is None else {
                    k: self.claim[k] for k in ("before", "set", "at")},
                "audits_left": [dict(left) for left in self.audits_left],
                "entries": [{k: r[k] for k in RECORD_KEYS} for r in self.records]}

    def _state_write(self):
        """The watch's own state written whole (a file beside it, then put in its place); why not, or None."""
        temp = self.state_path + ".new"
        try:
            with open(temp, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(self._state_doc(), ensure_ascii=True, sort_keys=True))
            os.replace(temp, self.state_path)
        except OSError as exc:
            return _flat(exc)
        return None

    def _state_written(self):
        why = self._state_write()
        if why:
            self._hole(None, "state", "the watch's own state could not be written (%s): what it set may not be"
                       " remembered by a watch after it" % why)

    def _state_read(self):
        """The state a watch before this one left (what it set and did not take back): (doc, None) or (None, why)."""
        data, why = self.read_judged(self.state_path, protected.PLACES_FILE_MAX)
        if why is not None or data is None:
            return None, why
        try:
            doc = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None, "it is not JSON in UTF-8"
        return (doc, None) if state_ok(doc) else (None, "it is not of its form")

    def _left_behind(self):
        """At the first round (C-2, C-3): what a watch before this one set and did not take back. Its entries are
        this watch's to take back, each held first to the identity it was set on; its claim on the audit is never
        undone - the setting is left as found (it may have become another's), the claim kept and said at each
        start."""
        doc, why = self._state_read()
        if doc is None:
            self._hole(None, "state", "the watch's own state %s, of what a watch before it set, is not used (%s):"
                       " what that watch set may be left on the machine" % (words(self.state_path), why))
            return
        lefts = list(doc["audits_left"]) + ([doc["audit"]] if doc["audit"] is not None else [])
        if len(lefts) > AUDITS_LEFT_MAX:
            self._hole(None, "audits left", "%d older claim(s) on the audit, left by watches that ended without"
                       " undoing, are past the bound of %d kept: forgotten" % (len(lefts) - AUDITS_LEFT_MAX,
                                                                              AUDITS_LEFT_MAX))
            lefts = lefts[-AUDITS_LEFT_MAX:]
        self.audits_left = [dict(left) for left in lefts]
        for left in self.audits_left:
            self.said.append(AUDIT_LEFT_SAID % words(left.get("at") or "a time not kept"))
        self.records = [dict(r, key=r["path"].lower(), retry_at=None) for r in doc["entries"]]
        self._state_written()

    # the audit policy (decision 4, E1, C-2, C-3) ---------------------------------------------------------------
    def _audit_read(self):
        """The subcategory's setting read; this run's claim held to it: an outcome not known is settled by it, and a
        reading that is not what the watch set gives the claim up (it is not the watch's to turn off then)."""
        try:
            value = self.system.audit_policy()
        except Exception as exc:
            self.audit, self.audit_why = None, "the audit policy could not be read (%s)" % words(_flat(exc))
            return None
        self.audit, self.audit_why = bool(value & SUCCESS), None
        claim = self.claim
        if claim is not None:
            if not claim["known"]:
                if value & SUCCESS:
                    claim.update(known=True, set=int(value))
                    self.said.append("the audit of the file system read on: the watch's turning took (it is turned"
                                     " off at the end)")
                else:
                    self.claim = None
                    self.said.append("the audit of the file system read off: the watch's turning did not take")
                self._state_written()
            elif value != claim["set"]:
                self.claim = None
                self.said.append(AUDIT_CHANGED % (value, claim["set"]))
                self._state_written()
        return value

    def _audit_on(self):
        """None where the subcategory's success is on (turned on here where it was off, its claim kept first), else
        why. C-2: where it is not known whether the turning took, the claim is kept and the setting read again."""
        value = self._audit_read()
        if value is None:
            return self.audit_why
        if value & SUCCESS:
            return None
        if self.audit_taken:
            return AUDIT_OFF
        self.claim = {"before": int(value), "set": None, "at": self._stamp(), "known": False}
        why = self._state_write()
        if why:
            self.claim = None
            return NO_STATE % why
        failed = None
        try:
            self.system.set_audit_policy((value & FAILURE) | SUCCESS)
        except Exception as exc:
            failed = words(_flat(exc))
        try:
            back = self.system.audit_policy()
        except Exception as exc:   # not known: the claim is kept, and read again at the next round
            return AUDIT_UNKNOWN % (failed or "it was asked", words(_flat(exc)))
        if back & SUCCESS:
            self.claim.update(known=True, set=int(back))
            self._state_written()
            self.audit = True
            self.said.append("the audit of the file system turned on by the watch (it was off; it is turned off at the"
                             " end, where every reading since shows what the watch set)")
            return None
        self.claim = None
        self._state_written()
        self.audit = False
        return AUDIT_REFUSED % (failed or "read back off: an organisation's own policy may be above it")

    def _audit_back(self, why):
        """C-3: the subcategory's success turned off again - the failure setting left as it is now - only by the run
        that turned it on and only where every reading since showed what it set; C-2: what could not be done is kept
        and tried again, and said."""
        claim = self.claim
        if claim is None:
            return
        try:
            value = self.system.audit_policy()
        except Exception as exc:
            self._hole(None, "audit back", "the audit of the file system, which the watch turned on, could not be read"
                       " to be turned off (%s): its claim is kept and it is tried again" % words(_flat(exc)))
            return
        if not value & SUCCESS:
            self.claim = None
            self.said.append("the audit of the file system was already off (%s): nothing was turned" % why)
        elif not claim["known"]:   # G-10 (P4.3b): no reading since showed what the watch set: not undone
            self.said.append("the audit of the file system reads on, and whether the watch's own turning took was never"
                             " read (%s): it is not turned off - its setting may be another's - and its claim is kept"
                             " and said by every watch after it" % why)
            return
        elif value != claim["set"]:
            self.claim = None
            self.said.append(AUDIT_CHANGED % (value, claim["set"]))
        else:
            failed = None
            try:
                self.system.set_audit_policy((value & FAILURE) or NONE)   # NONE: off; 0 would leave it unchanged
            except Exception as exc:
                failed = words(_flat(exc))
            try:
                back = self.system.audit_policy()
            except Exception as exc:
                back, failed = SUCCESS, "%s; read back: %s" % (failed or "asked", words(_flat(exc)))
            if back & SUCCESS:
                self._hole(None, "audit back", "the audit of the file system, which the watch turned on, could not be"
                           " turned off again (%s): its claim is kept and it is tried again; where the watch ends"
                           " first it is left on and said by every watch after it" % (failed or "read back on"))
                return
            self.claim = None
            self.said.append("the audit of the file system turned off again (%s)" % why)
        self._state_written()

    # the place (C-1, C-5, C-6) -------------------------------------------------------------------------------------
    def _set(self, place, why, retry=False, keep=False):
        changed = place["state"] != protected.NOT_PROTECTED or place["why"] != why
        place.update(state=protected.NOT_PROTECTED, why=why, retry_at=self._now() + RETRY_SECONDS if retry else None)
        if changed:
            place["since"] = self._stamp()
        if not keep:
            place.update(set=False, record=None, ready=False, mark=None, marked=False)

    def _watched(self, place):
        if place["state"] != protected.WATCHED:
            place.update(state=protected.WATCHED, why=None, since=self._stamp())
        place["retry_at"] = None

    def _overlap(self, place):
        """C-7: the label of an earlier place this one lies inside, or holds, in any form of their names."""
        mine = [x + "\\" for x in place["prefixes"]]
        for other in self.places:
            if other is place:
                return None
            for theirs in (x + "\\" for x in other["prefixes"]):
                if any(m.startswith(theirs) or theirs.startswith(m) for m in mine):
                    return other["label"]
        return None

    def _walk(self, path):
        """The place's own attributes, each folder above it held to be no link; raises protected.NotPlace."""
        parts = path[3:].split("\\")
        for i in range(len(parts)):
            here = path[:3] + "\\".join(parts[:i + 1])
            try:
                got = self.system.attributes(here)
            except FileNotFoundError:
                raise protected.NotPlace(NOT_THERE % "ERROR_FILE_NOT_FOUND", soft=True)
            except OSError as exc:
                raise protected.NotPlace(NOT_THERE % _flat(exc))
            if got & REPARSE:
                raise protected.NotPlace(A_LINK % "a reparse point", soft=True)
            if i < len(parts) - 1 and not got & DIRECTORY:
                raise protected.NotPlace(NOT_THERE % "a part above it is not a folder", soft=True)
        return got

    def _at_path(self, path, ident):
        """C-1: the path, walked again with no link followed, names the very folder or file held (its identity)."""
        try:
            self._walk(path)
            got = self.system.ident(path)
        except (protected.NotPlace, OSError):
            return False
        return got[1] == ident and not got[0] & REPARSE

    def _read_held(self, handle, ident):
        """(control, the list's bytes) of the held place, its identity held first; NotPlace where it is not the one."""
        attrs, now = self.system.held_ident(handle)
        if attrs & REPARSE or now != ident:
            raise protected.NotPlace(CHANGED)
        return self.system.held_list(handle)

    def _mark_now(self):
        """(the newest record of the log, its time) now, or raises Fault with why it could not be read (C-4)."""
        text, failed = self.system.log(newest_args(), self.timeout)
        if failed is not None:
            raise Fault("wevtutil", 0, ": " + words(failed))
        rid, when, bad = record_time(text)
        if bad is not None:
            raise Fault("wevtutil", 0, ": " + words(bad))
        return rid or 0, when

    def _protect(self, place):
        """E2, C-1, C-5, C-6: the place checked, its list read and judged through a held handle, the audit on, a mark
        of the log taken, its record kept, the list read again through a held handle, its entry set and the whole
        list read back, the path held to the handle's identity; or NOT protected, said, nothing left on it."""
        path = place["path"]
        if drive_root(path):
            return self._set(place, A_ROOT)
        if self.home and protected.at_home_resolved(plain(path), plain(self.home), windows=True, resolve=lambda p: (
                plain(os.path.realpath(p)))):   # P4.3b (G-7); P4.4b (I-10): by what each resolves to, too
            return self._set(place, protected.WATCH_HOME)
        if share(path):
            return self._set(place, ON_A_SHARE % "a path of a server's")
        try:
            facts = self.system.facts(path)
        except Exception as exc:
            return self._set(place, NOT_THERE % words(_flat(exc)), retry=True)
        if facts["type"] == DRIVE_REMOTE:
            return self._set(place, ON_A_SHARE % "a drive the system names remote")
        if facts["type"] not in (DRIVE_FIXED, DRIVE_REMOVABLE):
            return self._set(place, DRIVE_KIND % facts["type"])
        if not (facts.get("flags") or 0) & PERSISTENT_ACLS:
            return self._set(place, NO_LISTS % words(facts.get("fs") or "not named", 40))
        if (facts.get("fs") or "").upper() != MEASURED_FS:   # G-10 (P4.3b): read by the volume's own call above
            return self._set(place, OTHER_FS % words(facts.get("fs") or "not named", 40))
        device = facts.get("device") or ""
        if not device.startswith("\\Device\\"):   # C-7 (F-14): a substituted drive, or one not read
            return self._set(place, STANDS_FOR % ("a substituted drive" if device else "what it stands for not read"))
        prefixes = [plain(path).lower()]
        for extra in (facts.get("long"), facts.get("short"), device + path[2:],
                      (facts.get("volume") or "").rstrip("\\") + path[2:] if facts.get("volume") else None):
            if extra and plain(extra).lower() not in prefixes:
                prefixes.append(plain(extra).lower())
        place["prefixes"] = prefixes
        other = self._overlap(place)
        if other is not None:
            return self._set(place, OVERLAP % words(other, protected.LABEL_MAX))
        try:
            attributes = self._walk(path)
        except protected.NotPlace as exc:
            return self._set(place, str(exc))
        place["file"] = not attributes & DIRECTORY
        ours = ACE_FILE if place["file"] else ACE_FOLDER
        if not place["file"]:   # C-6: the system writes the entry into each thing inside: a named bound
            try:
                inside = self.system.count(path, ENTRIES_MAX)
            except Exception as exc:
                return self._set(place, "what is inside it could not be counted (%s)" % words(_flat(exc)), retry=True)
            if inside > ENTRIES_MAX:
                return self._set(place, PAST_ENTRIES, retry=True)
        # the look: the list read and judged before anything is turned on (C-5), through a handle that refuses
        # nobody (F-2); the setting's own hold reads it again, held to this identity, before anything is set
        try:
            handle = self.system.look(path)
        except FileNotFoundError:
            return self._set(place, NOT_THERE % "ERROR_FILE_NOT_FOUND")
        except Exception as exc:
            return self._set(place, NOT_LOOKED % words(_flat(exc)), retry=True)
        try:
            attrs, ident = self.system.held_ident(handle)
            if attrs & REPARSE:
                return self._set(place, A_LINK % "a reparse point")
            if not self._at_path(path, ident):
                return self._set(place, MOVED)
            control, data = self.system.held_list(handle)
            _, aces = entries(data)
        except Exception as exc:
            return self._set(place, NOT_SET % words(_flat(exc)), retry=True)
        finally:
            self._release(handle)
        foreign = [a[0] for a in aces if a[0] in OTHER_KINDS]
        if foreign:
            return self._set(place, OTHER_KIND % foreign[0])
        before = own_entries(aces)
        record = None
        if ours in before:
            record = next((r for r in self.records if r["key"] == place["key"] and tuple(r["ident"]) == ident), None)
            if record is None:
                return self._set(place, NOT_OURS)
        why = self._audit_on()   # C-5: only once the list is judged
        if why:
            return self._set(place, why, retry=True)
        if record is not None:   # set by a watch before this one, on this very place: taken as this watch's own
            try:
                mark = self._mark_now()
            except Exception as exc:
                return self._set(place, LOG_FOR_MARK % words(_flat(exc)))
            self._marked_from(mark)
            place.update(set=True, record=record, ident=ident, mark=mark[0], marked=False, ready=True)
            record.update(left=None, retry_at=None)
            self.said.append('the protected place "%s": its entry, set by a watch before this one on this very %s,'
                             " taken as this watch's own" % (words(place["label"], protected.LABEL_MAX),
                                                              "file" if place["file"] else "folder"))
            return None
        try:   # C-4: the mark is taken before the entry is set
            mark = self._mark_now()
        except Exception as exc:
            return self._set(place, LOG_FOR_MARK % words(_flat(exc)))
        self._marked_from(mark)
        record = {"path": path, "key": place["key"], "file": place["file"], "label": place["label"],
                  "ident": list(ident), "absent": data is None, "protected": bool(control & SE_SACL_PROTECTED),
                  "as_left": None, "at": self._stamp(), "left": None, "retry_at": None}
        self.records.append(record)
        why = self._state_write()
        if why:
            self.records.remove(record)
            return self._set(place, NO_STATE % why, retry=True)
        # the hold (F-2: at a setting alone): read again, set, read back, the path held to the handle (C-1, C-5)
        try:
            handle = self.system.hold(path)
        except Exception as exc:
            self.records.remove(record)
            self._state_written()
            return self._set(place, NOT_HELD % words(_flat(exc)), retry=True)
        self.said.append(HELD_SAID % (words(place["label"], protected.LABEL_MAX), "setting"))
        try:
            try:
                again = self._read_held(handle, ident)
            except protected.NotPlace:
                self.records.remove(record)
                self._state_written()
                return self._set(place, CHANGED)
            if again != (control, data):
                self.records.remove(record)
                self._state_written()
                return self._set(place, CHANGED)
            asked = None
            try:
                self.system.set_held_list(handle, with_ours(data, ours), record["protected"])
            except Exception as exc:   # C-2: whether it took is not known: read again below
                asked = words(_flat(exc))
            try:
                after_control, after = self._read_held(handle, ident)
                problem = read_back(control, data, after_control, after, ours, True)
            except Exception as exc:
                problem = "read back: %s" % words(_flat(exc))
            if problem is None and not self._at_path(path, ident):
                problem = "its path no longer names the folder or file held"
            if problem is not None or asked is not None:
                self._take_back(handle, record, "its setting was not as asked (%s)" % (problem or asked))
                return self._set(place, NOT_SET % (problem or asked), retry=True)
        finally:
            self._release(handle)
        place.update(set=True, record=record, ident=ident, mark=mark[0], marked=False, ready=True)
        return None

    def _release(self, handle):
        try:
            self.system.release(handle)
        except Exception as exc:
            self._hole(None, "handle", "a handle the watch held on a place could not be given back (%s)" %
                       words(_flat(exc)))

    def _take_back(self, handle, record, why):
        """The watch's entry taken off the held place (the last of its form among its own entries) with the list's
        mark of protection as it was found (C-5, P4.2c), and the whole list read back as it was before the entry -
        its own entries, those from above, its mark; a place that had no list set back to none (clear_held_list),
        its mark as found, and read back. The record goes where this is done; else it is kept, said, and tried again
        (C-2), what the trying left kept with it (as_left) once the entry is off. F-3 (P4.2d): at a later trying a
        list, or its mark, is set back only where the list is still as the watch left it; where another changed it
        meanwhile - or the entry was gone before the watch took it off - what is there is left as it is, and said."""
        ours = ACE_FILE if record["file"] else ACE_FOLDER
        ident, want = tuple(record["ident"]), record["protected"]
        found, last = False, None
        label = words(record["label"], protected.LABEL_MAX)
        found_words = "%s (protected %s)" % ("none" if record["absent"] else "there", want)
        try:
            control, data = last = self._read_held(handle, ident)
            new, found = without_ours(data, ours)
            asked = None
            if found:
                try:
                    self.system.set_held_list(handle, new, want)   # a list, never none (see set_held_list)
                except Exception as exc:   # C-2: not known: read again
                    asked = words(_flat(exc))
                control, data = last = self._read_held(handle, ident)
                problem = None
                if not (data is None and record["absent"] and not entries(new)[1]):   # none already: as it was
                    # a place that had no list: its mark is set by clear_held_list below, and read after it
                    problem = read_back(control if record["absent"] else want * SE_SACL_PROTECTED, new, control,
                                        data, ours, False)
                if problem is not None:
                    raise Fault("SetSecurityInfo", 0, ": %s%s" % (problem, " (%s)" % asked if asked else ""))
                if record["absent"] and data is not None and entries(data)[1]:
                    # F-3: entries of another's put on it meanwhile, where it had no list: left with them
                    return self._taken(record, found, why, LIST_LEFT % (
                        label, "its audit list was given entries by another while the watch's entry was on it",
                        list_words(control, data), found_words))
            elif record["as_left"] is not None:
                if {"list": list_digest(data), "protected": bool(control & SE_SACL_PROTECTED)} != record["as_left"]:
                    return self._taken(record, found, why, LIST_LEFT % (
                        label, "its audit list was changed by another since the watch took its entry off",
                        list_words(control, data), found_words))
            elif (data is None) != record["absent"] or bool(control & SE_SACL_PROTECTED) != want:
                return self._taken(record, found, why, LIST_LEFT % (
                    label, "the watch's entry was gone before the watch took it off (by another, or by a watch whose"
                    " record of it was not kept)", list_words(control, data), found_words))
            marked = bool(control & SE_SACL_PROTECTED) == want
            if record["absent"]:   # it had no list: none again, its mark as found
                if data is not None or not marked:
                    try:
                        self.system.clear_held_list(handle, want)
                    except Exception as exc:
                        asked = words(_flat(exc))
                    control, data = last = self._read_held(handle, ident)
                if data is not None:
                    raise Fault("SetKernelObjectSecurity", 0, ": read back, the place holds a list where it had"
                                " none%s" % (" (%s)" % asked if asked else ""))
            elif not marked:   # the entry off at a trying before, the list as it left it: its mark as found
                try:
                    self.system.set_held_list(handle, data, want)
                except Exception as exc:
                    asked = words(_flat(exc))
                after_control, after = last = self._read_held(handle, ident)
                problem = read_back(want * SE_SACL_PROTECTED, data, after_control, after, ours, False)
                if problem is not None:
                    raise Fault("SetSecurityInfo", 0, ": %s%s" % (problem, " (%s)" % asked if asked else ""))
                control, data = after_control, after
            if bool(control & SE_SACL_PROTECTED) != want:
                raise Fault("SetKernelObjectSecurity" if record["absent"] else "SetSecurityInfo", 0,
                            ": read back, the list's mark of protection is %s, not as it was found (%s)%s" % (
                                bool(control & SE_SACL_PROTECTED), want, " (%s)" % asked if asked else ""))
        except Exception as exc:
            if last is not None and last[1] is not None and ours in own_entries(entries(last[1])[1]):
                pass   # the entry still on it: the next trying takes it off again
            elif last is not None and (found or record["as_left"] is not None):
                record["as_left"] = {"list": list_digest(last[1]), "protected": bool(last[0] & SE_SACL_PROTECTED)}
            record.update(left="%s; %s" % (why, words(_flat(exc))), retry_at=self._now() + RETRY_SECONDS)
            self._hole(record["label"], "entry left", ENTRY_LEFT % (label, record["left"]))
            self._state_written()
            return False
        return self._taken(record, found, why)

    def _taken(self, record, found, why, left=None):
        """The record let go - its entry off, or gone before - and said; where what is there was left as it is (F-3),
        that said too, a hole by the label."""
        self.records.remove(record)
        self._state_written()
        self.said.append('the watch\'s entry on the protected place "%s" %s (%s)' % (
            words(record["label"], protected.LABEL_MAX), "removed" if found else "was already gone", why))
        if left is not None:
            self._hole(record["label"], "list left", left)
        return True

    def _remove(self, record, why):
        """C-5: an entry of the watch's own taken back from where it was set: the place looked at (F-2: refusing
        nobody) and held to the identity kept; only then held (the hold the system weighs, at a taking back alone),
        held to it again, and taken back (_take_back). Not there, or another at its path: kept, said, tried again."""
        try:
            looked = self.system.look(record["path"])
            try:
                attrs, ident = self.system.held_ident(looked)
            finally:
                self._release(looked)
            handle = None
            if ident == tuple(record["ident"]) and not attrs & REPARSE:
                handle = self.system.hold(record["path"])
        except Exception as exc:
            record.update(left=NOT_AT_PATH % (why, words(_flat(exc))), retry_at=self._now() + RETRY_SECONDS)
            self._hole(record["label"], "entry left", ENTRY_LEFT % (words(record["label"], protected.LABEL_MAX),
                                                                    record["left"]))
            self._state_written()
            return False
        if handle is None:
            record.update(left=ANOTHER_AT_PATH % why, retry_at=self._now() + RETRY_SECONDS)
            self._hole(record["label"], "entry left", ENTRY_LEFT % (words(record["label"], protected.LABEL_MAX),
                                                                    record["left"]))
            self._state_written()
            return False
        self.said.append(HELD_SAID % (words(record["label"], protected.LABEL_MAX), "taking back"))
        try:
            attrs, ident = self.system.held_ident(handle)
            if ident != tuple(record["ident"]) or attrs & REPARSE:
                record.update(left=ANOTHER_AT_PATH % why, retry_at=self._now() + RETRY_SECONDS)
                self._hole(record["label"], "entry left", ENTRY_LEFT % (words(record["label"], protected.LABEL_MAX),
                                                                        record["left"]))
                self._state_written()
                return False
            return self._take_back(handle, record, why)
        except Exception as exc:
            record.update(left="%s; %s" % (why, words(_flat(exc))), retry_at=self._now() + RETRY_SECONDS)
            self._hole(record["label"], "entry left", ENTRY_LEFT % (words(record["label"], protected.LABEL_MAX),
                                                                    record["left"]))
            self._state_written()
            return False
        finally:
            self._release(handle)

    def _hold(self, place):
        """E4, at every round: a place set looked at through a handle that refuses nobody (F-2: no right the system
        weighs), held to the folder or file it was set on and to its entry."""
        kind = "file" if place["file"] else "folder"
        place["ready"] = False
        try:
            handle = self.system.look(place["path"])
        except FileNotFoundError:
            self._left_elsewhere(place, kind)
            return self._set(place, NOT_THERE % "ERROR_FILE_NOT_FOUND")
        except Exception as exc:
            return self._set(place, NOT_LOOKED % words(_flat(exc)), retry=True, keep=True)
        try:
            attrs, ident = self.system.held_ident(handle)
            same = ident == place["ident"] and not attrs & REPARSE
            data = self.system.held_list(handle)[1] if same else None
        except Exception as exc:
            return self._set(place, "its audit list could not be read (%s)" % words(_flat(exc)), retry=True,
                             keep=True)
        finally:
            self._release(handle)
        if not same:
            self._left_elsewhere(place, kind)
            self._set(place, ELSEWHERE % kind)
            return self._protect(place)
        if (ACE_FILE if place["file"] else ACE_FOLDER) not in own_entries(entries(data)[1]):
            if place["record"] in self.records:
                self.records.remove(place["record"])   # gone: nothing of it is left to take back
                self._state_written()
            self._set(place, GONE)
            place["held"] = True
            return None
        if self.audit is False:
            return self._set(place, AUDIT_OFF, keep=True)
        if self.audit is None:
            return self._set(place, self.audit_why or "the audit policy could not be read", keep=True)
        place["ready"] = True
        return None

    def _left_elsewhere(self, place, kind):
        """The folder or file a place's entry was set on is no longer at its path: its record is kept, said, and
        tried again (C-2); where it was moved, the entry went with it."""
        record = place["record"]
        if record is not None:
            record.update(left=LEFT_MAYBE % (kind, words(place["label"], protected.LABEL_MAX)),
                          retry_at=self._now() + RETRY_SECONDS)
            self._hole(place["label"], "left", record["left"])
            self._state_written()
        place.update(set=False, record=None)

    # the round -----------------------------------------------------------------------------------------------------
    def _reconcile(self):
        if self.system is None and not self.places:
            return
        if self._ready() is not None:
            for p in self.places:
                self._set(p, self.system_why)
            return
        if self.places and (any(p["set"] for p in self.places) or self.claim is not None):
            before = self.audit
            value = self._audit_read()
            if value is not None and not value & SUCCESS and before is not False and \
                    any(p["set"] for p in self.places):
                self.audit_taken = True
                self._hole(None, "audit off", "the audit of the file system was turned off by another: nothing of"
                           " the places is told while it is off")
        now = self._now()
        for p in self.places:
            if p["set"]:
                self._hold(p)
            elif not p["held"] and (p["retry_at"] is None or now >= p["retry_at"]):
                self._protect(p)
        mine = {id(p["record"]) for p in self.places if p["set"] and p["record"] is not None}
        for record in list(self.records):   # C-2: what is no longer named, or was left, is taken back, tried again
            if id(record) in mine:
                continue
            if record.get("retry_at") is None or now >= record["retry_at"]:
                self._remove(record, "no longer named" if record.get("left") is None else "tried again")
            elif record.get("left"):
                self._hole(record["label"], "entry left", ENTRY_LEFT % (words(record["label"], protected.LABEL_MAX),
                                                                        record["left"]))
        if not self.places:
            self._audit_back("no place is named")

    def _marked_from(self, mark):
        """The log's reading begins at the first mark taken (C-4), its own record's time held (C-7)."""
        if self.mark is None:
            self.mark, self.mark_time = mark
            self.since = self.since or self._stamp()

    def _labels(self):
        return ", ".join('"%s"' % words(p["label"], protected.LABEL_MAX) for p in self.places) or "no place"

    def _log_fault(self, kind, text):
        self.log_why = text
        self._hole(None, kind, text)

    def _read(self, out):
        """E3, E4, C-4, C-7: the file events since the mark, read and placed in the round's reaches; the log's
        losses said; log_why set where the log was not read this round."""
        self.log_why = None
        if self.mark is None:
            return
        labels = self._labels()
        text, failed = self.system.log(newest_args(), self.timeout)
        newest, newest_time, bad = record_time(text) if failed is None else (None, None, failed)
        if bad is not None:
            return self._log_fault("log", "the Security log could not be read this round (%s): a reach of %s is told"
                                   " when it is read again, from record %d" % (words(bad), labels, self.mark))
        if newest is None and self.mark == 0:   # the log holds nothing yet: read, and nothing in it
            self.cut_last = False
            return self._read_past()
        if newest is None or newest < self.mark:
            self._hole(None, "log cleared", "the Security log was cleared, or its numbers began again (its newest"
                       " record %s, the watch's mark %d): a reach of %s before it is not told" % (newest, self.mark,
                                                                                                  labels))
            self.mark, self.mark_time = 0, None
            for p in self.places:   # G-10 (P4.3b): each place's own mark, of the numbers before, begins again with it
                if p["mark"] is not None:
                    p["mark"] = 0
            if newest is None:
                return
        after, after_time = self.mark, self.mark_time
        seen_mark, top, top_time = False, None, None
        if newest > after or after > 0:
            text, failed = self.system.log(events_args(after, newest), self.timeout)
            if failed is not None:
                return self._log_fault("log", "the Security log's file events could not be read this round (%s): a"
                                       " reach of %s is told when they are read, from record %d" % (
                                           words(failed), labels, after))
            top, top_time, count, seen_mark = self._take(text, out, labels, after, after_time)
            self.cut_last = count >= EVENTS_CAP
            if self.cut_last:
                self.counts["cut"] += 1
        else:
            self.cut_last = False
        text, failed = self.system.log(oldest_args(), self.timeout)
        oldest, _, bad = record_time(text) if failed is None else (None, None, failed)
        if bad is not None:
            return self._log_fault("log oldest", "whether the Security log turned over could not be read (%s): a reach"
                                   " of %s may have been lost unsaid" % (words(bad), labels))
        if after > 0 and oldest is not None and oldest > after + 1:
            self._hole(None, "log turned", "the Security log turned over past the watch's mark: records %d to %d are"
                       " gone, not read: a reach of %s in them is not told" % (after + 1, oldest - 1, labels))
        elif after > 0 and not seen_mark and (oldest is None or oldest <= after):
            self._hole(None, "log refilled", "the Security log no longer holds the watch's mark, record %d, though it"
                       " did not turn over past it: it was cleared and filled again; a reach of %s before it is not"
                       " told" % (after, labels))
        if self.cut_last and top is not None:
            self.mark, self.mark_time = top, top_time
        else:
            self.mark, self.mark_time = newest, newest_time
        self._read_past()

    def _read_past(self):
        for p in self.places:   # C-4: a place is watched once the log is read past its own mark
            if p["set"] and p["mark"] is not None and self.mark >= p["mark"]:
                p["marked"] = True

    def _take(self, text, out, labels, after, after_time):
        """Each event of one answer: the mark's own record held to its time (C-7); a loss of the log said; a file
        event read no further than its object's name where it names no place; else a reach. Returns (the highest
        record read, its time, the events, whether the mark's own record was there)."""
        top, top_time, count, seen_mark, me = None, None, 0, False, self.system.pid()
        for m in EVENT.finditer(text or ""):
            chunk = m.group(0)
            rid = os_sysmon.RECORD_ID.search(chunk)
            rid = int(rid.group(1)) if rid else None
            when_text = os_sysmon.SYSTEM_TIME.search(chunk)
            when_text = when_text.group(1) if when_text else None
            if rid is None or rid != after:
                count += 1
            if rid is not None and rid == after:
                seen_mark = True
                if after_time is not None and when_text != after_time:
                    self._hole(None, "log refilled", "the Security log's record %d, the watch's mark, now holds another"
                               " event: the log was cleared and filled again past it; a reach of %s before it is"
                               " not told" % (after, labels))
                continue
            if rid is not None and (top is None or rid > top):
                top, top_time = rid, when_text
            eid = EVENT_ID.search(chunk)
            eid = int(eid.group(1)) if eid else None
            self.counts["read"] += 1
            if eid in LOSS_EVENTS:
                self._hole(None, LOSS_KINDS[eid], "the Security log says %s (record %s): a reach of %s about then may"
                           " not be told" % (LOSS_EVENTS[eid], rid, labels))
                continue
            if eid != FILE_EVENT:
                self._unread("an event of another number")
                continue
            name = event_fields(chunk).get("ObjectName")
            if not name:
                self._unread("a file event with no object's name")
                continue
            hit = matched(name, self.places)
            if hit is None:
                self.counts["others"] += 1   # read no further, kept nowhere
                continue
            place, rest = hit
            got = event_fields(chunk, ("ProcessId", "ProcessName", "AccessMask"))
            when = logged(when_text) if when_text else None
            pid = int(got["ProcessId"], 16) if HEX.match(got.get("ProcessId") or "") else None
            mask = int(got["AccessMask"], 16) if HEX.match(got.get("AccessMask") or "") else None
            if pid is None or when is None or mask is None:
                self._hole(place["label"], "event unread", 'a file event of the protected place "%s" could not be'
                           " read (its process, its time or its access is not of its form): not told" %
                           words(place["label"], protected.LABEL_MAX))
                continue
            self.counts["named"] += 1
            if pid == me:
                self.counts["own"] += 1
                continue
            program = (got.get("ProcessName") or "").strip()
            image = discover.image_name(program) if program and program != "-" else None
            kind = self._kind(place, rest)
            out["reaches"].append({"at": protected.stamp(when), "boot": None, "pid": pid, "label": place["label"],
                                   "path": name, "kind": kind, "done": done_of(mask, kind),   # C-9: by its kind
                                   "image": words(image, 80) if image else None, "time_from": "logged",
                                   "leave": place.get("leave") is True,   # P4.3 (E-2): whether its names may leave
                                   "program": program_of(program, place)})   # P4.3b (G-3)
        return top, top_time, count, seen_mark

    def _kind(self, place, rest):
        if rest == "" or rest.startswith(":"):
            return "file" if place["file"] else "folder"
        try:
            return "folder" if self.system.attributes(place["path"] + rest) & DIRECTORY else "file"
        except Exception:
            return EITHER

    def _unread(self, why):
        self.counts["unread"][why] = self.counts["unread"].get(why, 0) + 1

    def _states(self):
        """C-4: a place set and held is watched only where the log was read this round past its mark; while the log
        is not read, NOT protected, by its label, for as long as that stands."""
        for p in self.places:
            if not (p["set"] and p["ready"]):
                continue
            if self.log_why:
                self._set(p, LOG_UNREAD % words(self.log_why), keep=True)
            elif p["marked"]:
                self._watched(p)
            else:
                self._set(p, WAITING, keep=True)

    def _counts(self):
        audit = ("not read" if self.audit is None else "off" if not self.audit else
                 "on, turned on by the watch" if self.claim is not None else "on, as it was found")
        return {"since": self.since, "lost": {"count": 0}, "beyond": {}, "not_seen": {},
                "unread": dict(self.counts["unread"]), "read": self.counts["read"], "named": self.counts["named"],
                "others": self.counts["others"], "own": self.counts["own"], "cut": self.counts["cut"],
                "mark": self.mark, "audit": audit, "entries": len(self.records),
                "left": sum(1 for r in self.records if r.get("left")), "audits_left": len(self.audits_left)}

    @staticmethod
    def counts_words(counts):
        return ("  the watch's reading: events of the Security log read %s (naming a place %s; naming none, read no"
                " further %s; its own %s); reads cut at their bound of %d, read on at the next round: %s; the mark:"
                " record %s; the audit of the file system: %s; entries of the watch's own on the machine: %s, of"
                " them left and tried again: %s; claims on the audit left by watches that ended without undoing,"
                " never undone: %s" % tuple(
                    counts.get(k) if k else EVENTS_CAP for k in ("read", "named", "others", "own", None, "cut", "mark",
                                                                 "audit", "entries", "left", "audits_left")))

    def _out(self, out, changed):
        out.update(file=self.problem, changed=changed, gone=self.gone, holes=list(self.holes),
                   places=[{"label": p["label"], "state": p["state"], "why": p["why"]} for p in self.places],
                   counts=self._counts() if self.places or self.records else None, said=list(self.said))
        self.gone = []
        return out

    def round(self):
        with self.lock:
            out = {"file": None, "places": [], "reaches": [], "episode": None, "counts": None, "left": [],
                   "changed": False, "gone": [], "holes": []}
            self.holes, self.said = [], []
            if self.closed is not None:
                out["episode"] = "closed: %s" % self.closed
                return out
            changed = False
            try:
                changed = self._file()
                if self.ended is None and not self.left_read:   # a watch before this one that ended without undoing
                    self.left_read = True
                    if os.path.lexists(self.state_path):
                        if self._ready() is None:
                            self._left_behind()
                        else:
                            self._hole(None, "state", "the watch's own state %s, of what a watch before it set, is not"
                                       " read (%s): what that watch set may be left on the machine" % (
                                           words(self.state_path), self.system_why))
                if self.ended is None:
                    self._reconcile()
                if self.ended is None and self.system is not None and self.system_why is None and self.places:
                    self._read(out)
                    self._stuck()
                if self.ended is None:
                    self._states()
            except Exception as exc:   # never the round's failure: every place NOT protected, said
                self._stuck()
                for p in self.places:
                    self._set(p, "the round of the protected places failed (%s)" % words(_flat(exc)), retry=True,
                              keep=True)
            if self._stuck():
                for p in self.places:
                    self._set(p, self.ended, keep=True)
            self._unreturned()
            return self._out(out, changed)

    def _unreturned(self):
        """G-10 (P4.3b): each handle the system did not take back since the last round, said (its call, its code)."""
        said = getattr(self.system, "unreturned", None) if self.system is not None else None
        while said:
            self._hole(None, "handle", "a handle the watch opened to read could not be given back (%s)" % words(
                said.pop(0)))

    def close(self, why="the watch stopped (Stop)"):
        """E1, E2, C-2, C-3: every entry of the watch's own taken back (held to its identity), the audit turned off
        where this run turned it on and every reading since showed what it set; its state written; what was done
        returned in words, what could not be done kept in the state and in close_holes."""
        with self.lock:
            self.closed = why
            self.holes, self.said = [], []
            if self.system is None:
                return []
            for record in list(self.records):
                self._remove(record, "the watch ended")
            self._audit_back("the watch ended")
            if self.claim is not None:
                self._hole(None, "audit left", "the audit of the file system, which this watch turned on, is left on:"
                           " its claim is kept in the record, and a watch after this one leaves it as it is found and"
                           " says it")
            if self.cut_last:
                self._hole(None, "log cut", "at the end the Security log held more file events than the last read's"
                           " bound of %d: what came after record %s is not read" % (EVENTS_CAP, self.mark))
            try:
                self.said += ["a reading of the log still out: %s" % t for t in self.system.close(why) or ()]
            except Exception as exc:
                self._hole(None, "log helper", "a reading of the log could not be ended (%s)" % words(_flat(exc)))
            self._state_written()
            self.close_holes = [text for _, _, text in self.holes]
            return list(self.said)
