"""Linux: the protected places, watched (Raqib 2's ADR-0014 decisions 2, 3, 5,
6 and 7; task P4.1). A person or an administrator names folders and files no
AI agent may touch; the agent of Raqib 2 writes them, each with a label, into
a file of the watch's home (PLACES_NAME, beside the record of rounds), and a
live watch on Linux reads it every round (read_places: its form is judged; a
file that is not of its form is a hole, said, and nothing of it is used). A
helper process of the watch's own (serve(), started by Client with the fixed
program SERVE_PROGRAM, or `python -m raqib.protected --serve`) holds the
kernel's fanotify marks on those places and tells, in lines, each reach of
them: what was done, the place's label, the path, the process's number. It
tells; it never answers, delays or refuses an open: the permission events of
fanotify are not asked for by it, and no mask of its holds one (CLAUDE.md rule 6,
D-1). A second listener, apart from it, asks them for a place set to
"refused" - which nothing in the tree sets (P13.4, below).
The watch places each reach in an agent's tree by its own record of
processes (place(): the trees it holds, the children it kept, the process
events' records), writes it as a line of source os, tool file (line()), and
the catalog's PROTECTED-PATH and PROTECTED-PATH-UNPLACED judge it.

What was measured, and where. On a throwaway Linux of GitHub (kernel 7.0.0,
ext4, as root; docs/measurements/2026-12-02-protected-paths.md): fanotify
through the C library's fanotify_init and fanotify_mark; a mark on a folder
with its children (FAN_EVENT_ON_CHILD) told opens, reads, writes and closes
after writing of the folder's own entries with the process's number, and
nothing of a folder inside it; a mark that tells by name (FAN_REPORT_DFID_NAME)
told a file made, renamed and removed, with the number and no descriptor; an
event's descriptor names the file through /proc/self/fd; a process that ended
before its event was read is gone from /proc. Measured again here, by this
task's own probe and by tests/test_protected_helper.py (kernel 6.18, ext4, as
root): the same; and more - the kernel merges the events of one process on
one file while they wait (one event: opened, read, written, closed after
writing); a mark is set on the folder or the file a descriptor opened for
reading names, with no path (a descriptor opened O_PATH is refused, EBADF);
name_to_handle_at with AT_EMPTY_PATH gives the handle an event by name
carries; the event's fsid is the f_fsid of fstatvfs as val[0] | val[1] << 32;
a group that tells by name alone (FAN_REPORT_DFID_NAME) tells nothing of a
file's own removal or renaming (FAN_DELETE_SELF, FAN_MOVE_SELF on a file
mark), and one that tells by handle as well (FAN_REPORT_FID with it) tells
both, with the process's number; a file opened and then renamed before its
event was read is named by /proc/self/fd by its new name, and one removed by
its last name with " (deleted)" after it; a descriptor opened before a mark tells its reads after the mark (FAN_ACCESS,
with the process's number), and a read through a memory map tells nothing. Not measured: any other kernel or
file system, a network share or a file system in user space (each is NOT
protected here, by its type: the spec's "a path on a share"), a machine under
load, how many marks a machine may hold, a folder opened in a folder made a
moment before its mark (not seen: decision 3, said in the product), and the
cost to the machine.

What is read in the kernel's source and its header (include/uapi/linux/
fanotify.h), not measured: the numbers of the flags and the masks below; the
shape of an event (fanotify_event_metadata: event_len u32, vers u8 (3),
reserved u8, metadata_len u16, mask u64, fd s32, pid s32; 24 bytes) and of an
information record after it (a header: info_type u8, pad u8, len u16; then,
for a handle, the fsid of 8 bytes, a file_handle - handle_bytes u32,
handle_type s32, the handle - and, for a record by name, a name ended by a
zero byte); that the queue of a group holds 16384 events unless told
otherwise (here it is not told otherwise: no flag of an unbounded queue is asked) and says
an overflow with an event of FAN_Q_OVERFLOW; that a mark's inode leaving
removes the mark.

Two groups (decision 3, as measured): READS, a group with descriptors, holds
on each folder of a place the mask READS_FOLDER (opened, read, written,
closed after writing, of its entries and of itself) and on a place that is a
file READS_FILE; NAMES, a group that tells by handle and by name, holds on
each folder NAMES_FOLDER (made, removed, renamed from, renamed to, and the
folder's own removal or renaming) and on a file NAMES_FILE (its own removal
or renaming). A folder made inside a place, or renamed into it, is marked
when NAMES tells of it, with what is inside it; one renamed out or removed is
let go (the marks the kernel keeps on a folder renamed out are counted as
left: `marks_left`; what they tell is not of a place and is counted as
`outside`). Never the whole file system (decision 3).

A folder made inside a place is marked only from its parent's own descriptor, its parent opened by its path and held
to the folder that told of it by identity (device and inode, read from the descriptor, never from a path's text);
at each asking each watched place's path is opened again and held to the folder or file marked for it, and where
they differ the place is marked again, or is NOT protected (Amendment A, A-3). A file the helper cannot hold to a
place - opened through another view of the file system, as a container's, or moved out before its event was read -
is counted by the place it may be of (`not_seen`) and said (A-8).

No link is followed (`opened()`): a place is opened from / one part at a time
with O_NOFOLLOW, each folder of it from its parent's descriptor the same way;
a place that is a link, leads through one, or is neither a folder nor a
regular file, is NOT protected, said. A mark is set on the descriptor that
was opened, so what is marked is what was checked. Bounds, each named: the
places (PLACES_MAX), a label (LABEL_MAX), a path (PATH_BYTES_MAX), the places'
line (PLACES_BYTES_MAX), the folders marked on the machine (FOLDERS_MAX, two
marks each), how deep a place's folders go (DEPTH_MAX), the reaches held
between two asks (REACHES_MAX), the reaches of one answer (SERVE_MAX) and its
bytes (LINE_MAX). A place whose folders pass a bound, that is not there, on
a file system that gives no events, or whose mark the kernel refuses, is NOT
protected, said, with no mark left on it; one whose own folder or file is
removed or renamed has lost its marks: NOT protected, said. Each such place
is tried again at an ask: one whose walk failed (a bound, a refused mark) once RETRY_SECONDS have passed, and never
under the lock the reading needs for the whole of its walk (A-7); the others at every ask. What passes
REACHES_MAX is counted by the place's label (`beyond`); an overflow of a
group's queue is counted (`lost`) and said for every place; a message the
helper cannot read is counted by why (`unread`), never guessed; every length
read from the kernel is checked before it is believed; every descriptor an
event brings is closed, always (one the helper cannot read as the kernel's,
or that is one of its own, is counted and never closed). A-5: each read of the reads' group is sized to the
descriptors the helper may still hold (one event a descriptor, RESERVE kept for its walks; none free, the read is
held back and counted, `held_back`, the kernel keeping the events queued), and the helper raises its own limit of
descriptors to the hard one where it is allowed; a header it does not believe ends its reading - what that read
holds after it cannot be found, and its descriptors are closed with the helper, which the watch ends and starts
again - said; what the helper holds for the watch is bounded (REACHES_MAX), the rest counted by label. The
helper's own events (its walks) are counted as `own` and are not told. The seam itself refuses, by number, a mark
of a mount or of a whole file system and any class but telling (A-11). Nothing at the module's top names what one
system alone has (A-1): a watch off Linux never loads it.

The time of a reach is when the helper read it (wall clock and boot clock),
not the act's: the kernel's event has no time. The helper writes no file and
starts no program; it reads its input, the kernel's descriptors, the folders
of the places, /proc/self/fd and /proc/self/mountinfo, and writes its output.
The places file (A-6) and its folder are the watch's user's own and no other may write them, or it is a hole and
nothing of it is used; an empty list protects nothing; a file gone after it named places is a hole by each label.
Everything of the system goes through a Kernel a test replaces.

P4.2 (Windows): the places' form (judge_places, with the system WINDOWS), the placing (place(): a start that is a UTC
time held as the ticks are) and the line (line_pair) are Windows' too: raqib/winprotected.py reads them from here, and
nothing of the helper - its Kernel, its Watcher, its serve() - is built there.

P4.3 (ADR-0014 E-2): a place of the file may say whether the names inside it may leave the machine (names_leave); one
that does not say it is one whose names may not. The helper is given the label and the path alone; the Feed carries
each place's word on its reaches ("leave"), and line_pair writes the line of a reach whose names may not leave with
its label, what was done and file or folder, and no path nor anything made from it. The whole reach, with its path,
is kept by the watch in a record of its own on the machine (raqib/host.py PROTECTED_KEPT_NAME), never sent.

P4.4 (ADR-0014 C-9, H-0): one vocabulary of what was done for both systems (VOCABULARY: each word one meaning, a
system's feed saying the words it tells and what it cannot tell apart as that - DONE is Linux's, raqib/winprotected.py
WIN_DONE Windows'); a label may hold a mark that joins a letter, directly after a letter (label_problem).

P13.4 (ADR-0027 decisions 1, 2, 3, 5 and 7, and the lines of decision 6): refusing an agent's opening, behind a switch
that is off (Feed.refusing: nothing outside a test calls it, and the places file cannot say it). For a place set to
"refused" the helper starts a second listener, a process of its own (Answerer, started by Refuser with the fixed
program ANSWER_PROGRAM, through its guard), which alone holds a group of the kernel's permission events on OPENING
(FAN_OPEN_PERM; never on reading, never a mount, never a file system: AskingKernel refuses each by number), marked on
the folders the watching listener marks, one by one. An opening is refused where the opener's number is, at that
instant, of a process the watch's own record shows in an agent's tree (held_now(), handed each round: Client.hand) - the
listener has its own copy, so it waits on nobody - and that process, held by a handle of the kernel's since its start
was found to be the record's, has not ended. Every other opening is let go at once: a process not placed, one that is
nobody's agent, the product's own. What is not answered within ANSWER_SECONDS is let go and counted; its guard ends a
listener not heard for GUARD_LOOKS looks, and a timer of the kernel's own ends one that is stuck a moment later were the
guard gone: the kernel then lets every waiting opening go, and the place is watched alone until the watch is started
again. It opens no file of a place by its name, but folders, whose opening is not asked about, and the system's own file
of a process; of a file it reads the handle an event brings, and closes it. Measured
(ADR-0026's paper, and tests/test_protected_helper.py, on one machine alone): a listing of a folder is not asked about,
nor is a pipe's opening; a handle that names a file and does not open it brings no event. Read in the kernel's source,
not measured: an event whose handle the kernel cannot make, for want of a descriptor or another cause, is refused by the
kernel itself, whoever opens - so the listener keeps free what one read may bring (READ_EVENTS), and says what was so
refused; and a kernel that asks about a pipe would have the listener wait for its writer, so its handles never wait.

P13.5 (ADR-0027 Amendment A), the switch off as before. Whose tree is an agent's for a refusal is not whose a reach is
written of (A-1): the watch holds a tree wherever a process talks outward and has a child, so each class of its trees is
named here with its side (tree_class), and one alone is refused, the tree of an agent the catalog knows by its program's
own name (TREES_REFUSED); a tree marked benign, an editor, a browser named by the address it talks to, a root of acts,
one found by its rhythm and one the inventory alone makes are not, and an agent the catalog does not know is not. A
parent is believed only where it began before its child (A-2). An opener the record does not hold is placed at the
event: its parents are read from the system while it waits, each shown to be itself, to WALK_MOST steps, inside the
answer's bound, until a process held is met (refused), or what a person sits at, one of the product's own, the bound or
a parent that is gone (let go: A-6). The guard is a process apart from the helper, in a session of its own (Guard, keep():
A-3): what stops the watch's group stops neither it nor the listener, and it ends a listener that is stopped as one that
is stuck, by the one signal a stopped process takes; the helper holds the listener by the kernel's handle beside it. Who
holds root's rights can stop the helper, the guard and the listener together: an opener then waits until one of them is
continued or ended. A folder removed is forgotten, one moved out is held as out to a bound, where the place falls back
(A-4). Each change of a place's state is said, each reason a kind of its own, the counts kept in the watch's state, and
refusals told to nobody said as a count (A-5). Every event is answered; the guard's bound is the whole bound of a
waiting: what an opening waited before the listener was given the processor is not known to it (A-7). A refusal's line is
of the tree it was refused by (OpenerPid: A-8). The product's own are the listener, its guard, the helper, the watch and
the service whose number the switch is given; a record not made anew for RECORD_ROUNDS rounds refuses nobody, said
(A-9). A fault of one handle behind other events of the same read is not told to the listener by the kernel (read in its
source, not measured)."""
from __future__ import annotations

import collections
import datetime
import errno
import json
import os
import select
import signal
import stat
import struct
import sys
import threading
import time
import unicodedata

from raqib import procevents

# --- the kernel's numbers (include/uapi/linux/fanotify.h: read, not measured; which of them told what: measured) ---
FAN_CLOEXEC, FAN_NONBLOCK, FAN_CLASS_NOTIF = 0x1, 0x2, 0x0
FAN_REPORT_FID, FAN_REPORT_DIR_FID, FAN_REPORT_NAME = 0x200, 0x400, 0x800
FAN_ACCESS, FAN_MODIFY, FAN_CLOSE_WRITE, FAN_OPEN = 0x1, 0x2, 0x8, 0x20
FAN_MOVED_FROM, FAN_MOVED_TO, FAN_CREATE, FAN_DELETE = 0x40, 0x80, 0x100, 0x200
FAN_DELETE_SELF, FAN_MOVE_SELF, FAN_Q_OVERFLOW = 0x400, 0x800, 0x4000
FAN_EVENT_ON_CHILD, FAN_ONDIR = 0x08000000, 0x40000000
PERMISSION = 0x00010000 | 0x00020000 | 0x00040000   # FAN_OPEN_PERM, FAN_ACCESS_PERM, FAN_OPEN_EXEC_PERM: never asked
#                                                     by the listener that watches (Kernel)
FAN_MARK_ADD, FAN_MARK_REMOVE, FAN_MARK_DONT_FOLLOW, FAN_MARK_ONLYDIR = 0x1, 0x2, 0x4, 0x8
# A-11: what the seam refuses by number - a mark of a mount (0x10) or of a whole file system (0x100), and any class but
# telling (the class bits, 0x0c: content and pre-content, which wait for an answer)
MARK_REFUSED_BITS = 0x10 | 0x100
CLASS_BITS = 0x0C
AT_FDCWD, AT_EMPTY_PATH = -100, 0x1000
METADATA = struct.Struct("=IBBHQii")   # event_len, vers, reserved, metadata_len, mask, fd, pid: 24 bytes
METADATA_VERSION = 3
INFO = struct.Struct("=BBH")           # info_type, pad, len
HANDLE = struct.Struct("=Ii")          # handle_bytes, handle_type
INFO_FID, INFO_DFID_NAME, INFO_DFID = 1, 2, 3
HANDLE_MAX = 128                       # MAX_HANDLE_SZ
READS_INIT = FAN_CLASS_NOTIF | FAN_CLOEXEC | FAN_NONBLOCK
NAMES_INIT = READS_INIT | FAN_REPORT_FID | FAN_REPORT_DIR_FID | FAN_REPORT_NAME
EVENT_FLAGS = os.O_RDONLY | getattr(os, "O_LARGEFILE", 0) | getattr(os, "O_CLOEXEC", 0)
READS_FOLDER = FAN_OPEN | FAN_ACCESS | FAN_MODIFY | FAN_CLOSE_WRITE | FAN_EVENT_ON_CHILD | FAN_ONDIR
READS_FILE = FAN_OPEN | FAN_ACCESS | FAN_MODIFY | FAN_CLOSE_WRITE
NAMES_FOLDER = FAN_CREATE | FAN_DELETE | FAN_MOVED_FROM | FAN_MOVED_TO | FAN_DELETE_SELF | FAN_MOVE_SELF | FAN_ONDIR
NAMES_FILE = FAN_DELETE_SELF | FAN_MOVE_SELF
assert not (READS_FOLDER | READS_FILE | NAMES_FOLDER | NAMES_FILE) & PERMISSION   # D-1: nothing here answers an open
# P13.4 (ADR-0027): the asking listener's own (AskingKernel): opening alone (decision 5), of a folder's entries or of a
# file; the class whose events wait for an answer; a handle that never waits (a pipe with no writer would hold it)
FAN_CLASS_CONTENT, FAN_OPEN_PERM, FAN_ALLOW, FAN_DENY = 0x4, 0x00010000, 0x1, 0x2
RESPONSE = struct.Struct("=iI")        # the event's descriptor, the answer
ASK_INIT = FAN_CLASS_CONTENT | FAN_CLOEXEC | FAN_NONBLOCK
ASK_FLAGS = EVENT_FLAGS | getattr(os, "O_NONBLOCK", 0)
ASK_FOLDER, ASK_FILE = FAN_OPEN_PERM | FAN_EVENT_ON_CHILD, FAN_OPEN_PERM
ASK_MARKS = FAN_MARK_ADD | FAN_MARK_REMOVE | FAN_MARK_DONT_FOLLOW | FAN_MARK_ONLYDIR   # the flags of its marks, all
# P4.4 (ADR-0014 C-9): one vocabulary of what was done, for both systems' feeds. Each word means one thing on each
# system; a feed says the words it can tell, and what its system cannot tell apart it says as that, in one word of
# its own ("removed or renamed away"). Of the thing the line names: opened; read (of a folder: its listing); written
# (an append is a write); closed after writing; made; removed; renamed away (the name it had left by a rename);
# renamed here (a thing came to this name by a rename); removed or renamed away (which, not told). Of a folder the
# line names, where the system tells the folder and not the entry: a file, or a folder, made or renamed into it; an
# entry removed or renamed out of it; and, where it is no longer known whether the thing was a file or a folder,
# written or a file (or a folder) made or renamed into it. Accessed: an access of none of these.
OPENED, READ, WRITTEN, CLOSED_WRITTEN = "opened", "read", "written", "closed after writing"
MADE, REMOVED, RENAMED_AWAY, RENAMED_HERE = "made", "removed", "renamed away", "renamed here"
REMOVED_OR_RENAMED = "removed or renamed away"
FILE_INTO, FOLDER_INTO = "a file made or renamed into it", "a folder made or renamed into it"
ENTRY_OUT = "an entry removed or renamed out of it"
WRITTEN_OR_FILE_INTO = "written or a file made or renamed into it"
WRITTEN_OR_FOLDER_INTO = "written or a folder made or renamed into it"
ACCESSED = "accessed"
VOCABULARY = (OPENED, READ, WRITTEN, CLOSED_WRITTEN, MADE, REMOVED, RENAMED_AWAY, RENAMED_HERE, REMOVED_OR_RENAMED,
              FILE_INTO, FOLDER_INTO, ENTRY_OUT, WRITTEN_OR_FILE_INTO, WRITTEN_OR_FOLDER_INTO, ACCESSED)
# Linux tells each of these apart (measured): an entry made, renamed out or in, or removed is told by its name; the
# place's own renaming or removal by its mark (FAN_MOVE_SELF, FAN_DELETE_SELF)
DONE = ((FAN_OPEN, OPENED), (FAN_ACCESS, READ), (FAN_MODIFY, WRITTEN), (FAN_CLOSE_WRITE, CLOSED_WRITTEN),
        (FAN_CREATE, MADE), (FAN_MOVED_FROM, RENAMED_AWAY), (FAN_MOVED_TO, RENAMED_HERE), (FAN_DELETE, REMOVED),
        (FAN_MOVE_SELF, RENAMED_AWAY), (FAN_DELETE_SELF, REMOVED))
DONE_WORDS = tuple(sorted({w for _, w in DONE}))   # the words Linux's helper says: a reach of another is not its
assert set(DONE_WORDS) <= set(VOCABULARY)
OPENING_REFUSED = "opening refused"   # P13.4 (ADR-0027 decision 6): a refusal's own word, alone on its line; no reach's

# --- the bounds ------------------------------------------------------------------------------------------------
PLACES_NAME = "protected.json"   # in the watch's home (raqib/host.py host_dir), written by the agent of Raqib 2
PLACES_VERSION = 1
PLACES_MAX = 64
LABEL_MAX = 80
PATH_BYTES_MAX = 4096
PLACES_BYTES_MAX = 60000   # the places' line to the helper: within a pipe's 64 KiB, so its one write never waits
PLACES_FILE_MAX = 1 << 18  # the bytes of the places file read at most
FOLDERS_MAX = 4096         # folders marked on the machine, every place together (two marks each)
DEPTH_MAX = 64             # how deep a place's folders go below it
REACHES_MAX = 4096         # reaches held between two asks; past it counted by label (`beyond`)
SERVE_MAX = 1000           # reaches one answer holds at most; the rest with the next (`more`)
LINE_MAX = procevents.LINE_MAX
READ_BYTES = 65536         # one read of a group's descriptor
DRAIN_MOST = 64            # reads of the reads' group in one go at most (then the names' group has its turn)
POLL_SECONDS = 0.25
MOUNTINFO_MAX = 1 << 22
UNREAD_MAX = 64            # kinds of what was not read, kept at most (each is a fixed word); the rest one count
RETRY_SECONDS = 120.0      # A-7: a place whose walk failed (a bound, a refused mark) is tried again at most this often
RESERVE = DEPTH_MAX + 32   # A-5: descriptors kept free of a read, for the helper's own walks and its interpreter
# P13.4 (ADR-0027 decision 3): the asking listener's bounds, each the builder's (docs/review/ of the task, q-11, q-12)
ANSWER_SECONDS = 0.050     # an opening not answered within this is let go, and counted
BEAT_SECONDS = 0.1         # the listener is heard at each turn of its answering, at least this often
LOOK_SECONDS = 0.1         # one look of its guard: GUARD_LOOKS running with nothing heard, and it is ended
GUARD_LOOKS = 5
TIMER_SECONDS = 0.75       # the kernel's own timer, put off at each beat: it ends the listener were the guard gone
BEGIN_SECONDS = 5.0        # the listener says it is ready within this, or it is ended
END_SECONDS = 1.0          # how long the end of a listener that was ended is waited for
READ_EVENTS = 64           # events of one read of it: descriptors it keeps free for them
HELD_MAX = 4096            # processes held as agents' at most
HOLD_AT_ONCE = 16          # processes handed to it in one line: its answering waits for no more
OUT_LINES_MAX = 1 << 18    # bytes of what it tells kept while the helper does not read; past it counted (`untold`)
OUT_FOLDERS_MAX = 1 << 16  # folders moved out of a place whose marks stay with the kernel, known at most
WALK_MOST = 16             # P13.5 (A-6): an opener's parents read from the system at the event, at most
RECORD_ROUNDS = 3          # P13.5 (A-9): rounds after which a record not made anew refuses nobody
EVERY_DEFAULT = 10.0       # a round's seconds where the watch does not say them (raqib/host.py)
ASIDE_MAX = 256            # P13.5 (A-1): the roots of trees set aside, handed with the record at most
SAID_REFUSED_MAX = 16      # lines of refusals said in words of one round; the rest one count
PREFIX = "the protected places are not watched: "
DELETED = " (deleted)"
# file systems a place is NOT protected on (not measured: the spec's "a path on a share", and the kernel's own)
GIVES_NONE = ("nfs", "nfs4", "cifs", "smb3", "smbfs", "9p", "ceph", "afs", "glusterfs", "lustre", "gfs2", "ocfs2",
              "davfs", "proc", "sysfs", "debugfs", "tracefs", "securityfs", "cgroup", "cgroup2", "devpts", "configfs",
              "pstore", "bpf", "efivarfs", "fusectl", "autofs")
WATCHED, NOT_PROTECTED = "watched", "not protected"
# P4.3b (ADR-0014 G-3): whether the program that reached lies inside the place - a reach's "program"
PROGRAM_INSIDE, PROGRAM_OUTSIDE, PROGRAM_UNKNOWN = "inside", "outside", "not known"
PROGRAMS = (PROGRAM_INSIDE, PROGRAM_OUTSIDE, PROGRAM_UNKNOWN)

# the words of why a place is NOT protected (the watch says them by the place's label)
NOT_THERE = "not there (%s)"
A_LINK = "it is a link, or leads through one (%s): no link is followed"
NOT_A_PLACE = "it is neither a folder nor a regular file"
NONE_GIVEN = "on a file system of type %s, which gives no events here (a share, user space or the kernel's own)"
TYPE_UNKNOWN = "the type of its file system is not known (%s)"
PAST_FOLDERS = "its folders pass the bound of %d folders marked on this machine (FOLDERS_MAX)" % FOLDERS_MAX
PAST_DEPTH = "its folders go deeper than %d (DEPTH_MAX)" % DEPTH_MAX
MARK_REFUSED = "a mark was refused (%s, %s)"
UNREADABLE = "a folder of it could not be read (%s)"
LOST = ("its marks were lost: it was %s (it is marked again at an asking where its path leads to a folder or a"
        " regular file again)")
MOVED = ("its path no longer leads to the folder that was marked (a folder above it renamed, or it moved): it is"
         " marked again at an asking where its path leads to a folder")
HEADER_ENDED = ("the helper's reading ended at a header of the kernel it does not believe (%s): what that read held"
                " after it is not read, and its descriptors are closed with the helper, which the watch ends")
UNREAD_OTHER = "other kinds, past the bound of kinds counted (UNREAD_MAX)"
NOT_IN_FILE = "past the places file's bound of %d places (PLACES_MAX)" % PLACES_MAX
PAST_BYTES = "past the bound of %d bytes of the places handed to the helper (PLACES_BYTES_MAX)" % PLACES_BYTES_MAX
MOUNT_INSIDE = "a file system of type %s is mounted inside it, which gives no events here"
OVERLAP = "it lies inside the place \"%s\", or holds it: one folder is one place's"

# P13.4 (ADR-0027): the words of why a place set to "refused" is watched and not refused
LET_GO = ": the kernel let every opening that waited go"
NOT_ASKED = "the kernel's permission events are not to be had here (%s)"
NOT_YET = "not yet: its listener is starting, or its folders are being marked"
NOT_BEGUN = "its listener did not say it was ready within %g s: it was ended" % BEGIN_SECONDS
NOT_STARTED = "its listener could not be started: %s"
STOPPED_ANSWERING = ("its listener stopped answering and was ended by its guard (not heard for %g s)" % (
    GUARD_LOOKS * LOOK_SECONDS) + LET_GO)
LISTENER_ENDED = "its listener ended (%s)" + LET_GO
GUARD_ENDED = "its guard ended (%s), and its listener with it" + LET_GO   # P13.5 (A-3)
END_NOT_SEEN = "; its end was not seen within %g s: an opening may wait on it still" % END_SECONDS   # P13.5 (A-7)
BY_TIMER = "by the kernel's timer, which it had stopped putting off"
ANSWER_HEADER = "a header of the kernel it does not believe: %s"
OUT_BOUND = ("%d folders moved out of the places are held, the most there may be (OUT_FOLDERS_MAX): it is asked for"
             " again once fewer are")
RECORD_OLD = ("the watch's record of processes was not made anew for %d rounds (RECORD_ROUNDS): nobody is refused by it"
              % RECORD_ROUNDS)
NO_HANDLE = "an opening the kernel made no handle for, and refused by itself (%s)"
MAYBE_EMPTY = "EAGAIN, or its opener ended before it was read"   # P13.5 (A-7): the one answer the kernel has for both
NOT_TAKEN = "an answer the kernel did not take (%s)"
GONE = "gone"              # a folder that is not there, or is another, when it is to be marked: nothing of the place
NOT_WATCHED = "it is not watched either"


def _flat(exc):
    """P4.3b (ADR-0014 G-1): an error said by its kind alone - its type's name, and its errno's name (or, on Windows,
    its system's code) where it has one - and never by its own text, which can hold the path it failed on: where a
    place's names are kept, that would be a name leaving the machine in a reason, a hole or the state."""
    name = type(exc).__name__
    code = getattr(exc, "winerror", None) if isinstance(exc, OSError) else None
    if isinstance(code, int) and not isinstance(code, bool):
        return "%s: error %d" % (name, code)
    code = getattr(exc, "errno", None) if isinstance(exc, OSError) else None
    if isinstance(code, int) and not isinstance(code, bool):
        return "%s: %s" % (name, errno.errorcode.get(code, "errno %d" % code))
    return name


def _why(exc):
    if isinstance(exc, OSError) and isinstance(exc.errno, int):
        return errno.errorcode.get(exc.errno, "errno %d" % exc.errno)
    return type(exc).__name__


def stamp(seconds):
    return datetime.datetime.fromtimestamp(seconds, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def words(text, most=300):
    """Words of a line: ASCII printable, one line, at most `most` characters."""
    text = "".join(c if " " <= c <= "~" else " " for c in str(text))
    return " ".join(text.split())[:most]


# --- the places file (decision 2) ------------------------------------------------------------------------------
LABEL_MARKS = " -_."   # P4.3b (ADR-0014 G-8): what a label holds beside letters and digits of any script


MARKS_RUN_MAX = 4   # P4.4b (ADR-0014 I-6): the marks that join a letter, in one run directly after a letter, at most
# P4.4b (I-6), P4.5b (ADR-0015 A-9, G-3): every character that shows nothing by itself is refused in a label - two labels
# would look alike and be two places: Unicode's own property Default_Ignorable_Code_Point (DerivedCoreProperties.txt,
# its ranges as Unicode 15.1 and 16.0 give them; Python's unicodedata holds no such property, so the list is the
# engine's, and a test holds it). Among them the marks that show nothing (the selectors of a variant, the joiner of
# graphemes, Mongolian's free variation selectors, Khmer's two invisible vowels) and the letters that show nothing
# (the Hangul fillers); the rest are of the category Cf, refused already as no letter, digit or mark.
DEFAULT_IGNORABLE = ((0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
                     (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
                     (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
                     (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF))
SHOWS_NOTHING = frozenset(c for first, last in DEFAULT_IGNORABLE for c in range(first, last + 1))


def _joins(c):
    """P4.4 (ADR-0014 H-0): whether c is a mark that joins a letter - of a Unicode category of combining marks (Mn,
    Mc, Me), which some scripts cannot be written without - and (P4.4b, I-6) one that shows something."""
    return unicodedata.category(c)[0] == "M" and ord(c) not in SHOWS_NOTHING


def label_problem(label):
    """Why `label` is not a place's label, or None: 1 to LABEL_MAX characters; P4.3b (G-8): letters and digits of any
    script (a letter: a character of a Unicode category L*; a digit: of Nd), spaces, hyphens, underscores and full
    stops, and nothing else - no quote, no bracket, no mark of another kind - and no space at either end; P4.4 (H-0),
    P4.4b (I-6): and a run of at most MARKS_RUN_MAX marks that join a letter (_joins) directly after a letter, never
    elsewhere - not first, not after a digit, a space or a sign; no mark that shows nothing; and the label in its
    composed form (Unicode's NFC), so that nothing is changed silently on an endpoint: the console composes what is
    typed before it is judged. Pure: the console and every endpoint judge a label alike."""
    if not isinstance(label, str) or not label or len(label) > LABEL_MAX:
        return "a label is text of 1 to %d characters" % LABEL_MAX
    run, after_letter, good = 0, False, label == label.strip()
    for c in label:
        if ord(c) in SHOWS_NOTHING:   # P4.5b (G-3): whatever its category, a character that shows nothing by itself
            good = False
            break
        category = unicodedata.category(c)
        if category[0] == "M":
            run += 1
            good = good and _joins(c) and after_letter and run <= MARKS_RUN_MAX
            continue
        run, after_letter = 0, category[0] == "L"
        good = good and (c in LABEL_MARKS or category[0] == "L" or category == "Nd")
    if not good:
        return ("a label is letters and digits of any script, spaces, hyphens, underscores and full stops, a run of at"
                " most %d marks that join a letter directly after a letter (none that shows nothing), and no space at"
                " either end" % MARKS_RUN_MAX)
    if unicodedata.normalize("NFC", label) != label:
        return "a label is in its composed form (Unicode NFC): the console composes what is typed"
    return None


WINDOWS = "win32"   # P4.2: the system whose places are whole paths of Windows (raqib/winprotected.py reads them)
# P4.3 (ADR-0014 E-2): a place's word whether the names inside it may leave the machine; not said: they may not
NAMES_LEAVE, NAMES_LEAVE_DEFAULT = "names_leave", False
PLACE_KEYS = ({"label", "path"}, {"label", "path", NAMES_LEAVE})
NOT_IN_A_NAME = '<>:"/\\|?*'   # characters no part of a Windows path holds (the system's own rule for names)


def path_bytes(path):
    """P4.3b (ADR-0014 G-8): a path's bytes in the one encoding its places are judged in on every system - UTF-8,
    strictly (a lone surrogate, which no file system's name in UTF-8 holds, is refused) - or None."""
    try:
        return path.encode("utf-8", "strict")
    except UnicodeError:
        return None


PATH_TEXT = "a path is text of UTF-8, strictly (a lone surrogate is not)"
# P4.3b (ADR-0014 G-7): what may not be named, judged purely on any system: the root of a file system; on Linux the
# kernel's own trees and what is in them; on Windows a drive's root and a share's, and the system's own folder of any
# drive and what is in it (the system's folder named as the system names it, \Windows; not measured where another
# drive or another name holds it). P4.4b (ADR-0014 I-10): on Linux the root of a file system mounted other than the
# first is not refused by name (a pure judging does not know the mounts); it is said among what is not covered
KERNEL_TREES = ("/proc", "/sys", "/dev")
WINDOWS_SYSTEM = "windows"
NOT_A_ROOT = "a path names no file system's root (the watch would hold every open of the system)"
NOT_THE_KERNEL = "a path lies in none of the kernel's own trees (%s)" % ", ".join(KERNEL_TREES)
NOT_THE_SYSTEM = "a path lies in no drive's \\Windows folder, the system's own"


def windows_path_problem(path):
    """P4.2: why `path` is not a whole path of Windows written plainly, or None: a drive's letter, a colon and a
    backslash, or \\\\server\\share; its parts joined by one backslash, none empty, none .
    or .., none ending in a space or a dot (the system would drop them and name another), no character a name may
    not hold, no device path (\\\\?\\, \\\\.\\), at most PATH_BYTES_MAX bytes of UTF-8 (path_bytes). P4.3b (G-7): not a
    drive's root (C:\\), not a share's root, nor a drive's \\Windows folder or anything in it. Pure, on any system."""
    if not isinstance(path, str) or not path:
        return "a path is a whole path of Windows (a drive's letter, a colon and a backslash, or \\\\server\\share)"
    raw = path_bytes(path)
    if raw is None:
        return PATH_TEXT
    if "\0" in path or len(raw) > PATH_BYTES_MAX or any(ord(c) < 32 for c in path):
        return "a path holds no control character and at most %d bytes" % PATH_BYTES_MAX
    if len(path) >= 3 and path[0].isascii() and path[0].isalpha() and path[1:3] == ":\\":
        parts = path[3:].split("\\") if len(path) > 3 else []
    elif path.startswith("\\\\"):
        parts = path[2:].split("\\")
        if parts[0] in ("?", "."):
            return "a path is written plainly: no device path (\\\\?\\ or \\\\.\\)"
        if len(parts) < 2:
            return "a path of a share names its server and its share (\\\\server\\share)"
    else:
        return "a path is a whole path of Windows (a drive's letter, a colon and a backslash, or \\\\server\\share)"
    for part in parts:
        if not part or part in (".", "..") or part[-1] in " ." or any(c in NOT_IN_A_NAME for c in part):
            return ("a path is written plainly: backslashes, no empty part, no . or .., no part ending in a space or"
                    " a dot, no character a name may not hold (%s)" % NOT_IN_A_NAME)
    if not parts or (path.startswith("\\\\") and len(parts) == 2):   # G-7: a drive's root, a share's root
        return NOT_A_ROOT
    if not path.startswith("\\\\") and parts[0].lower() == WINDOWS_SYSTEM:
        return NOT_THE_SYSTEM
    return None


def path_problem(path, system=None):
    """Why `path` is not a whole path of the system (None: Linux; WINDOWS: windows_path_problem), or None. Linux: it
    begins with /, its bytes UTF-8 strictly (path_bytes) with no zero byte and at most PATH_BYTES_MAX of them, written
    plainly; P4.3b (G-7): not the file system's root, nor in the kernel's own trees (KERNEL_TREES). Pure, on any
    system: the console and every endpoint judge a place alike."""
    if system == WINDOWS:
        return windows_path_problem(path)
    if not isinstance(path, str) or not path.startswith("/"):
        return "a path is a whole path of Linux (it begins with /)"
    raw = path_bytes(path)
    if raw is None:
        return PATH_TEXT
    if b"\0" in raw or len(raw) > PATH_BYTES_MAX:
        return "a path holds no zero byte and at most %d bytes" % PATH_BYTES_MAX
    parts = path.split("/")[1:]
    if path != "/" and (not all(parts) or any(p in (".", "..") for p in parts)):
        return "a path is written plainly: no empty part, no . or .., no / at its end"
    if path == "/":
        return NOT_A_ROOT
    if any(path == tree or path.startswith(tree + "/") for tree in KERNEL_TREES):
        return NOT_THE_KERNEL
    return None


def judge_places(doc, system=None):
    """(places, None) of a places document, each {"label", "path", "names_leave"}, in its order; or (None, why it is
    not of its form): {"v": 1, "places": [{"label": text, "path": a whole path, "names_leave": true or false}, ...]},
    no other key, at most PLACES_MAX places, no label and no path twice. Nothing of a document that is not of its form
    is used. P4.2: system WINDOWS: one form of the file, each path a whole path of Windows (windows_path_problem), two
    paths the same where they differ in case alone (the system's own names are so compared). P4.3 (ADR-0014 E-2): a
    place's names_leave says whether the names inside it may leave the machine; a place that does not say it (a file
    of the form before) is one whose names may not (NAMES_LEAVE_DEFAULT): the careful default. A pure function: the
    console of Raqib 2 and its endpoint judge a policy's places by it, on any system."""
    if not isinstance(doc, dict) or set(doc) != {"v", "places"}:
        return None, "it is an object of two keys, v and places"
    if doc["v"] != PLACES_VERSION or isinstance(doc["v"], bool):
        return None, "its v is %d" % PLACES_VERSION
    places = doc["places"]
    if not isinstance(places, list) or len(places) > PLACES_MAX:
        return None, "its places are a list of at most %d" % PLACES_MAX
    out, labels, paths = [], set(), set()
    for i, p in enumerate(places, start=1):
        if not isinstance(p, dict) or set(p) not in PLACE_KEYS:
            return None, "place %d: an object of two keys, label and path, and names_leave where it is said" % i
        leave = p.get(NAMES_LEAVE, NAMES_LEAVE_DEFAULT)
        if not isinstance(leave, bool):
            return None, "place %d: its names_leave is true or false" % i
        why = label_problem(p["label"]) or path_problem(p["path"], system)
        if why:
            return None, "place %d: %s" % (i, why)
        key = p["path"].lower() if system == WINDOWS else p["path"]
        if p["label"] in labels or key in paths:
            return None, "place %d: a label or a path named twice" % i
        labels.add(p["label"])
        paths.add(key)
        out.append({"label": p["label"], "path": p["path"], NAMES_LEAVE: leave})
    return out, None


def not_own(st, owner, what):
    """A-6: why a file or a folder is not the watch's user's own alone (another owns it, or another may write it), or
    None."""
    if st.st_uid != owner:
        return "%s is not the watch's user's own (its owner is user %d)" % (what, st.st_uid)
    if st.st_mode & 0o022:
        return "%s may be written by others than its owner (mode %04o)" % (what, stat.S_IMODE(st.st_mode))
    return None


def read_places(path, opener=None, owner=None):
    """(places, None, its identity) where the file is read and of its form; ([], None, None) where there is no
    file (nobody named a place); (None, why, identity) where it is there and cannot be read or is not of its form.
    The file is opened with no link followed, must be a regular file of at most PLACES_FILE_MAX bytes, UTF-8 JSON;
    A-6: it and its folder (not a link) are the watch's user's own (`owner`, default the effective user) and no
    other may write them, else nothing of it is used. An empty list names no place: to protect nothing.
    identity: (device, inode, size, mtime_ns), what tells a changed file."""
    opener = opener or os.open
    owner = os.geteuid() if owner is None and hasattr(os, "geteuid") else owner
    folder = os.path.dirname(path) or "."
    try:
        fst = os.lstat(folder)
    except OSError as exc:
        return None, "its folder cannot be read (%s)" % _why(exc), None
    if not stat.S_ISDIR(fst.st_mode):
        return None, "its folder is not a folder (a link is not followed)", None
    why = not_own(fst, owner, "its folder")
    if why:
        return None, why, None
    try:
        fd = opener(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
                    | getattr(os, "O_NONBLOCK", 0))
    except FileNotFoundError:
        return [], None, None
    except OSError as exc:
        return None, "it cannot be opened (%s)" % _why(exc), None
    try:
        st = os.fstat(fd)
        ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        if not stat.S_ISREG(st.st_mode):
            return None, "it is not a regular file", ident
        why = not_own(st, owner, "it")
        if why:
            return None, why, ident
        if st.st_size > PLACES_FILE_MAX:
            return None, "it holds more than %d bytes" % PLACES_FILE_MAX, ident
        data = b""
        while len(data) <= PLACES_FILE_MAX:
            got = os.read(fd, PLACES_FILE_MAX + 1 - len(data))
            if not got:
                break
            data += got
    except OSError as exc:
        return None, "it cannot be read (%s)" % _why(exc), None
    finally:
        os.close(fd)
    if len(data) > PLACES_FILE_MAX:
        return None, "it holds more than %d bytes" % PLACES_FILE_MAX, ident
    try:
        doc = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None, "it is not JSON in UTF-8", ident
    places, why = judge_places(doc)
    return places, why, ident


WATCH_HOME = ("it holds the watch's own home, or lies in it: the watch's own files would be its reaches (ADR-0014"
              " G-7)")


def at_home(path, home, windows=False):
    """P4.3b (G-7): whether a place's path holds the watch's own home, or lies in it - by their names as the system
    compares them (on Windows each made plain, its case set aside), no link followed."""
    if windows:
        a = path.replace("/", "\\").rstrip("\\").lower() + "\\"
        b = home.replace("/", "\\").rstrip("\\").lower() + "\\"
    else:
        a, b = path.rstrip("/") + "/", home.rstrip("/") + "/"
    return a.startswith(b) or b.startswith(a)


def at_home_resolved(path, home, windows=False, resolve=None):
    """P4.4b (ADR-0014 I-10): at_home by the names as given, or by what each resolves to - links followed, and on
    Windows a short name made long, by the system's own os.path.realpath - for this comparison alone: nothing is
    opened or marked by it. A name that cannot be resolved is compared as given."""
    if at_home(path, home, windows):
        return True
    resolve = os.path.realpath if resolve is None else resolve
    try:
        return at_home(resolve(path), resolve(home), windows)
    except (OSError, ValueError):
        return False


PLACES_WORD, REFUSING_WORD, HELD_WORD = "places ", "refusing ", "held "   # the first word of a line to the helper


def places_line(places, refused=()):
    """(the line handed to the helper, the places it holds, [(label, why) of those left out]): `places ` and the
    JSON list, at most PLACES_BYTES_MAX bytes; a place that would pass it is left out, said by its label. P13.4: where
    a place's label is among `refused` (the switch: Feed.refusing) the word is `refusing ` and that place says so."""
    kept, left = [], []
    word = REFUSING_WORD if any(p["label"] in refused for p in places) else PLACES_WORD
    size = len(word) + len(b"[]\n")
    for p in (dict({"label": p["label"], "path": p["path"]}, **({"refused": True} if p["label"] in refused else {}))
              for p in places):   # P4.3: the helper is given no more
        cost = len(json.dumps(p, ensure_ascii=True, sort_keys=True)) + 2
        if size + cost > PLACES_BYTES_MAX:
            left.append((p["label"], PAST_BYTES))
            continue
        kept.append(p)
        size += cost
    return "%s%s\n" % (word, json.dumps(kept, ensure_ascii=True, sort_keys=True)), kept, left


def read_places_line(first):
    """(the places of the helper's first line, None), one set to be refused with "refused": True; or (None, why)."""
    word = next((w for w in (PLACES_WORD, REFUSING_WORD) if first.startswith(w)), None)
    if word is None or len(first) > PLACES_BYTES_MAX or not first.endswith("\n"):
        return None, PREFIX + "the helper's first line was not its places"
    try:
        places = json.loads(first[len(word):])
    except (ValueError, RecursionError):
        places = None
    refused = set()
    if word == REFUSING_WORD and isinstance(places, list):   # P13.4: the switch's word, never the places file's
        for i, p in enumerate(places):
            if isinstance(p, dict) and p.get("refused") is True:
                refused.add(i)
                places[i] = {k: v for k, v in p.items() if k != "refused"}
    got, bad = judge_places({"v": PLACES_VERSION, "places": places})
    if bad:
        return None, PREFIX + "the helper's places are not of their form (%s)" % bad
    return [dict(p, refused=True) if i in refused else p for i, p in enumerate(got)], None


# --- the file systems: /proc/self/mountinfo (read, not measured beyond this machine) --------------------------------
def device(major, minor):
    """The device number of major:minor, as os.makedev gives it where the system has it (A-1: no name of one system
    alone is read at the module's top); else glibc's own encoding, the one stat gives on Linux."""
    makedev = getattr(os, "makedev", None)
    if makedev is not None:
        return makedev(major, minor)
    return ((major & 0xFFF) << 8) | (minor & 0xFF) | ((minor & ~0xFF) << 12) | ((major & ~0xFFF) << 32)


def mount_types(text):
    """{device number: file system type} of /proc/self/mountinfo's text: field 3 is major:minor, the type the first
    field after the lone "-". A line not of that shape is passed over."""
    out = {}
    for line in text.splitlines():
        fields = line.split(" ")
        if "-" not in fields[6:]:
            continue
        at = fields.index("-", 6)
        try:
            major, minor = (int(x) for x in fields[2].split(":"))
            kind = fields[at + 1]
        except (ValueError, IndexError):
            continue
        out.setdefault(device(major, minor), kind)
    return out


def gives_none(kind):
    return kind in GIVES_NONE or kind == "fuse" or kind.startswith("fuse.") or kind.startswith("fuseblk")


# --- the messages of the kernel ----------------------------------------------------------------------------------
def parse(data, own=()):
    """Every event of one read, in order: ("event", mask, fd, pid, infos) - infos [(type, fsid, handle_type, handle,
    name)] - or ("unread", why, fd): fd is the event's descriptor where the event's own header was read as the
    kernel's (its version 3, its metadata 24 bytes, its length within the read), else None; one that is one of
    `own` (the helper's own descriptors, and 0, 1 and 2) is never given to be closed. A header it does not believe
    is ("bad", why, None), and nothing after it is read: the descriptors the rest of that read holds cannot be
    found (A-5: the reading ends there). Every length is checked before it is believed; nothing is guessed; it
    never raises on bytes."""
    out, at, n = [], 0, len(data)
    while at < n:
        if n - at < METADATA.size:
            out.append(("bad", "a read's tail shorter than an event's header", None))
            break
        length, vers, _, mlen, mask, fd, pid = METADATA.unpack_from(data, at)
        if vers != METADATA_VERSION or mlen != METADATA.size or length < mlen or at + length > n:
            out.append(("bad", "an event whose header is not of version 3 or whose length is not in its read", None))
            break
        if fd >= 0 and fd in own:
            out.append(("unread", "an event whose descriptor is one of the helper's own", None))
            at += length
            continue
        extra, infos, bad = data[at + mlen:at + length], [], None
        i = 0
        while i < len(extra):
            if len(extra) - i < INFO.size:
                bad = "an information record shorter than its header"
                break
            kind, _, ilen = INFO.unpack_from(extra, i)
            if ilen < INFO.size or i + ilen > len(extra):
                bad = "an information record whose length is not in its event"
                break
            body = extra[i + INFO.size:i + ilen]
            i += ilen
            if kind not in (INFO_FID, INFO_DFID_NAME, INFO_DFID):
                continue   # another kind (a pidfd, an error, a range): not read, and not needed
            if len(body) < 8 + HANDLE.size:
                bad = "a handle shorter than its header"
                break
            hbytes, htype = HANDLE.unpack_from(body, 8)
            if hbytes > HANDLE_MAX or 8 + HANDLE.size + hbytes > len(body):
                bad = "a handle whose length is not in its record"
                break
            handle = body[8 + HANDLE.size:8 + HANDLE.size + hbytes]
            name = None
            if kind == INFO_DFID_NAME:
                rest = body[8 + HANDLE.size + hbytes:]
                if b"\0" not in rest:
                    bad = "a name with no zero byte at its end"
                    break
                name = rest[:rest.index(b"\0")]
            infos.append((kind, body[:8], htype, handle, name))
        at += length
        if bad:
            out.append(("unread", bad, fd if fd >= 0 else None))
        else:
            out.append(("event", mask, fd, pid, infos))
    return out


def fsid_bytes(f_fsid):
    """The fsid an event carries (two s32, val[0] then val[1]) of fstatvfs's f_fsid (val[0] | val[1] << 32:
    measured on this task's machine)."""
    return struct.pack("=II", f_fsid & 0xFFFFFFFF, (f_fsid >> 32) & 0xFFFFFFFF)


def done_of(mask):
    """What was done, as the event's mask says it, each word once, in DONE's order (C-9: one vocabulary)."""
    out = []
    for bit, word in DONE:
        if mask & bit and word not in out:
            out.append(word)
    return out


# --- the system, as a test replaces it --------------------------------------------------------------------------
class Kernel:
    """The real system: the C library's fanotify_init, fanotify_mark and name_to_handle_at through ctypes (with
    errno), found among the program's own symbols, and the reads of os. A test gives its own with the same
    methods."""

    def __init__(self):
        import ctypes
        self.ctypes = ctypes
        # the program's own symbols (dlopen of the program itself): no file is named or searched; the C library the
        # interpreter is linked to gives the three calls (measured on this task's machine)
        libc = ctypes.CDLL(None, use_errno=True)
        self._init = libc.fanotify_init
        self._init.argtypes, self._init.restype = [ctypes.c_uint, ctypes.c_uint], ctypes.c_int
        self._mark = libc.fanotify_mark
        self._mark.argtypes = [ctypes.c_int, ctypes.c_uint, ctypes.c_uint64, ctypes.c_int, ctypes.c_char_p]
        self._mark.restype = ctypes.c_int
        self._n2h = libc.name_to_handle_at
        self._n2h.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int),
                              ctypes.c_int]
        self._n2h.restype = ctypes.c_int

    def _fail(self):
        code = self.ctypes.get_errno()
        raise OSError(code, os.strerror(code))

    def init(self, flags, event_flags):
        if flags & CLASS_BITS:
            raise ValueError("a class but telling is never asked (D-1): flags 0x%x" % flags)
        fd = self._init(flags, event_flags)
        if fd < 0:
            self._fail()
        return fd

    def mark(self, group, flags, mask, fd, path=None):
        if mask & PERMISSION:
            raise ValueError("a permission event is never asked (D-1)")
        if flags & MARK_REFUSED_BITS:
            raise ValueError("a mark of a mount or of a whole file system is never set (decision 3): 0x%x" % flags)
        if self._mark(group, flags, mask, fd, path) != 0:
            self._fail()

    def handle(self, fd):
        buf = self.ctypes.create_string_buffer(HANDLE.size + HANDLE_MAX)
        HANDLE.pack_into(buf, 0, HANDLE_MAX, 0)
        mount = self.ctypes.c_int()
        if self._n2h(fd, b"", buf, self.ctypes.byref(mount), AT_EMPTY_PATH) != 0:
            self._fail()
        hbytes, htype = HANDLE.unpack_from(buf, 0)
        if hbytes > HANDLE_MAX:
            raise OSError(errno.EOVERFLOW, "a handle longer than its bound")
        return htype, buf.raw[HANDLE.size:HANDLE.size + hbytes]

    def open(self, name, flags, dir_fd=None):
        return os.open(name, flags, dir_fd=dir_fd)

    # A-1: each read of os at its call, never at the module's top (os.fstatvfs is one system's alone)
    @staticmethod
    def close(fd):
        os.close(fd)

    @staticmethod
    def read(fd, size):
        return os.read(fd, size)

    @staticmethod
    def fstat(fd):
        return os.fstat(fd)

    @staticmethod
    def fstatvfs(fd):
        return os.fstatvfs(fd)

    @staticmethod
    def lstat(path):
        return os.lstat(path)

    @staticmethod
    def names(fd):
        """The names of a folder's entries that are folders, a link never taken for one: [(name, is folder)]."""
        with os.scandir(fd) as it:
            return [(e.name, e.is_dir(follow_symlinks=False)) for e in it]

    @staticmethod
    def descriptors():
        """(the descriptors this process holds now, the most it may hold): A-5's reading of what is free."""
        held = len(os.listdir("/proc/self/fd")) - 1   # the listing's own descriptor is among them
        return held, os.sysconf("SC_OPEN_MAX")

    @staticmethod
    def raise_limit():
        """A-5: the soft limit of descriptors raised to the hard one where that is allowed: the words of what was
        done, or why not (a system with no `resource` module says so)."""
        try:
            import resource
        except ImportError:
            return "the limit of descriptors is left as it is: this system has no resource module"
        try:
            soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
            if hard == resource.RLIM_INFINITY or soft == hard:
                return "the limit of descriptors is %s, its hard limit %s: left as it is" % (soft, hard)
            resource.setrlimit(resource.RLIMIT_NOFILE, (hard, hard))
            return "the limit of descriptors raised from %d to its hard limit %d" % (soft, hard)
        except (OSError, ValueError) as exc:
            return "the limit of descriptors is left as it is (%s)" % _why(exc)

    @staticmethod
    def readlink_fd(fd):
        return os.readlink("/proc/self/fd/%d" % fd)

    @staticmethod
    def program(pid):
        """P4.3b (G-3): the path of the program process `pid` runs, read from /proc at the reach's reading; raises
        OSError where it is not read (the process gone, or not the helper's to read)."""
        return os.readlink("/proc/%d/exe" % pid)

    @staticmethod
    def mountinfo():
        with open("/proc/self/mountinfo", "rb") as f:
            return f.read(MOUNTINFO_MAX + 1).decode("utf-8", "surrogateescape")

    @staticmethod
    def ready(fds, timeout):
        return select.select(fds, [], [], timeout)[0]

    @staticmethod
    def wall():
        return time.time()

    @staticmethod
    def boot():
        return time.clock_gettime(time.CLOCK_BOOTTIME)

    @staticmethod
    def pid():
        return os.getpid()

    @staticmethod
    def mono():
        return time.monotonic()


DIR_FLAGS = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0) | \
    getattr(os, "O_NONBLOCK", 0)
ANY_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)
# P13.4 (ADR-0027 decision 7): a handle that names a file and does not open it: no event comes of it (measured)
LOOK_FLAGS = getattr(os, "O_PATH", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)


class NotPlace(Exception):
    """Why a place, or a folder of it, is not marked: its words. soft: it is not there, or is a link (a folder
    made inside a place that is gone again before its mark is nothing of the place)."""

    def __init__(self, text, soft=False):
        super().__init__(text)
        self.soft = soft


def opened(kernel, path, last_flags=ANY_FLAGS):
    """A descriptor of the folder or regular file at `path`, opened from / one part at a time with no link
    followed (O_NOFOLLOW at each part, the parts folders); raises NotPlace with why. The caller closes it. P13.4:
    last_flags: how the last part is opened (DIR_FLAGS: a folder or nothing; LOOK_FLAGS: named, not opened)."""
    parts = [p for p in path.split("/") if p]
    fd = kernel.open("/", DIR_FLAGS)
    try:
        for i, part in enumerate(parts):
            last = i == len(parts) - 1
            try:
                nxt = kernel.open(part, last_flags if last else DIR_FLAGS, dir_fd=fd)
            except OSError as exc:
                if exc.errno == errno.ENOENT:
                    raise NotPlace(NOT_THERE % _why(exc), soft=True)
                if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                    raise NotPlace(A_LINK % _why(exc), soft=True)
                raise NotPlace(NOT_THERE % _why(exc))
            kernel.close(fd)
            fd = nxt
        mode = kernel.fstat(fd).st_mode
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise NotPlace(NOT_A_PLACE)
        out, fd = fd, None
        return out
    finally:
        if fd is not None:
            kernel.close(fd)


class Watcher:
    """The helper's core: the two groups, the places and their marks, the reaches held. start() returns None or why
    the kernel refused (beginning with PREFIX) and raises nothing; set_places() marks the places; the thread
    (run()) reads both groups; take_all() gives the reaches, the places' states and the counts; stop() closes.

    The lock (reentrant) is held while a read's events are taken, and for each change of the tables; a walk of a
    place's folders holds it only to put each folder in the tables (A-7: a place past a bound, tried again at a
    bounded rate, never costs the reading the lock for the whole of its walk)."""

    def __init__(self, kernel=None, thread=None, folders_max=FOLDERS_MAX, reaches_max=REACHES_MAX, refuser=None):
        self.kernel = kernel
        self.refuser = refuser      # P13.4: the hand on the asking listener (Refuser); None: no place is refused
        self.no_place = self.held_unread = self.held_past = 0
        self._thread_class = thread or threading.Thread
        self.folders_max, self.reaches_max = folders_max, reaches_max
        self.lock = threading.RLock()
        self.reads = self.names = None
        self.places = []            # [{"label", "path", "state", "why", "since", "file", "folders", "retry_at"}]
        self.by_ino = {}            # (device, inode) -> entry of a marked folder or file
        self.by_handle = {}         # (fsid, handle type, handle) -> the same entry
        self.reaches = []
        self.counts = {"own": 0, "outside": 0, "marks_left": 0, "events": {"reads": 0, "names": 0}, "overflow": 0,
                       "closed": 0, "held_back": 0}
        self.unread, self.unread_other, self.beyond, self.not_seen, self.said = {}, 0, {}, {}, []
        self.since = self.last = None
        self.ended = None
        self._stopping = self._halted = False
        self._thread = None
        self.moved_out = {}         # path -> (device, inode) of a folder renamed out of a place since the last ask
        self.away = {}              # P13.5 (A-4): handle -> (device, inode) of what left a refused place with its marks

    # the groups ----------------------------------------------------------------------------------------------
    def start(self):
        try:
            self.kernel = self.kernel or Kernel()
            self.reads = self.kernel.init(READS_INIT, EVENT_FLAGS)
            self.names = self.kernel.init(NAMES_INIT, EVENT_FLAGS)
        except Exception as exc:
            self._close_groups()
            more = ""
            if isinstance(exc, OSError) and exc.errno in (errno.EPERM, errno.EACCES):
                more = "; fanotify is the root's here (the service runs as root), and no right is asked"
            return PREFIX + "fanotify_init was refused (%s)%s" % (_why(exc) if isinstance(exc, OSError) else
                                                                  _flat(exc), more)
        try:   # A-5: the helper may hold as many descriptors as it is allowed
            self.said.append(words(self.kernel.raise_limit()))
        except Exception as exc:
            self.said.append("the limit of descriptors is left as it is (%s)" % words(_flat(exc)))
        self.since = stamp(self.kernel.wall())
        return None

    def _close_groups(self):
        for name in ("reads", "names"):
            fd = getattr(self, name)
            setattr(self, name, None)
            if fd is not None:
                try:
                    self.kernel.close(fd)
                except OSError:
                    pass

    def own(self):
        return {0, 1, 2} | {fd for fd in (self.reads, self.names) if fd is not None}

    # the places ----------------------------------------------------------------------------------------------
    def set_places(self, places):
        with self.lock:
            now = stamp(self.kernel.wall())
            self.places = [{"label": p["label"], "path": p["path"], "state": NOT_PROTECTED, "why": "not marked yet",
                            "since": now, "file": False, "folders": 0, "retry_at": None,
                            "refused": self.refuser is not None and p.get("refused") is True} for p in places]
        for place in list(self.places):
            self._mark_place(place)

    def retry(self):
        """At each ask (A-3, A-7): each watched place's path opened again and held to the folder or file marked for
        it - where they differ it is marked again, where it is not there it is NOT protected; each place NOT
        protected tried again, one that failed in its walk (a bound, a refused mark) only once RETRY_SECONDS have
        passed since."""
        now = self.kernel.mono()
        for place in list(self.places):
            if place["state"] == WATCHED:
                self._hold(place)
                if place["refused"] and self.refuser.retry(place["label"], now):   # P13.4: a mark of its was refused
                    for key in self._entries(place):
                        entry = self.by_ino.get(key)
                        if entry is not None:
                            self.refuser.mark(place["label"], entry)
            elif place.get("retry_at") is None or now >= place["retry_at"]:
                self._mark_place(place)

    def _top(self, place):
        with self.lock:
            return next((e for e in self.by_ino.values() if e["place"] is place and e["top"]), None)

    def _hold(self, place):
        """A-3: the place's path, opened again with no link followed, held to the folder or file marked for it."""
        top = self._top(place)
        try:   # P13.4 (decision 7): a refused place is held by a handle that opens nothing: no event of the helper's
            fd = opened(self.kernel, place["path"], LOOK_FLAGS if place["refused"] else ANY_FLAGS)
        except NotPlace as exc:
            self._unmark(place, "%s; %s" % (MOVED, exc) if exc.soft else str(exc))
            return
        try:
            st = self.kernel.fstat(fd)
            same = top is not None and (st.st_dev, st.st_ino) == top["ino"]
        except OSError:
            same = False
        finally:
            self.kernel.close(fd)
        if not same:
            self._mark_place(place)

    def _types_now(self):
        try:
            text = self.kernel.mountinfo()
        except OSError as exc:
            return None, _why(exc)
        if len(text) > MOUNTINFO_MAX:
            return None, "/proc/self/mountinfo holds more than %d bytes" % MOUNTINFO_MAX
        return mount_types(text), None

    def _entries(self, place):
        with self.lock:
            return [k for k, e in self.by_ino.items() if e["place"] is place]

    def _folders(self):
        return sum(p["folders"] for p in self.places)

    def _drop(self, entry, remove, left=True, removed=False):
        """An entry let go: out of both tables; where `remove`, its marks removed through its path, opened again
        with no link followed and found to be the same folder or file; where that cannot be done and `left`, its
        marks are counted as left with the kernel (`marks_left`). removed (P13.5, A-4): it is there no more, and the
        asking listener is told so: its identity may be given to another file; any other is moved out."""
        with self.lock:
            if self.by_ino.get(entry["ino"]) is entry:
                self.by_ino.pop(entry["ino"], None)
                self.by_handle.pop(entry["handle"], None)
                if entry["folder"]:
                    entry["place"]["folders"] -= 1
        if entry["place"]["refused"]:
            if removed:
                self.refuser.removed(entry["place"]["label"], entry)
            else:
                self.refuser.unmark(entry["place"]["label"], entry, by_path=remove)
        if not remove:
            self._went(entry, removed)
            return
        try:
            fd = opened(self.kernel, entry["path"])
        except NotPlace:
            self._left(2 if left else 0)
            self._went(entry, removed)
            return
        try:
            st = self.kernel.fstat(fd)
            if (st.st_dev, st.st_ino) != entry["ino"]:
                self._left(2 if left else 0)
                self._went(entry, removed)
                return
            for group, mask in ((self.reads, READS_FOLDER if entry["folder"] else READS_FILE),
                                (self.names, NAMES_FOLDER if entry["folder"] else NAMES_FILE)):
                try:
                    self.kernel.mark(group, FAN_MARK_REMOVE | (FAN_MARK_ONLYDIR if entry["folder"] else 0), mask, fd,
                                     None)
                except OSError:
                    self._left(1 if left else 0)
        finally:
            self.kernel.close(fd)

    def _left(self, n):
        with self.lock:
            self.counts["marks_left"] += n

    def _went(self, entry, removed):
        """P13.5 (A-4): what left a refused place with its marks is known by its handle, so that its removal, told by
        those marks wherever it is then, lets the asking listener forget it."""
        with self.lock:
            if entry["place"]["refused"] and not removed and len(self.away) < OUT_FOLDERS_MAX:
                self.away[entry["handle"]] = entry["ino"]

    def _state(self, place, state, why, costly=False):
        """A place's state; its `since` moves only where the state or its why changes. costly: it failed in its walk,
        and is tried again only after RETRY_SECONDS (A-7)."""
        with self.lock:
            if (place["state"], place["why"]) != (state, why):
                place.update(state=state, why=why, since=stamp(self.kernel.wall()))
            place["retry_at"] = self.kernel.mono() + RETRY_SECONDS if costly else None

    def _unmark(self, place, why, left=True, costly=False, removed=None):
        self._state(place, NOT_PROTECTED, why, costly)   # first: no reach of it is told from here on
        for key in self._entries(place):
            entry = self.by_ino.get(key)
            if entry is not None:
                self._drop(entry, remove=True, left=left, removed=entry is removed)
        if place["refused"]:
            self.refuser.forget(place["label"])
        with self.lock:
            place["folders"] = 0

    def _inside(self, place):
        """The label of another place this one lies inside, or holds (one folder is one place's), or None."""
        mine = place["path"].rstrip("/") + "/"
        for other in self.places:
            if other is place:
                return None
            theirs = other["path"].rstrip("/") + "/"
            if mine.startswith(theirs) or theirs.startswith(mine):
                return other["label"]
        return None

    def _mark_place(self, place):
        self._state(place, NOT_PROTECTED, place["why"] if place["state"] != WATCHED else "being marked again")
        for key in self._entries(place):   # a place marked again starts clean
            entry = self.by_ino.get(key)
            if entry is not None:
                self._drop(entry, remove=True)
        if place["refused"]:
            self.refuser.forget(place["label"])
        with self.lock:
            place["folders"] = 0
        other = self._inside(place)
        if other is not None:
            self._state(place, NOT_PROTECTED, OVERLAP % words(other, LABEL_MAX))
            return
        types, why = self._types_now()
        try:
            if types is None:
                raise NotPlace(TYPE_UNKNOWN % why)
            fd = opened(self.kernel, place["path"])
        except NotPlace as exc:
            self._state(place, NOT_PROTECTED, str(exc))
            return
        try:
            place["file"] = not stat.S_ISDIR(self.kernel.fstat(fd).st_mode)
        except OSError as exc:
            self.kernel.close(fd)
            self._state(place, NOT_PROTECTED, UNREADABLE % _why(exc))
            return
        try:
            self._mark_tree(place, fd, place["path"], types, 0, top=True)   # it closes fd
        except NotPlace as exc:
            self._unmark(place, str(exc), costly=True)
            return
        self._state(place, WATCHED, None)

    def _mark_one(self, place, fd, path, types, top):
        st = self.kernel.fstat(fd)
        folder = stat.S_ISDIR(st.st_mode)
        kind = types.get(st.st_dev)
        if kind is None:
            raise NotPlace(TYPE_UNKNOWN % "its device is in no line of /proc/self/mountinfo")
        if gives_none(kind):
            raise NotPlace((NONE_GIVEN if top else MOUNT_INSIDE) % words(kind, 40))
        with self.lock:
            if folder and (st.st_dev, st.st_ino) not in self.by_ino and self._folders() >= self.folders_max:
                raise NotPlace(PAST_FOLDERS)
        try:
            handle = self.kernel.handle(fd)
            fsid = fsid_bytes(self.kernel.fstatvfs(fd).f_fsid)
        except OSError as exc:
            raise NotPlace(MARK_REFUSED % ("name_to_handle_at", _why(exc)))
        entry = {"place": place, "path": path, "folder": folder, "ino": (st.st_dev, st.st_ino),
                 "handle": (fsid, handle[0], handle[1]), "top": top}
        with self.lock:   # in the tables before its marks are set: nothing it tells finds it missing
            old = self.by_ino.get(entry["ino"])
            if old is not None:
                self.by_handle.pop(old["handle"], None)
                if old["folder"]:
                    old["place"]["folders"] -= 1
            self.by_ino[entry["ino"]] = entry
            self.by_handle[entry["handle"]] = entry
            self.away.pop(entry["handle"], None)
            place["folders"] += 1 if folder else 0
        for group, mask, word in ((self.reads, READS_FOLDER if folder else READS_FILE, "the reads' mark"),
                                  (self.names, NAMES_FOLDER if folder else NAMES_FILE, "the names' mark")):
            try:
                self.kernel.mark(group, FAN_MARK_ADD | (FAN_MARK_ONLYDIR if folder else 0), mask, fd, None)
            except OSError as exc:
                raise NotPlace(MARK_REFUSED % (word, _why(exc)))
        if place["refused"]:   # P13.4 (ADR-0027 decision 1): the asking listener's own mark of it, set by that listener
            self.refuser.mark(place["label"], entry)
        return folder

    def _mark_tree(self, place, fd, path, types, depth, top=False):
        """Marks the folder or file `fd` names and, for a folder, every folder below it (a descriptor each, from its
        parent's, no link followed); closes fd. Raises NotPlace."""
        try:
            if depth > DEPTH_MAX:
                raise NotPlace(PAST_DEPTH)
            if not self._mark_one(place, fd, path, types, top):
                return
            try:
                names = self.kernel.names(fd)
            except OSError as exc:
                raise NotPlace(UNREADABLE % _why(exc))
            for name, folder in names:
                if not folder:
                    continue
                try:
                    child = self.kernel.open(name, DIR_FLAGS, dir_fd=fd)
                except OSError as exc:
                    if exc.errno in (errno.ENOENT, errno.ELOOP, errno.ENOTDIR):
                        continue   # gone, or a link, since it was listed: no folder of the place
                    raise NotPlace(UNREADABLE % _why(exc))
                self._mark_tree(place, child, path.rstrip("/") + "/" + name, types, depth + 1)
        finally:
            self.kernel.close(fd)

    def _made(self, entry, name):
        """A-3: a folder made inside a marked folder, or renamed into it, marked with what is inside it - opened from
        its parent, which is opened by its path with no link followed and held to the marked folder that told of it
        by its identity (device and inode, read from the descriptor). Where the path no longer leads to that folder
        (a folder above the place renamed) the place is NOT protected until its path is held again; a place that
        then passes a bound, or whose mark is refused, is NOT protected, its marks removed."""
        place = entry["place"]
        if place["state"] != WATCHED:
            return
        path = entry["path"].rstrip("/") + "/" + name
        self.moved_out.pop(path, None)
        types, why = self._types_now()
        try:
            if types is None:
                raise NotPlace(TYPE_UNKNOWN % why)
            parent = opened(self.kernel, entry["path"])
        except NotPlace as exc:
            self._unmark(place, "%s; %s" % (MOVED, exc) if exc.soft else str(exc))
            return
        child = None
        try:
            st = self.kernel.fstat(parent)
            if (st.st_dev, st.st_ino) != entry["ino"]:
                self._unmark(place, MOVED)
                return
            try:
                child = self.kernel.open(name, DIR_FLAGS, dir_fd=parent)
            except OSError as exc:
                if exc.errno in (errno.ENOENT, errno.ELOOP, errno.ENOTDIR):
                    return   # gone again, a link or no folder before its mark: nothing of the place is there
                self._unmark(place, UNREADABLE % _why(exc), costly=True)
                return
        finally:
            self.kernel.close(parent)
        depth = path.count("/") - place["path"].rstrip("/").count("/")
        try:
            self._mark_tree(place, child, path, types, depth)   # it closes child
        except NotPlace as exc:
            self._unmark(place, str(exc), costly=True)

    def _gone(self, entry, name, removed):
        """A folder removed, or renamed out of a marked folder: it and what was marked below it are let go. Removed,
        its marks went with it; renamed, they stay with the kernel unless it is renamed into a place again before
        the next ask (then it is marked again there): counted as left at that ask (`marks_left`)."""
        path = entry["path"].rstrip("/") + "/" + name
        with self.lock:
            for key in [k for k, e in self.by_ino.items() if e["path"] == path or e["path"].startswith(path + "/")]:
                e = self.by_ino[key]
                if not e["top"]:
                    self._drop(e, remove=False, removed=removed)
                    if not removed:
                        self.moved_out[e["path"]] = e["ino"]

    # the thread ----------------------------------------------------------------------------------------------
    def run_thread(self):
        self._thread = self._thread_class(target=self.run, name="raqib-protected", daemon=True)
        self._thread.start()

    def run(self):
        try:
            while not self._stopping and not self._halted:
                self.once(POLL_SECONDS)
        except BaseException as exc:
            with self.lock:
                if not self._stopping and self.ended is None:
                    self.ended = "the helper's thread ended (%s): from then on nothing is told" % _flat(exc)

    def once(self, timeout):
        """One wait for either group (at most `timeout`); the reads' group is read before the names' group, so a read
        queued before a renaming or a removal is told while its place is still marked."""
        fds = [fd for fd in (self.reads, self.names) if fd is not None]
        ready = self.kernel.ready(fds, timeout)
        if self.reads in ready:
            with self.lock:
                self._drain()
        if self.names in ready and not self._halted:
            data = self._read(self.names, READ_BYTES)
            if data:
                self.take(data, False)

    def _read(self, fd, size):
        try:
            return self.kernel.read(fd, size)
        except (BlockingIOError, InterruptedError):
            return b""

    def _room(self):
        """A-5: the bytes of the reads' group the helper may read now - one event a descriptor at least, so no more
        events than it may still hold descriptors for, RESERVE kept for its own walks - or 0, the reading held back
        (the kernel keeps the events queued)."""
        held, most = self.kernel.descriptors()
        free = most - held - RESERVE
        if free < 1:
            self.counts["held_back"] += 1
            return 0
        return min(READ_BYTES, free * METADATA.size)

    def _drain(self, most=DRAIN_MOST):
        """The reads' group read until it holds nothing (at most `most` reads), under the lock, each read sized to the
        descriptors free."""
        for _ in range(most):
            if self.reads is None or self._halted:
                return
            size = self._room()
            if not size:
                return
            data = self._read(self.reads, size)
            if not data:
                return
            self._take(data, True)

    def _count_unread(self, why):
        if why in self.unread or len(self.unread) < UNREAD_MAX:
            self.unread[why] = self.unread.get(why, 0) + 1
        else:
            self.unread_other += 1   # A-4: the kinds past the bound, one count

    def take(self, data, reads):
        """Every event of one read of a group, under the lock; every descriptor closed. Raises nothing."""
        with self.lock:
            self._take(data, reads)

    def _take(self, data, reads):
        wall, boot = self.kernel.wall(), self.kernel.boot()
        self.last = stamp(wall)
        try:
            items = parse(data, self.own())
        except Exception as exc:
            self._count_unread("not read: %s" % type(exc).__name__)
            return
        me = self.kernel.pid()
        for item in items:
            fd = item[2]
            try:
                if item[0] == "bad":   # A-5: a header not believed ends the reading; the helper's end closes the rest
                    self._count_unread(item[1])
                    self._halted = True
                    if self.ended is None:
                        self.ended = HEADER_ENDED % item[1]
                    continue
                if item[0] == "unread":
                    self._count_unread(item[1])
                    continue
                _, mask, fd, pid, infos = item
                self.counts["events"]["reads" if reads else "names"] += 1
                if mask & FAN_Q_OVERFLOW:
                    self.counts["overflow"] += 1
                    continue
                if pid == me:
                    self.counts["own"] += 1
                    continue
                if reads:
                    self._on_read(mask, fd, pid, wall, boot)
                else:
                    if mask & (FAN_DELETE | FAN_MOVED_FROM | FAN_DELETE_SELF | FAN_MOVE_SELF):
                        self._drain()   # what was read before this change is told while the place is marked
                    self._on_name(mask, pid, infos, wall, boot)
            except Exception as exc:
                self._count_unread("not read: %s" % type(exc).__name__)
            finally:
                if fd is not None and fd >= 0:
                    try:
                        self.kernel.close(fd)
                        self.counts["closed"] += 1
                    except OSError:
                        self._count_unread("a descriptor that could not be closed")

    def count_beyond(self, label, n=1):
        with self.lock:
            self.beyond[label] = self.beyond.get(label, 0) + n

    def _program(self, pid, place):
        """P4.3b (G-3): whether the program of the process that reached lies inside the place (PROGRAM_INSIDE), outside
        it, or is not known (the process gone before it was read): its path read from the system, never kept."""
        reader = getattr(self.kernel, "program", None)
        try:
            exe = reader(pid) if reader is not None else None
        except (OSError, ValueError):
            exe = None
        return self._where(exe, place)

    @staticmethod
    def _where(exe, place):
        if not isinstance(exe, str) or not exe.startswith("/"):
            return PROGRAM_UNKNOWN
        if exe.endswith(DELETED):
            exe = exe[:-len(DELETED)]
        top = place["path"].rstrip("/")
        return PROGRAM_INSIDE if exe == top or exe.startswith(top + "/") else PROGRAM_OUTSIDE

    def _reach(self, entry, path, kind, done, pid, wall, boot):
        label = entry["place"]["label"]
        if entry["place"]["state"] != WATCHED:
            self.counts["outside"] += 1
            return
        if len(self.reaches) >= self.reaches_max:
            self.beyond[label] = self.beyond.get(label, 0) + 1
            return
        self.reaches.append({"at": stamp(wall), "boot": round(boot, 3), "pid": pid, "label": label,
                             "path": path, "kind": kind, "done": done, "program": self._program(pid, entry["place"])})

    def _refused(self, told):
        """P13.4 (ADR-0027 decision 6): a refusal the asking listener told, a line as a reach is, held to its place by
        the file's own identity or its folder's; where neither is of a place, counted (`no_place`) and said."""
        entry = self.by_ino.get(tuple(told["ino"] or ()))
        if entry is None or not entry["top"]:
            entry = self.by_ino.get(tuple(told["parent"] or ()))
        if entry is None or told["path"] is None:
            self.no_place += 1
            return
        label = entry["place"]["label"]
        if len(self.reaches) >= self.reaches_max:
            self.beyond[label] = self.beyond.get(label, 0) + 1
            return
        self.reaches.append({"at": told["at"], "boot": told["boot"], "pid": told["pid"], "label": label,
                             "path": told["path"], "kind": "file", "done": [OPENING_REFUSED],
                             "program": self._where(told["program"], entry["place"]), "refused": told["by"]})

    def _may_be_of(self, dev):
        """A-8: the labels of the watched places with a folder on device `dev`: what a reach the helper cannot hold
        to a place may be of."""
        return sorted({e["place"]["label"] for e in self.by_ino.values()
                       if e["ino"][0] == dev and e["place"]["state"] == WATCHED})

    def _on_read(self, mask, fd, pid, wall, boot):
        if fd is None or fd < 0:
            self._count_unread("a read with no descriptor")
            return
        st = self.kernel.fstat(fd)
        path = self.kernel.readlink_fd(fd)
        folder = stat.S_ISDIR(st.st_mode)
        if not folder and st.st_nlink == 0 and path.endswith(DELETED):
            path = path[:-len(DELETED)]
        entry = self.by_ino.get((st.st_dev, st.st_ino))
        if entry is None or (not folder and not entry["top"]):
            parent = None
            if not folder and path.startswith("/"):
                try:
                    pst = self.kernel.lstat(os.path.dirname(path) or "/")
                    parent = self.by_ino.get((pst.st_dev, pst.st_ino))
                except OSError:
                    parent = None
            if parent is None or not parent["folder"]:
                labels = self._may_be_of(st.st_dev)
                if not labels:
                    self.counts["outside"] += 1   # of no watched place's file system: never of a place
                for label in labels:   # A-8: another view of the file system, or moved before it was read
                    self.not_seen[label] = self.not_seen.get(label, 0) + 1
                return
            entry = parent
        self._reach(entry, path, "folder" if folder else "file", done_of(mask & READS_FOLDER), pid, wall, boot)

    def _on_name(self, mask, pid, infos, wall, boot):
        by_name = [x for x in infos if x[0] == INFO_DFID_NAME]
        dirent = mask & (FAN_CREATE | FAN_DELETE | FAN_MOVED_FROM | FAN_MOVED_TO)
        folder = bool(mask & FAN_ONDIR)
        if dirent:
            if not by_name:
                self._count_unread("an event by name with no name")
                return
            _, fsid, htype, handle, raw = by_name[0]
            entry = self.by_handle.get((fsid, htype, handle))
            if entry is None or not entry["folder"]:
                self.counts["outside"] += 1
                return
            name = os.fsdecode(raw)
            if not name or "/" in name or name in (".", ".."):
                self._count_unread("an event by name whose name is not one part")
                return
            path = entry["path"].rstrip("/") + "/" + name
            self._reach(entry, path, "folder" if folder else "file", done_of(dirent), pid, wall, boot)
            if folder and mask & (FAN_DELETE | FAN_MOVED_FROM):
                self._gone(entry, name, removed=bool(mask & FAN_DELETE))
            if folder and mask & (FAN_CREATE | FAN_MOVED_TO):
                self._made(entry, name)
        selfish = mask & (FAN_DELETE_SELF | FAN_MOVE_SELF)
        if not selfish:
            return
        for kind, fsid, htype, handle, raw in infos:
            itself = kind != INFO_DFID_NAME or raw in (b".", b"")
            if itself and selfish & FAN_DELETE_SELF and (fsid, htype, handle) in self.away:   # P13.5 (A-4)
                self.refuser.let_go(self.away.pop((fsid, htype, handle)))
            entry = self.by_handle.get((fsid, htype, handle))
            if entry is None or not itself:
                continue
            if entry["top"]:   # the place's own folder or file: its marks are lost (decision 7)
                place = entry["place"]
                if place["state"] == WATCHED:
                    self._reach(entry, place["path"], "file" if place["file"] else "folder", done_of(selfish), pid,
                                wall, boot)
                    gone = "removed" if selfish & FAN_DELETE_SELF else "renamed"
                    self._unmark(place, LOST % gone, left=gone == "renamed",
                                 removed=entry if gone == "removed" else None)
            return
        if dirent == 0:
            self.counts["outside"] += 1

    # the face ------------------------------------------------------------------------------------------------
    def take_all(self):
        """(the reaches since the take before, the places' states, the counts): copies, under the lock."""
        with self.lock:
            live = set(self.by_ino)
            self.counts["marks_left"] += 2 * sum(1 for ino in self.moved_out.values() if ino not in live)
            self.moved_out = {}
            for told in self.refuser.take() if self.refuser is not None else ():
                self._refused(told)
            reaches, self.reaches = self.reaches, []
            return reaches, self.public_places(), self.public_counts()

    def public_places(self):
        """Each place as it is; P13.4: one set to be refused says too whether it is ("refusing": True, or why not)."""
        return [dict({"label": p["label"], "state": p["state"], "why": p["why"], "since": p["since"],
                      "folders": p["folders"], "file": p["file"]},
                     **({"refusing": self.refuser.state(p["label"]) if p["state"] == WATCHED else NOT_WATCHED}
                        if p.get("refused") else {})) for p in self.places]

    def public_counts(self):
        lost = None
        if self.counts["overflow"]:
            lost = ("the kernel's queue of a group overflowed %d time(s) (FAN_Q_OVERFLOW): what came while it was"
                    " full is gone, for every place" % self.counts["overflow"])
        unread = dict(self.unread)
        if self.unread_other:
            unread[UNREAD_OTHER] = self.unread_other
        more = {}
        if self.refuser is not None:
            asking = self.refuser.public()
            more["refusing"] = dict(asking, no_place=self.no_place, held_unread=self.held_unread,
                                    past=asking.get("past", 0) + self.held_past)
        return {**more, "since": self.since, "last": self.last, "events": dict(self.counts["events"]),
                "own": self.counts["own"], "outside": self.counts["outside"], "closed": self.counts["closed"],
                "marks_left": self.counts["marks_left"], "folders": self._folders(),
                "held_back": self.counts["held_back"], "not_seen": dict(self.not_seen),
                "lost": {"count": self.counts["overflow"], "why": lost}, "unread": unread,
                "beyond": dict(self.beyond), "ended": self.ended, "said": list(self.said)}

    def stop(self):
        self._stopping = True
        problems = [] if self.refuser is None else self.refuser.stop()   # first: nobody waits on it from here on
        if self._thread is not None:
            self._thread.join(procevents.JOIN_SECONDS)
            if self._thread.is_alive():
                problems.append("the helper's thread did not end within %g s" % procevents.JOIN_SECONDS)
        self._close_groups()
        return problems


# --- P13.4 (ADR-0027 decisions 1, 2, 3, 5 and 7): the listener that is asked, a process of its own -----------------
class AskingKernel(Kernel):
    """The system as the asking listener meets it. By number, and nothing else: a group whose events wait for an
    answer (ASK_INIT), and marks of opening alone on a folder's entries or a file (ASK_FOLDER, ASK_FILE) - never of
    reading, never of a mount, of a file system or of every mark at once."""

    def init(self, flags, event_flags):
        if flags != ASK_INIT:
            raise ValueError("the asking listener has one class of group and no other flag: flags 0x%x" % flags)
        fd = self._init(flags, event_flags)
        if fd < 0:
            self._fail()
        return fd

    def mark(self, group, flags, mask, fd, path=None):
        if mask not in (ASK_FOLDER, ASK_FILE):
            raise ValueError("opening alone is asked for (ADR-0027 decision 5): mask 0x%x" % mask)
        if flags & ~ASK_MARKS:
            raise ValueError("a mark of a folder or of a file alone is set (ADR-0027 decision 1): 0x%x" % flags)
        if self._mark(group, flags, mask, fd, path) != 0:
            self._fail()

    @staticmethod
    def answer(group, fd, word):
        os.write(group, RESPONSE.pack(fd, word))

    @staticmethod
    def lstat_at(name, dir_fd):
        return os.stat(name, dir_fd=dir_fd, follow_symlinks=False)

    @staticmethod
    def process(pid):
        """A handle of the process of this number now: it is that process's for good, whoever has the number later."""
        return os.pidfd_open(pid)

    @staticmethod
    def ended(handle):
        asked = select.poll()
        asked.register(handle, select.POLLIN)
        return bool(asked.poll(0))

    @staticmethod
    def stands(pid):
        """(its parent's number, its start in ticks since boot) of the process of this number now, as the watch's record
        reads them: the 4th and the 22nd field of its stat, the 2nd and the 20th after its name, which may hold anything
        but ends at the last bracket. It is a file of the system's own, on no place's file system."""
        with open("/proc/%d/stat" % pid, "rb") as f:
            fields = f.read().rpartition(b")")[2].split()
        return int(fields[1]), int(fields[19])

    @classmethod
    def start(cls, pid):
        return cls.stands(pid)[1]

    @staticmethod
    def timer(seconds):
        """The kernel's own timer: it ends this process after `seconds`, unless it is put off again (0: no more)."""
        signal.setitimer(signal.ITIMER_REAL, seconds)

    @staticmethod
    def write(fd, data):
        return os.write(fd, data)


class Ended(Exception):
    """Why the asking listener ends itself: its words."""


class Late(Exception):
    """P13.5 (A-6): an opener's parents were not all read within the answer's bound."""


class NotShown(Exception):
    """P13.5 (A-2): a parent could not be shown to be itself."""


class Answerer:
    """The asking listener's core, one thread and nothing beside it: the group of the permission events, the processes
    held as agents' (its own copy of the watch's record: it waits on nobody for it), the folders moved out. once() is
    one turn: it beats, answers what one read brings, then takes one line of the helper's, then writes what it has to
    tell without waiting. run() turns until its input ends, or until a fault, and closes its group first: the kernel
    then lets every opening that waits go. It opens no file of a place by its name - the system's own word of a process
    and folders alone, which are not asked about - and imports nothing once a mark is set: its own opening of a marked
    file would wait for itself.

    P13.5 (Amendment A): an opener the record does not hold is refused where its parents, read from the system at the
    event, each shown to be itself, lead to a process held (_walk: A-6); what a person sits at (`aside`: A-1) and the
    product's own (`own_pids`: A-9) end that reading, and the opening is let go. A record not made anew within its time
    (`good_until`: A-9) refuses nobody. Every event is answered (A-7): one that cannot be is let go by the kernel, the
    group closed. `marked` is what is asked about now, `out` and `out_files` what left with its mark (A-4)."""

    def __init__(self, kernel=None, own=(), commands=0, lines=1):
        self.kernel, self.commands, self.lines = kernel, commands, lines
        self.own_pids = self.own_first = set(own)
        self.group = None
        self.held = {}              # pid -> (the kernel's handle of that process, its start, whose it is)
        self.held_most = 0
        self.marked = set()         # (device, inode) of what is marked now
        self.out, self.out_files = set(), set()   # (device, inode) of the folders, the files that left with their mark
        self.full = False           # OUT_FOLDERS_MAX met: from then on only what `marked` holds is of a place
        self.aside = {}             # pid -> its start or None: the roots of trees that a person sits at
        self.good_until, self.stale = None, False
        self.since = None           # from when the opening judged now is counted as waiting
        self.programs = {}          # pid -> the program of an opener refused by its parents, read while it waited
        self.counts = {"asked": 0, "refused": 0, "late": 0, "late_held": 0, "overflow": 0, "past": 0, "untold": 0,
                       "read": 0, "deep": 0, "unshown": 0, "old": 0, "aged": 0}
        self.unread = {}
        self.buffer, self.outbox, self.outbox_most = b"", b"", OUT_LINES_MAX
        self.looked = self.beaten = None   # when the queue was last known empty; when it last beat
        self.ending = False

    def start(self):
        """None, or why the system gives no permission events here (NOT_ASKED); nothing is left open then."""
        step = "the C library's calls"
        try:
            self.kernel = self.kernel or AskingKernel()
            self.kernel.raise_limit()
            me = self.kernel.pid()
            self.own_first = self.own_pids = self.own_pids | {me}
            step = "no handle of a process"
            self.kernel.close(self.kernel.process(me))
            step = "fanotify_init was refused"
            self.group = self.kernel.init(ASK_INIT, ASK_FLAGS)
            step = "its descriptors are not known"
            held, most = self.kernel.descriptors()
        except Exception as exc:
            self._close()
            return NOT_ASKED % ("%s (%s)" % (step, _why(exc) if isinstance(exc, OSError) else _flat(exc)))
        # what one read may bring is kept free of what is held: the kernel itself refuses an opening - anybody's - whose
        # event it can make no handle for (read in its source, not measured)
        self.held_most = max(0, min(HELD_MAX, most - held - RESERVE - READ_EVENTS))
        self.looked = self.kernel.mono()
        stamp(self.kernel.wall())   # what it will need is loaded before a mark is set
        return None

    def _close(self):
        group, self.group = self.group, None
        for fd in [group] + [got[0] for got in self.held.values()]:
            if fd is not None:
                try:
                    self.kernel.close(fd)
                except OSError:
                    pass
        self.held = {}

    def run(self):
        """Turns until its input ends: None; or why it ended itself, told to the helper after its group is closed."""
        why = None
        try:
            while not self.ending:
                self.once(BEAT_SECONDS)
        except Ended as exc:
            why = str(exc)
        except BaseException as exc:
            why = "a fault of its own (%s)" % _flat(exc)
        self._close()
        try:
            self.kernel.timer(0)
            if why is not None:
                self._line({"ended": why})
            self._flush()
        except (OSError, Ended):
            pass
        return why

    def once(self, timeout):
        self._beat()
        pending = b"\n" in self.buffer
        fds = [self.group] + ([] if pending else [self.commands])
        at = self.kernel.mono()
        ready = self.kernel.ready(fds, 0)
        if self.group not in ready:
            self.looked = at
            if not ready and not pending:   # it stands idle: whoever opens is not kept by other work of its
                ready = self.kernel.ready(fds, timeout)
                self.looked = self.kernel.mono()
        if self.group in ready:
            self._answer_all()
        if self.commands in ready:
            data = self.kernel.read(self.commands, READ_BYTES)
            if not data:
                self.ending = True   # the helper closed it, or is gone
                return
            self.buffer += data
        line, sep, rest = self.buffer.partition(b"\n")
        if sep:
            self.buffer = rest
            try:
                word = json.loads(line)
            except (ValueError, RecursionError):
                word = None
            self.command(word)
        self._flush()

    def _beat(self):
        now = self.kernel.mono()
        if self.beaten is not None and now - self.beaten < BEAT_SECONDS / 2:
            return
        self.beaten = now
        self.kernel.timer(TIMER_SECONDS)
        stale = self._stale()   # said though nobody opens
        if not self.outbox:   # what waits there says as well that it lives, once it is read
            self._line({"beat": dict(self.counts, held=len(self.held), unread=dict(self.unread), stale=stale,
                                     out=len(self.out) + len(self.out_files), pid=self.kernel.pid())})

    def _stale(self):
        """A-9: whether the watch's record is past its time: counted once each time it comes to be."""
        stale = self.good_until is not None and self.kernel.mono() > self.good_until
        self.counts["aged"] += 1 if stale and not self.stale else 0
        self.stale = stale
        return stale

    # the answers -----------------------------------------------------------------------------------------------
    def _answer_all(self):
        """One read of the group, each event of it answered in turn, then every handle it brought closed. What an
        opening waited is counted from when the queue was last known empty: an event says no time of its own, and what
        it waited before this process was given the processor is not known to it (A-7)."""
        since, at = self.looked, self.kernel.mono()
        size = READ_EVENTS * METADATA.size
        try:
            data = self.kernel.read(self.group, size)
        except InterruptedError:
            return
        except BlockingIOError:   # A-7: the queue was said to hold one: a handle's fault, where nobody ended meanwhile
            self._count_unread(NO_HANDLE % MAYBE_EMPTY)
            return
        except OSError as exc:
            if exc.errno in (errno.EBADF, errno.EINVAL):   # the group itself, not one event
                raise
            self._count_unread(NO_HANDLE % _why(exc))
            return
        refused, handles, bad, mine = [], [], None, {0, 1, 2, self.group}
        self.programs = {}
        try:
            for item in parse(data):
                if item[0] == "bad":
                    bad = item[1]
                    continue
                fd = item[2] if item[2] is not None and item[2] >= 0 else None
                if fd in mine:   # A-7: answered, and never closed
                    self._count_unread("an event whose descriptor is one of its own")
                    self._write(fd, FAN_ALLOW)
                    continue
                if fd is not None:
                    handles.append(fd)
                if item[0] == "unread":   # whoever waits on it is let go
                    self._count_unread(item[1])
                    if fd is not None:
                        self._say(fd, FAN_ALLOW)
                    continue
                mask, pid = item[1], item[3]
                if mask & FAN_Q_OVERFLOW:
                    self.counts["overflow"] += 1
                elif fd is None:   # the kernel made no handle, and answers for itself
                    self._count_unread(NO_HANDLE % "none")
                elif not mask & FAN_OPEN_PERM:   # A-7: answered all the same, whatever waits on it
                    self._count_unread("an event not asked for")
                    self._write(fd, FAN_ALLOW)
                else:
                    self.counts["asked"] += 1
                    by = self._judge(pid, fd, since)
                    if self._say(fd, FAN_ALLOW if by is None else FAN_DENY) and by is not None:
                        self.counts["refused"] += 1
                        refused.append((fd, pid, by))
            if refused:   # after every answer: nobody waits for the telling
                wall, boot = self.kernel.wall(), self.kernel.boot()
                for fd, pid, by in refused:
                    self._tell(fd, pid, by, wall, boot)
        finally:
            for fd in handles:
                try:
                    self.kernel.close(fd)
                except OSError:
                    self._count_unread("a descriptor that could not be closed")
        if bad is not None:
            raise Ended(ANSWER_HEADER % bad)
        if len(data) < size:   # it was read empty: who comes after waits from here
            self.looked = at

    def _judge(self, pid, fd, since):
        """Whose the opener is where it is an agent's, held at this instant and in time; None: let go."""
        if self.kernel.mono() - since > ANSWER_SECONDS:
            return self._late(pid)
        self.since = since
        try:
            by = self._whose(pid, fd)
        except Late:
            return self._late(pid)
        except Exception as exc:
            self._count_unread("not judged: %s" % type(exc).__name__)
            return None
        if by is not None and self.kernel.mono() - since > ANSWER_SECONDS:
            return self._late(pid)
        return by

    def _late(self, pid):
        self.counts["late"] += 1
        self.counts["late_held"] += 1 if pid in self.held and pid not in self.own_pids else 0
        return None

    def _whose(self, pid, fd):
        """By what the listener holds (ADR-0027 decisions 1 and 2): of a process held the one call made is on its own
        handle of it, whether that has ended and the number may be another's. Any other's parents are read (A-6)."""
        if pid in self.own_pids or pid <= 0:   # 0: of a process namespace that is not seen from here
            return None
        if self._stale():
            self.counts["old"] += 1 if pid in self.held else 0
            return None
        got = self.held.get(pid)
        if got is not None and self.kernel.ended(got[0]):
            self._let(pid)
            got = None
        by = got[2] if got is not None else self._walk(pid)
        return None if by is None or self._is_out(fd) else by

    def _walk(self, pid):
        """A-6: whose the opener is by its parents, read from the system while it waits: up to WALK_MOST steps, each
        inside the answer's bound (Late), until a process held is met - or what a person sits at, one of the product's
        own, the first process, the bound, or a parent that is gone or cannot be shown to be itself: None, let go."""
        self.counts["read"] += 1
        try:
            child = pid
            parent, start = self._stands(child)
            if self._is_aside(child, start):
                return None
            for steps in range(1, WALK_MOST + 1):
                if parent <= 1 or parent in self.own_pids:
                    return None
                got = self.held.get(parent)
                if got is not None and self.kernel.ended(got[0]):
                    self._let(parent)
                    raise NotShown()
                above, began = (None, got[1]) if got is not None else self._stands(parent)
                self._shown(child, start, parent, began)
                if self._is_aside(parent, began):
                    return None
                if got is not None:
                    return dict(got[2], image=self._program_of(pid), depth=got[2]["depth"] + steps)
                child, start, parent = parent, began, above
            self.counts["deep"] += 1
        except (OSError, ValueError, IndexError, NotShown):
            self.counts["unshown"] += 1
        return None

    def _program_of(self, pid):
        """The program of an opener that is refused by its parents, read while it waits - a short one is gone once it is
        answered - or None: whose it is does not hang on it."""
        try:
            self.programs[pid] = program = self.kernel.program(pid)
            return os.path.basename(program)
        except (OSError, ValueError, TypeError):
            return None

    def _stands(self, pid):
        if self.kernel.mono() - self.since > ANSWER_SECONDS:
            raise Late()
        return self.kernel.stands(pid)

    def _shown(self, child, start, parent, began):
        """A-2: the parent began before its child, or another process has its number: NotShown. Where both began in one
        tick of the system's clock the child is read again: a parent that ends gives its children away, so one that is
        its child's still, after it was read, was it all along."""
        if began > start or began == start and self._stands(child) != (parent, start):
            raise NotShown()

    def _is_aside(self, pid, start):
        return pid in self.aside and self.aside[pid] in (None, start)

    def _is_out(self, fd):
        """Whether the file is, or lies in, what left the place with its mark: no more of the place, not refused. A
        folder's number is a folder's alone: a file that was given it since is no less of the place (A-4)."""
        if not (self.out or self.out_files or self.full):
            return False
        st = self.kernel.fstat(fd)
        file, folder = (st.st_dev, st.st_ino), self._parent(self.kernel.readlink_fd(fd))
        if self.full:   # what it could not hold as out is let go too
            return file not in self.marked and folder not in self.marked
        return file in self.out_files or folder in self.out

    def _parent(self, path):
        try:
            st = self.kernel.lstat(os.path.dirname(path) or "/")
        except OSError:
            return None
        return st.st_dev, st.st_ino

    def _write(self, fd, word):
        try:
            self.kernel.answer(self.group, fd, word)
        except OSError as exc:
            return _why(exc)
        return None

    def _say(self, fd, word):
        """The answer given: whether the kernel took it. A-7: one it did not take is given again, as let go - but where
        nobody waits on it any more (ENOENT) - and where that is not taken either the listener ends itself: its group is
        closed, and the kernel lets the opening go."""
        why = self._write(fd, word)
        if why is None:
            return True
        self._count_unread(NOT_TAKEN % why)
        if why != "ENOENT" and self._write(fd, FAN_ALLOW) is not None:
            raise Ended(NOT_TAKEN % why)
        return False

    def _tell(self, fd, pid, by, wall, boot):
        """A refusal, told by the event's own handle: its file, its folder's identity, the opener's program."""
        told = {"pid": pid, "by": by, "at": stamp(wall), "boot": round(boot, 3), "path": None, "ino": None,
                "parent": None, "program": None}
        try:
            st = self.kernel.fstat(fd)
            path = self.kernel.readlink_fd(fd)
            if st.st_nlink == 0 and path.endswith(DELETED):
                path = path[:-len(DELETED)]
            told.update(ino=[st.st_dev, st.st_ino], path=path, parent=self._parent(path))
        except OSError as exc:
            self._count_unread("a refusal's file (%s)" % _why(exc))
        told["program"] = self.programs.get(pid)
        try:
            told["program"] = told["program"] or self.kernel.program(pid)
        except (OSError, ValueError):
            pass
        self._line({"refused": told})

    def _count_unread(self, why):
        if why in self.unread or len(self.unread) < UNREAD_MAX:
            self.unread[why] = self.unread.get(why, 0) + 1
        else:
            self.unread[UNREAD_OTHER] = self.unread.get(UNREAD_OTHER, 0) + 1

    # what it tells -------------------------------------------------------------------------------------------------
    def _line(self, value):
        line = _line(value).encode("ascii")
        if len(self.outbox) + len(line) > self.outbox_most:
            self.counts["untold"] += 1
        else:
            self.outbox += line

    def _flush(self):
        try:
            while self.outbox:
                self.outbox = self.outbox[self.kernel.write(self.lines, self.outbox[:READ_BYTES]):]
        except BlockingIOError:
            pass   # the helper does not read now: kept, bounded, and nobody waits for it
        except BrokenPipeError:
            self.ending = True

    # what the helper asks of it ----------------------------------------------------------------------------------
    def command(self, word):
        """One line of the helper's: ["mark", n, path, device, inode, is a file], ["unmark", path, device, inode, is a
        file], ["out", device, inode, label, is a file], ["gone", device, inode], ["hold", [[pid, start, whose], ...]],
        ["let", [pid, ...]], ["own", [pid, ...]], ["aside", [[pid, start or None], ...]], ["record", the seconds it may
        be believed for]."""
        try:
            what = word[0]
            if what == "mark":
                self._line({"marked": {"n": word[1], "why": self._mark(FAN_MARK_ADD, *word[2:])}})
            elif what == "unmark":
                if self._mark(FAN_MARK_REMOVE, *word[1:]) is not None:
                    self._moved_out((word[2], word[3]), is_file=word[4])
            elif what == "out":
                self._moved_out((word[1], word[2]), *word[3:])
            elif what == "gone":   # A-4: removed: its number may be given to another file, of the place or not
                for held in (self.marked, self.out, self.out_files):
                    held.discard((word[1], word[2]))
            elif what == "own":
                self.own_pids = self.own_first | set(word[1])
            elif what == "aside":
                self.aside = {pid: start for pid, start in word[1]}
            elif what == "record":
                self.good_until = self.kernel.mono() + word[1]
                self._stale()
            elif what == "hold":
                for pid, start, by in word[1]:
                    self._hold(pid, start, by)
            elif what == "let":
                for pid in word[1]:
                    self._let(pid)
            else:
                self._count_unread("a line of the helper's not known")
        except (TypeError, ValueError, IndexError, KeyError):
            self._count_unread("a line of the helper's not of its form")

    def _moved_out(self, ident, label=None, is_file=False):
        """What left the place with its mark is held as out. A-4: where no more may be held it is told (`full`): the
        place falls back to watched, and what is refused from then on is what lies in a folder marked now alone."""
        self.marked.discard(ident)
        held = self.out_files if is_file else self.out
        if ident not in held and len(self.out) + len(self.out_files) >= OUT_FOLDERS_MAX:
            self.full = True
            self._line({"full": label})
        else:
            held.add(ident)

    def _mark(self, act, path, dev, ino, is_file):
        """The mark set or taken off, on the folder or the file of that identity alone: None, GONE or why not. A file is
        marked through its folder's descriptor and its name, never opened (decision 7)."""
        folder, name = os.path.split(path) if is_file else (path, None)
        try:
            fd = opened(self.kernel, folder, DIR_FLAGS)
        except NotPlace as exc:
            return GONE if exc.soft else str(exc)
        try:
            if is_file:
                if self._ident_at(name, fd) != (dev, ino):
                    return GONE
                self.kernel.mark(self.group, act | FAN_MARK_DONT_FOLLOW, ASK_FILE, fd, os.fsencode(name))
                if self._ident_at(name, fd) != (dev, ino):   # another file came to the name between
                    return GONE
            else:
                st = self.kernel.fstat(fd)
                if (st.st_dev, st.st_ino) != (dev, ino):
                    return GONE
                self.kernel.mark(self.group, act | FAN_MARK_ONLYDIR, ASK_FOLDER, fd, None)
        except OSError as exc:
            if act == FAN_MARK_REMOVE and exc.errno == errno.ENOENT:
                return None   # it had none
            return MARK_REFUSED % ("the asking mark", _why(exc))
        finally:
            self.kernel.close(fd)
        if act == FAN_MARK_ADD:
            self.marked.add((dev, ino))
            self.out.discard((dev, ino)), self.out_files.discard((dev, ino))
        else:
            self.marked.discard((dev, ino))
        return None

    def _ident_at(self, name, fd):
        try:
            st = self.kernel.lstat_at(name, fd)
        except OSError:
            return None
        return (st.st_dev, st.st_ino) if stat.S_ISREG(st.st_mode) else None

    def _hold(self, pid, start, by):
        """A process of the watch's record held by the kernel's handle, once its start is found to be the record's; a
        number whose process ended, or is another's now, is not held."""
        old = self.held.get(pid)
        if old is not None and old[1] == start:
            self.held[pid] = (old[0], start, by)
            return
        self._let(pid)
        if len(self.held) >= self.held_most:
            for other in [p for p, got in self.held.items() if self.kernel.ended(got[0])]:
                self._let(other)
            if len(self.held) >= self.held_most:
                self.counts["past"] += 1
                return
        try:
            handle = self.kernel.process(pid)
        except OSError as exc:
            if exc.errno != errno.ESRCH:
                self._count_unread("a process not held (%s)" % _why(exc))
            return
        try:   # the start read while the handle's process lives is that process's
            same = self.kernel.start(pid) == start and not self.kernel.ended(handle)
        except (OSError, ValueError, IndexError):
            same = False
        if same:
            self.held[pid] = (handle, start, by)
        else:
            self.kernel.close(handle)

    def _let(self, pid):
        got = self.held.pop(pid, None)
        if got is not None:
            self.kernel.close(got[0])


def answer(kernel=None):
    """The asking listener's own program: it says {"ready": null} (or why not, and returns), then turns until its input
    ends. The guard that started it is the product's own: let go."""
    asking = Answerer(kernel=kernel, own={os.getppid()} if hasattr(os, "getppid") else ())
    if hasattr(signal, "SIGALRM"):   # the kernel's timer ends it by the signal's own act, whatever it was given
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
    os.set_blocking(asking.lines, False)
    why = asking.start()
    asking._line({"ready": why})
    asking._flush()
    if why is None:
        asking.run()
    return 0


def _told_ok(told):
    """A refusal of the listener's in its shape."""
    def ident(x):
        return x is None or isinstance(x, list) and len(x) == 2 and all(_num(n) for n in x)
    return (isinstance(told, dict) and set(told) == {"pid", "by", "at", "boot", "path", "ino", "parent", "program"}
            and _num(told["pid"]) and by_ok(told["by"]) and isinstance(told["at"], str)
            and isinstance(told["boot"], (int, float)) and not isinstance(told["boot"], bool)
            and all(told[k] is None or isinstance(told[k], str) for k in ("path", "program"))
            and ident(told["ino"]) and ident(told["parent"]))


class Guarded(procevents.Helper):
    """What the guard and the helper's hand on it have in common: a program started by procevents.Helper's road, looked
    at one line of its output at a time (look()), and ended at once, by the one signal a stopped process takes too,
    where GUARD_LOOKS looks running bring none. Looks are counted, not time: a machine that stood still ends nothing."""

    def __init__(self, program, popen=None, argv=None, thread=None, clock=None):
        argv = command(program=program) if argv is None else argv
        super().__init__(popen=popen, argv=argv or ["-"], thread=thread, clock=clock)
        self.quiet = 0
        self.fell = None

    def guard(self):
        while self.fell is None and not self._stop.is_set():
            try:
                self.look(LOOK_SECONDS)
            except Exception as exc:   # a guard that failed guards nothing: the listener goes with it
                self._fall("its guard failed (%s)" % _flat(exc))

    def look(self, timeout):
        raw = self._next(self._clock() + timeout)
        if raw is procevents.LATE:
            if self.ready:
                self.quiet += 1
                if self.quiet >= GUARD_LOOKS:
                    self._fall(STOPPED_ANSWERING)
            elif self._clock() - self.began > BEGIN_SECONDS:
                self._fall(NOT_BEGUN)
            return
        if raw is None:
            if not self._stop.is_set():
                self._fall(None)
            return
        self.quiet = 0
        self._take(raw)

    def _end(self, kill):
        """What it started ended, now, and its end waited for within END_SECONDS, twice at most: its exit's code, or
        None where its end was not seen."""
        for _ in range(2):
            try:
                if kill:
                    self.proc.kill()
                return self.proc.wait(END_SECONDS)
            except Exception:
                kill = True
        return None

    ENDED = LISTENER_ENDED

    def _fall(self, why):
        """What it started ended before anything else is done; why None: it ended by itself, its own end says how. The
        words say only what was seen (A-7)."""
        code = self._end(kill=why is not None)
        if why is None:
            timer = -signal.SIGALRM if hasattr(signal, "SIGALRM") else None
            why = self.ENDED % ("its end not seen" if code is None else BY_TIMER if code == timer else
                                "signal %d" % -code if code < 0 else "by itself, exit %s" % code)
        self.fell = why if code is not None else why.replace(LET_GO, "") + END_NOT_SEEN


class Guard(Guarded):
    """P13.5 (ADR-0027 A-3): the listener's guard, a process of its own in a session of its own (keep()), so that what
    stops the watch's group stops neither it nor the listener it starts. It hears the listener itself: each line goes on
    to the helper as it came, no line for GUARD_LOOKS looks ends the listener, and what the helper writes goes on to the
    listener (feed()). The helper's end - its input's - ends the listener at once. A helper that does not read is not
    waited on: what waits for it is bounded, a beat is not kept (the next says what is then), a line that had no room is
    counted (`lost`). Its last word says why the listener ended and how many refusals it had said it made."""

    def __init__(self, commands=0, lines=1, popen=None, argv=None, thread=None, clock=None, write=None):
        super().__init__(ANSWER_PROGRAM, popen=popen, argv=argv, thread=thread, clock=clock)
        self.commands, self.lines, self._write, self._read = commands, lines, write or os.write, os.read
        self.outbox, self.outbox_most = b"", OUT_LINES_MAX
        self.refused = self.passed = self.lost = self.lost_said = 0

    def run(self):
        why = self.start()
        if why is not None:
            self._pass(_line({"ready": NOT_STARTED % why}).encode("ascii"))
            return 0
        self._thread_class(target=self.feed, name="raqib-protected-feed", daemon=True).start()
        self.guard()
        self.last_word()
        while self._end(kill=True) is None:   # one the system does not end yet is waited for: nobody else would
            pass
        return 0

    def last_word(self):
        if self.fell is not None:
            word = {"why": self.fell, "refused": max(self.refused, self.passed)}
            self.outbox += _line({"fell": word}).encode("ascii")
        until = self._clock() + END_SECONDS
        self._flush()
        while self.outbox and self._clock() < until and not self._stop.wait(BEAT_SECONDS):
            self._flush()

    def feed(self):
        """What the helper writes, given on to the listener; at its end the listener is ended, whatever it is at."""
        gone = False
        try:
            while True:
                data = self._read(self.commands, READ_BYTES)
                if not data:
                    break
                while data and not gone and self.fell is None:
                    try:
                        if getattr(self, "_fd", None) is None:
                            self.proc.stdin.write(data)
                            self.proc.stdin.flush()
                            data = b""
                        else:
                            data = data[os.write(self._fd, data):]
                    except BlockingIOError:   # full: the listener is at its answers, or its guard is about to end it
                        time.sleep(ANSWER_SECONDS / 5)
                    except (OSError, ValueError):   # the listener is gone: its output's end says so
                        gone = True
        except (OSError, ValueError):
            pass
        self._stop.set()
        self._end(kill=True)

    def _take(self, raw):
        got = {}
        if not isinstance(raw, bytes):   # a line past the bound of one: it was not kept
            self.lost += 1
            return
        if not self.ready or raw.startswith(b'{"beat"'):
            got = self._parse(raw) or {}
        if not self.ready:
            self.ready = "ready" in got and got["ready"] is None
        beat = got.get("beat")
        if isinstance(beat, dict):
            self.refused = beat["refused"] if _num(beat.get("refused")) else self.refused
            if self.outbox:
                self._flush()
                return
        self.passed += 1 if raw.startswith(b'{"refused"') else 0
        self._pass(raw)

    def _pass(self, raw):
        if len(self.outbox) + len(raw) > self.outbox_most:
            self.lost += 1
        else:
            self.outbox += raw
        self._flush()

    def _flush(self):
        try:
            while self.outbox:
                self.outbox = self.outbox[self._write(self.lines, self.outbox[:READ_BYTES]):]
                if not self.outbox and self.lost != self.lost_said:
                    self.lost_said = self.lost
                    self.outbox = _line({"lost": self.lost}).encode("ascii")
        except BlockingIOError:
            pass   # the helper does not read now
        except (OSError, ValueError):   # the helper is gone: nobody is told any more
            self.outbox = b""


def keep(setsid=None, made=None):
    """The guard's own program: first a session of its own, which the listener it then starts has too."""
    setsid = getattr(os, "setsid", None) if setsid is None else setsid
    try:
        if setsid is not None:
            setsid()
    except OSError:   # it leads a session already
        pass
    if made is None:
        os.set_blocking(1, False)
    return (Guard if made is None else made)().run()


class Refuser(Guarded):
    """The helper's hand on the asking listener, through its guard (ADR-0027 decision 3; P13.5, A-3): begin() starts the
    guard, which starts the listener, and a thread that looks at what is said (look()); mark(), unmark(), removed(),
    forget() and hand() are queued and written by that thread, a pipe that is full never waited on. The guard's word
    that the listener ended is taken (`fell`); where nothing is heard for GUARD_LOOKS looks it ends the listener, by the
    handle it holds of it, and the guard. Neither is started again: `fell` says why."""

    ENDED = GUARD_ENDED

    def __init__(self, popen=None, argv=None, thread=None, clock=None):
        super().__init__(GUARD_PROGRAM, popen=popen, argv=argv, thread=thread, clock=clock)
        self.tables = threading.RLock()
        self.to_send, self.part = collections.deque(), b""
        self.labels = {}      # label -> {"entries": {(device, inode): entry}, "waiting", "marked", "whole", "why", ...}
        self.numbers, self.number = {}, 0       # the marks not answered yet: number -> (label, the entry's identity)
        self.handed, self.past = {}, 0
        self.beside = (None, None)              # the product's own and the ones set aside, as handed last
        self.told, self.beyond, self.unread = [], 0, 0
        self.refused = self.heard = self.lost = 0   # refusals the listener said it made; those that came; lines lost
        self.beat = {}
        self.listener = None                    # (the listener's number, the kernel's handle of it)
        self._guard = None

    def begin(self):
        why = self.start()
        if why is not None:
            self.fell = NOT_STARTED % why
            return
        self._guard = self._thread_class(target=self.guard, name="raqib-protected-guard", daemon=True)
        self._guard.start()

    # the guard ---------------------------------------------------------------------------------------------------
    def look(self, timeout):
        self._send()
        super().look(timeout)

    def _end(self, kill):
        """The listener first, by its handle: whoever waits on it is let go; then the guard."""
        seen = self._end_listener() if kill else True
        code = self._left_to_end() if kill and seen else None
        code = super()._end(kill) if code is None else code
        return code if seen and (kill or self._end_listener()) else None

    def _left_to_end(self):
        """The guard whose listener has ended ends by itself, once it took its child's end: its exit's code, or None."""
        try:
            return self.proc.wait(GUARD_LOOKS * LOOK_SECONDS)
        except Exception:
            return None

    def _hold_listener(self, pid):
        """The listener held by the kernel's handle, once: the process of that number, where it is the guard's child."""
        handle = None
        try:
            handle = os.pidfd_open(pid)
            if AskingKernel.stands(pid)[0] == self.proc.pid:
                self.listener, handle = (pid, handle), None
        except (AttributeError, OSError, ValueError, IndexError):   # it ended, or the system gives no such handle
            pass
        finally:
            if handle is not None:
                os.close(handle)

    def _end_listener(self):
        """The listener ended by its handle: True where its end was seen, or where none is held."""
        if self.listener is None:
            return True
        _pid, handle = self.listener
        try:
            signal.pidfd_send_signal(handle, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            return False
        asked = select.poll()
        asked.register(handle, select.POLLIN)
        seen = bool(asked.poll(END_SECONDS * 1000))
        if seen:
            self.listener = None
            os.close(handle)
        return seen

    def _fall(self, why):
        super()._fall(why)
        with self.tables:
            self.to_send.clear()

    def _send(self):
        if not self.ready or self.fell is not None:
            return
        while True:
            if not self.part:
                with self.tables:
                    if not self.to_send:
                        return
                    self.part = self.to_send.popleft()
            try:
                if getattr(self, "_fd", None) is None:
                    self.proc.stdin.write(self.part)
                    self.proc.stdin.flush()
                    self.part = b""
                else:
                    self.part = self.part[os.write(self._fd, self.part):]
            except (OSError, ValueError):   # full: the next look; gone: its output's end says so
                return

    def _take(self, raw):
        got = self._parse(raw)
        got = got if got is not None and len(got) == 2 else {}
        if not self.ready and "ready" in got and (got["ready"] is None or isinstance(got["ready"], str)):
            if got["ready"] is None:
                self.ready = True
            else:
                self._fall(words(got["ready"]))
        elif isinstance(got.get("beat"), dict):
            self.beat = got["beat"]
            self.refused = max(self.refused, self.beat["refused"] if _num(self.beat.get("refused")) else 0)
            if self.listener is None and _num(self.beat.get("pid")):
                self._hold_listener(self.beat["pid"])
        elif isinstance(got.get("marked"), dict) and isinstance(got["marked"].get("why", ""), (str, type(None))):
            self._marked(got["marked"].get("n"), got["marked"]["why"])
        elif "full" in got and (got["full"] is None or isinstance(got["full"], str)):
            self._full(got["full"])
        elif _num(got.get("lost")):
            self.lost = got["lost"]
        elif isinstance(got.get("fell"), dict) and isinstance(got["fell"].get("why"), str):   # the guard's last word
            self.refused = max(self.refused, got["fell"]["refused"] if _num(got["fell"].get("refused")) else 0)
            self._fall(words(got["fell"]["why"]))
        elif _told_ok(got.get("refused")):
            self.heard += 1
            with self.tables:
                if len(self.told) < REACHES_MAX:
                    self.told.append(got["refused"])
                else:
                    self.beyond += 1
        elif isinstance(got.get("ended"), str):
            self._fall(LISTENER_ENDED % words(got["ended"]))
        else:
            self.unread += 1

    # the marks ---------------------------------------------------------------------------------------------------
    def _queue(self, *word):
        if self.fell is None:
            self.to_send.append((json.dumps(word, ensure_ascii=True) + "\n").encode("ascii"))

    def _of(self, label):
        return self.labels.setdefault(label, {"entries": {}, "waiting": set(), "marked": 0, "whole": False,
                                              "why": None, "retry_at": None})

    def mark(self, label, entry):
        with self.tables:
            of = self._of(label)
            if self.fell is not None or of["why"] is not None:
                return
            self.number += 1
            of["entries"][entry["ino"]] = entry
            of["waiting"].add(self.number)
            self.numbers[self.number] = (label, entry["ino"])
            self._queue("mark", self.number, entry["path"], entry["ino"][0], entry["ino"][1], not entry["folder"])

    def _unmark(self, entry):
        self._queue("unmark", entry["path"], entry["ino"][0], entry["ino"][1], not entry["folder"])

    def unmark(self, label, entry, by_path):
        with self.tables:
            if self._of(label)["entries"].pop(entry["ino"], None) is None:
                return
            if by_path:
                self._unmark(entry)
            else:   # moved out: no path leads to its mark
                self._queue("out", *entry["ino"], label, not entry["folder"])

    def removed(self, label, entry):
        """A-4: a folder, or a file, that is there no more: its mark went with it, and its number is forgotten."""
        with self.tables:
            self._of(label)["entries"].pop(entry["ino"], None)
            self.let_go(entry["ino"])

    def let_go(self, ino):
        with self.tables:
            self._queue("gone", *ino)

    def _full(self, label):
        """A-4: the listener holds no more of what was moved out: the place that lost it falls back to watched, and
        every place where the listener does not know which."""
        with self.tables:
            for each in [label] if label in self.labels else list(self.labels):
                if self.labels[each]["why"] is None:
                    self._fall_back(each, OUT_BOUND % OUT_FOLDERS_MAX)

    def _fall_back(self, label, why):
        """A place is refused whole, or watched alone: what was marked of it is let go, and asked again later."""
        of = self.labels[label]
        of.update(why=why, whole=False, retry_at=self._clock() + RETRY_SECONDS)
        entries, of["entries"] = of["entries"], {}
        for entry in entries.values():
            self._unmark(entry)

    def forget(self, label):
        with self.tables:
            for entry in self.labels.pop(label, {"entries": {}})["entries"].values():
                self._unmark(entry)
            self.numbers = {n: v for n, v in self.numbers.items() if v[0] != label}

    def _marked(self, number, why):
        with self.tables:
            label, ident = self.numbers.pop(number, (None, None))
            of = self.labels.get(label)
            if of is None:
                return
            of["waiting"].discard(number)
            if why is None:
                of["marked"] += 1
            elif why == GONE:
                of["entries"].pop(ident, None)
            else:
                self._fall_back(label, words(why))

    def retry(self, label, now):
        """Whether the marks of a place are to be asked again: one was refused, RETRY_SECONDS ago."""
        with self.tables:
            of = self._of(label)
            if self.fell is not None or of["why"] is None or self._clock() < of["retry_at"]:
                return False
            if of["why"] == OUT_BOUND % OUT_FOLDERS_MAX and self._beat("out") >= OUT_FOLDERS_MAX:   # no room yet
                of["retry_at"] = self._clock() + RETRY_SECONDS
                return False
            del self.labels[label]
            return True

    def state(self, label):
        """True where the place, watched and walked whole, is refused; NOT_YET; or why it is not."""
        with self.tables:
            of = self._of(label)
            if self.fell is not None or of["why"] is not None:
                return self.fell or of["why"]
            if not of["whole"] and self.ready and of["marked"] and not of["waiting"]:
                of["whole"] = True   # a folder made inside later is marked when it is told: the place stays refused
            if of["whole"] and self.beat.get("stale") is True:   # A-9: until the watch hands a new record
                return RECORD_OLD
            return True if of["whole"] else NOT_YET

    def _beat(self, key):
        return self.beat[key] if _num(self.beat.get(key)) else 0

    # the record --------------------------------------------------------------------------------------------------
    def hand(self, held, beside=None):
        """The processes the watch holds as agents' now, {pid: (start, whose)}: what changed is sent, in small lines.
        beside (P13.5, read_beside): the product's own and the ones set aside, sent first, and how many seconds the
        record holds, sent last and each time: it is that word that a record grown old lacks (A-9)."""
        with self.tables:
            if beside is not None:
                now = (sorted(set(beside[0]) | {os.getpid()}), sorted([pid, at] for pid, at in beside[1].items()))
                for word, new, old in zip(("own", "aside"), now, self.beside):
                    if new != old:
                        self._queue(word, new)
                self.beside = now
            past = self._beat("past")
            if past != self.past:   # some had no room: asked again, room may have come
                self.handed, self.past = {k: v for k, v in self.handed.items() if k not in held}, past
            gone = sorted(pid for pid in self.handed if pid not in held)
            new = [[pid, held[pid][0], held[pid][1]] for pid in sorted(held) if self.handed.get(pid) != held[pid]]
            for i in range(0, len(gone), HOLD_AT_ONCE):
                self._queue("let", gone[i:i + HOLD_AT_ONCE])
            for i in range(0, len(new), HOLD_AT_ONCE):
                self._queue("hold", new[i:i + HOLD_AT_ONCE])
            self.handed = dict(held)
            if beside is not None:
                self._queue("record", beside[2])

    def take(self):
        with self.tables:
            told, self.told = self.told, []
            return told

    def public(self):
        """The listener's counts as its last beat said them, and what the guard knows of it."""
        with self.tables:
            said = {k: self._beat(k) for k in ("asked", "refused", "late", "late_held", "overflow", "past", "untold",
                                               "held", "read", "deep", "unshown", "old", "aged", "out")}
            kinds = self.beat.get("unread") if isinstance(self.beat.get("unread"), dict) else {}
            kinds = {words(k): n for k, n in kinds.items() if _num(n)}
            # A-5: what it said it had refused and what came: told to nobody, once it ended
            untold = max(0, self.refused - self.heard) if self.fell is not None else 0
            return dict(said, listener=self.beat.get("pid"), guard=getattr(self.proc, "pid", None), ended=self.fell,
                        unread_kinds=kinds, untold=said["untold"] + self.beyond + self.lost, untold_end=untold,
                        unread=self.unread + sum(kinds.values()))

    def stop(self, within=None):
        """The listener ended at once: whoever waits on it is let go by the kernel; then its guard."""
        self._stop.set()
        if self._guard is not None and self._guard is not threading.current_thread():
            self._guard.join(procevents.JOIN_SECONDS)
        seen = self._end_listener()
        if self.proc is not None and self.ready:
            self._left_to_end()
        problems = super().stop(END_SECONDS if within is None else within)
        if not seen:
            problems.append("the asking listener's end was not seen within %g s" % END_SECONDS)
        return problems


# --- the helper (a process of the watch's own) --------------------------------------------------------------------
VERSION = procevents.VERSION
ANSWER_KEYS = ("v", "ask", "reaches", "places", "more", "counts")
NOT_A_COMMAND = "not a command: the helper answers `read`, `read N` and `stop`, after its one `places` line"
PATH_PROGRAM = procevents.PATH_PROGRAM
SERVE_PROGRAM = PATH_PROGRAM + "; from raqib import protected; sys.exit(protected.main(['--serve']))"
ANSWER_PROGRAM = PATH_PROGRAM + "; from raqib import protected; sys.exit(protected.main(['--answer']))"   # P13.4
GUARD_PROGRAM = PATH_PROGRAM + "; from raqib import protected; sys.exit(protected.main(['--guard']))"   # P13.5 (A-3)


def _line(value):
    return json.dumps(dict(value, v=VERSION), sort_keys=True, ensure_ascii=True) + "\n"


def pack(held, places, counts, ask, bound=SERVE_MAX, line_max=LINE_MAX):
    """One answer from `held` (the reaches, taken from in place): in order until the line would pass `line_max`
    bytes or hold `bound` reaches; "more" where any is left."""
    out = {"ask": ask, "reaches": [], "places": places, "more": False, "counts": counts}
    size = len(_line(out))
    while held and len(out["reaches"]) < bound:
        cost = len(json.dumps(held[0], sort_keys=True, ensure_ascii=True)) + 2
        if size + cost > line_max and out["reaches"]:
            break
        out["reaches"].append(held.pop(0))
        size += cost
    out["more"] = bool(held)
    return out


def serve(stdin=None, stdout=None, watcher=None, bound=SERVE_MAX, line_max=LINE_MAX, refuser=None):
    """The helper's loop. Its first line of input is `places` and the JSON list of the places ({"label", "path"});
    it starts the two groups, marks the places, says {"ready": null, "v": 1} (or why not, and returns 0), then
    answers each line: `read` or `read N` -> {"v", "ask", "reaches", "places", "more", "counts"} (the places NOT
    protected tried again first); `stop` or the end of its input -> 0; anything else -> {"error": NOT_A_COMMAND}
    (the line not echoed). 1 where the output cannot be written. P13.4: where the first line sets a place to be refused
    (its word `refusing`) the asking listener is started before a mark is set (refuser: its maker, Refuser), and a line
    `held` and the watch's record (held_line) is taken with no answer; nowhere else is it a command."""
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    watcher = Watcher() if watcher is None else watcher

    def say(value):
        stdout.write(_line(value))
        stdout.flush()

    held = []
    try:
        places, why = read_places_line(stdin.readline(PLACES_BYTES_MAX + 1))
        if why is None:
            why = watcher.start()
        if why is None:
            if any(p.get("refused") for p in places):
                watcher.refuser = (Refuser if refuser is None else refuser)()
                watcher.refuser.begin()
            watcher.set_places(places)
            watcher.run_thread()
        try:
            say({"ready": why})
        except (OSError, ValueError):
            return 1
        if why:
            return 0
        for raw in stdin:
            parts = raw.split()
            if parts == ["stop"]:
                return 0
            if watcher.refuser is not None and raw.startswith(HELD_WORD):   # P13.4: the watch's record; no answer
                got = read_held(raw)
                if got is None:   # nothing of it is used: who opens is judged by the record handed before
                    watcher.held_unread += 1
                else:
                    watcher.held_past = got[1]
                    beside = read_beside(raw)
                    watcher.refuser.hand(got[0], *(() if beside is None else (beside,)))
                continue
            number, ok = None, bool(parts) and parts[0] == "read" and len(parts) <= 2
            if ok and len(parts) == 2:
                try:
                    number = int(parts[1])
                except ValueError:
                    ok = False
            if not ok:
                out = {"error": NOT_A_COMMAND}
            else:
                watcher.retry()
                reaches, states, counts = watcher.take_all()
                held.extend(reaches)
                if len(held) > watcher.reaches_max:   # A-5: what is held for the watch is bounded, the rest counted
                    for r in held[watcher.reaches_max:]:
                        watcher.count_beyond(r["label"])
                    del held[watcher.reaches_max:]
                    with watcher.lock:
                        counts = watcher.public_counts()
                out = pack(held, states, counts, number, bound, line_max)
            try:
                say(out)
            except (OSError, ValueError):
                return 1
        return 0
    finally:
        watcher.stop()


def main(argv=None):
    """`python -m raqib.protected --serve`, the helper's own program (SERVE_PROGRAM). A Ctrl-C at the terminal does not
    end it: the end of its input does, so a watch that dies leaves none behind. P13.5: --guard, the asking listener's
    guard (GUARD_PROGRAM), which the helper alone starts; P13.4: --answer, that listener's own program (ANSWER_PROGRAM),
    which the guard alone starts."""
    argv = sys.argv[1:] if argv is None else argv
    programs = {"--serve": serve, "--guard": keep, "--answer": answer}
    if len(argv) != 1 or argv[0] not in programs:
        sys.stderr.write("usage: python -m raqib.protected --serve\n")
        return 2
    if hasattr(signal, "SIGINT"):
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    return programs[argv[0]]()


FROZEN = PREFIX + ("a packed Raqib carries no protected places' helper (on Linux the engine runs from its wheel, with"
                   " an interpreter)")


def command(executable=None, path=None, frozen=None, program=None):
    """The helper's command, as procevents.command makes its own: this interpreter, -I, -c SERVE_PROGRAM (a constant),
    and this process's absolute import path as JSON; None for a packed program (FROZEN). program: ANSWER_PROGRAM, the
    asking listener's (P13.4)."""
    if bool(getattr(sys, "frozen", False)) if frozen is None else frozen:
        return None
    executable = sys.executable if executable is None else executable
    path = [p for p in (sys.path if path is None else path) if isinstance(p, str) and os.path.isabs(p)]
    program = SERVE_PROGRAM if program is None else program
    return [executable, "-I", "-B", "-c", program, json.dumps(path)]   # Raqib 2, P4.5b (A-10): no bytecode


class Client(procevents.Helper):
    """The watch's client of the helper: procevents.Helper's (one ask out at a time, every wait bounded, lines of at
    most LINE_MAX, a pipe that never blocks the watch), its first write the places' line."""

    def __init__(self, line, started=None, popen=None, argv=None, thread=None, clock=None):
        self.line = line.encode("ascii")
        argv = command() if argv is None else argv
        self.frozen = argv is None
        super().__init__(started=started, popen=popen, argv=argv or ["-"], thread=thread, clock=clock)

    def start(self):
        if self.frozen:
            return FROZEN
        why = super().start()
        if why is not None or self.proc is None:
            return why
        try:
            if getattr(self, "_fd", None) is None:
                self.proc.stdin.write(self.line)
                self.proc.stdin.flush()
            elif getattr(self.proc.stdin, "raw", self.proc.stdin).write(self.line) != len(self.line):
                raise BlockingIOError("a part of the places was written")
        except (OSError, ValueError) as exc:
            self.stop(0)
            return "the places could not be handed to the helper (%s)" % _flat(exc)
        return None

    def hand(self, line):
        """P13.4: the watch's record (held_line) written to the helper; False where not now. Only where the helper is
        ready and no ask is unanswered - it has read all that was written, so the line fits the pipe, which never
        blocks the watch; a part written is the helper's end, as an ask's (BY-6)."""
        if not self.ready or self.ended or self.proc is None or self.outstanding is not None:
            return False
        data = line.encode("ascii")
        try:
            if getattr(self, "_fd", None) is None:
                self.proc.stdin.write(data)
                self.proc.stdin.flush()
            elif getattr(self.proc.stdin, "raw", self.proc.stdin).write(data) != len(data):
                raise BlockingIOError("a part of the record was written")
        except (OSError, ValueError) as exc:
            if isinstance(exc, BlockingIOError):
                self.ended_why = "its input was full: the watch's record could not be written without waiting"
            self.ended = True
            return False
        return True

    @staticmethod
    def _answer(got, number):
        return (got is not None and set(got) == set(ANSWER_KEYS) and got["ask"] == number
                and isinstance(got["ask"], int) and not isinstance(got["ask"], bool)
                and isinstance(got["reaches"], list) and isinstance(got["places"], list)
                and isinstance(got["more"], bool) and isinstance(got["counts"], dict))


# --- the watch's side: the places file, the helper's life, one ask a round ------------------------------------------
LATE_RUN = 3               # rounds late running after which the watch ends the helper and starts it again
EPISODE_NOT_STARTED = "not started: the helper of the protected places could not be started (%s)"
EPISODE_REFUSED = "refused: %s"
EPISODE_LATE = "late: the helper's answer did not come within %g s"
EPISODE_NOT_A_LINE = ("not a line: the helper's answer was not its line: what it told is lost, and no place is"
                      " watched until its next good answer")
EPISODE_ENDED = "ended: the helper of the protected places ended (%s); it is started again, once"
EPISODE_FINAL = ("ended for good: the helper of the protected places ended again (%s): no place is watched for the rest"
                 " of the watch")
LATE_WHY = "late %d rounds running (%g s each): ended by the watch"
# P13.4: how the watch's report says the places are watched while the switch is on
HOW_REFUSING = ("a helper process of the watch's own (fanotify, folder by folder), and a listener of its that refuses"
                " an agent's opening of a file in the places set to be refused (ADR-0027), in every other nothing")
UNLABELLED = "(no label it names)"   # A-4: the count of reaches not of their shape that name no place
# P13.5 (A-5): what the watch's state keeps of the helper's counts - raqib/host.py's own where a feed names none - and
# with the switch on the refusing's, summed over every helper of the watch
COUNT_KEYS = ("own", "outside", "closed", "marks_left", "folders", "events", "held_back", "not_seen")
REFUSING_TOTALS = ("asked", "refused", "read", "late", "late_held", "overflow", "ended", "helpers_ended", "untold",
                   "untold_end", "no_place", "past", "deep", "unshown", "aged", "old", "unread", "held_unread")
REFUSING_KINDS_MAX = 1024   # the reasons said of the places, known at most: past it each line says its own


def _num(x):
    return isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 1 << 63


def by_ok(by):
    """P13.4: whose the opener was where it was refused, by the record it was refused by: {"tree": [its root's number,
    image, start], "image": its program, "depth"}."""
    return (isinstance(by, dict) and set(by) == {"tree", "image", "depth"} and isinstance(by["tree"], list)
            and len(by["tree"]) == 3 and _num(by["tree"][0]) and _num(by["depth"])
            and all(x is None or isinstance(x, str) for x in by["tree"][1:] + [by["image"]]))


def reach_ok(r):
    """A reach of an answer in its shape: {"at", "boot", "pid", "label", "path", "kind", "done"} and (P4.3b, G-3)
    "program", one of PROGRAMS, where the helper read it. P13.4: a refusal says OPENING_REFUSED alone and whose the
    opener was ("refused": by_ok); a reach says neither."""
    keys = {"at", "boot", "pid", "label", "path", "kind", "done"}
    if isinstance(r, dict) and ("refused" in r or r.get("done") == [OPENING_REFUSED]):
        if not by_ok(r.get("refused")) or r.get("done") != [OPENING_REFUSED]:
            return False
        r = dict({k: v for k, v in r.items() if k != "refused"}, done=[OPENED])   # the rest as any reach's
    return (isinstance(r, dict) and (set(r) == keys or set(r) == keys | {"program"} and r["program"] in PROGRAMS)
            and isinstance(r["at"], str) and isinstance(r["boot"], (int, float)) and not isinstance(r["boot"], bool)
            and isinstance(r["pid"], int) and not isinstance(r["pid"], bool) and isinstance(r["label"], str)
            and isinstance(r["path"], str) and r["kind"] in ("file", "folder") and isinstance(r["done"], list)
            and r["done"] and all(d in DONE_WORDS for d in r["done"]))


def leaving(reaches, places):
    """P4.3 (ADR-0014 E-2): each reach with its place's word whether the names inside it may leave the machine
    ("leave"), read from the places file at the round it was told: True only where the place says so."""
    leave = {p["label"]: p.get(NAMES_LEAVE) is True for p in places}
    return [dict(r, leave=leave.get(r.get("label"), False)) for r in reaches]


def place_ok(p):
    return (isinstance(p, dict) and isinstance(p.get("label"), str) and p.get("state") in (WATCHED, NOT_PROTECTED)
            and (p.get("why") is None or isinstance(p.get("why"), str)))


class Feed:
    """The watch's side, one per watch (the reader's thread calls round(); close() from any thread). path: the
    places file; make(line): a factory of the helper's client for that places' line (a test gives a stand-in);
    timeout: the longest an ask waits (at most a quarter of the watch's interval: set_every). round() returns
    {"file": None | why the file is not used, "places": [{"label", "state", "why"}], "reaches": [...], "episode":
    None | the helper's hole, "counts": the helper's counts or None, "left": [(label, why)] of places past the
    line's bound, "changed": whether the places changed}; it raises nothing. P13.4: refusing() is the switch of
    ADR-0027, off and called by nothing in the tree; where it is on, a round gives too "holes" [(label or None, kind,
    text)] and "said" [text], which the watch says as it says any feed's."""

    def __init__(self, path, make, timeout=None, reader=None):
        self.path, self.make = path, make
        self.home = None   # P4.3b (G-7): the watch's own home (its watch sets it): a place of it is NOT protected
        self.read_places = reader or read_places
        self.timeout = procevents.ASK_SECONDS if timeout is None else timeout
        self.lock = threading.Lock()
        self.ident = self.problem = None
        self.places, self.left, self.line = [], [], None
        self.client, self.starts, self.final, self.closed, self.late_run = None, 0, None, None, 0
        self.states = []          # the places' states from the last answer of the running helper
        self.problems = []
        self.read_once = False
        self.gone = []            # A-6: the labels of a file that is gone after it named them, said once
        # P13.4: the labels set to be refused, what gives the watch's record, whether they changed, and why the asking
        # listener ended - then nothing is refused until the watch is started again (ADR-0027 decision 3)
        self.refused, self.record, self.switched, self.fell = frozenset(), None, False, None
        self.own = frozenset()    # P13.5 (A-9): the numbers of the product's other processes: the agent's service
        self.refusing_was, self.refusing_base = {}, {}   # label -> its state as said last; the counts last answered
        self.refusing_kinds = set()   # A-5: (label, reason) said before: the watch folds a hole said again
        self.refusing_now = None      # {label: whether it is refused} of the round's answer; None: no answer
        self.endings, self.untold_end = [], 0
        self.refusing_totals = dict.fromkeys(REFUSING_TOTALS, 0)   # A-5: over every helper of the watch: in its state
        self.asking = False           # the helper that runs was told of a place to be refused
        self.clock, self.every = time.monotonic, EVERY_DEFAULT
        self.record_was, self.record_at = None, None   # A-9: the record handed last, and when it first was

    def refusing(self, labels, record, own=()):
        """THE SWITCH (ADR-0027 decision 8's place, off here: nothing in the tree calls this outside a test). From the
        next round the places of these labels are refused to agents; record() gives the watch's own record of processes
        as place() takes it, made anew each round, and what the watch holds of each tree by its key (raqib/host.py
        HostWatch.trees), by which whose it is is judged (A-1): (members, records, sampled, trees). own (A-9): the
        numbers of the product's processes above the watch, the agent's service. No label: none is refused, and the
        helper is one that watches alone."""
        with self.lock:
            self.refused, self.record, self.switched = frozenset(labels), record, True
            self.own = frozenset(own)
            if self.refused:
                self.HOW = HOW_REFUSING   # the watch's report says how the places are watched (raqib/host.py)
                self.COUNT_KEYS, self.counts_words = COUNT_KEYS + ("refusing",), self._counts_words   # A-5
            elif hasattr(self, "HOW"):
                del self.HOW

    def set_every(self, every):
        if isinstance(every, (int, float)) and every > 0:
            self.timeout, self.every = min(procevents.ASK_SECONDS, every / 4.0), every

    def _stop_client(self, within=None):
        client, self.client = self.client, None
        if client is not None:
            try:
                self.problems += (client.stop() if within is None else client.stop(within)) or []
            except Exception as exc:
                self.problems.append("the helper's stop failed: %s" % _flat(exc))

    def _start(self):
        self.starts += 1
        self.late_run = 0
        self.states = []   # A-4: a helper started (again) has marked nothing until its first answer
        self.refusing_base = {}
        if self.fell is not None:   # P13.4: its listener was ended once: this helper watches alone (decision 3)
            self._line_of()
        self.asking = isinstance(self.line, str) and self.line.startswith(REFUSING_WORD)
        try:
            client = self.make(self.line)
            why = client.start()
        except Exception as exc:
            client, why = None, _flat(exc)
        if why:
            self.final = (EPISODE_NOT_STARTED if self.starts == 1 else EPISODE_FINAL) % words(why)
            return
        self.client = client

    def _not_protected(self, why):
        return [{"label": p["label"], "state": NOT_PROTECTED, "why": why} for p in self.places]

    def _ended(self, why):
        if self.asking and self.fell is None:   # A-5: its listener ended with it, and nobody is left to ask
            self.refusing_totals["helpers_ended"] += 1
            self.endings.append(("refusing helper ended", "the helper that refuses in %s ended (%s): what its listener"
                                 " refused after its last answer was told to nobody, and how many is not known (%d in"
                                 " all by that answer)" % (self._refused_labels(), why, self.refusing_base.get(
                                     "refused", 0))))
        self._stop_client(self.timeout)
        self.states = []
        if self.starts >= 2:
            self.final = EPISODE_FINAL % why
            return self.final
        self._start()
        return self.final or EPISODE_ENDED % why

    def _file(self):
        """Reads the places file where it changed; True where the places changed."""
        try:
            st = os.lstat(self.path)
            ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        except FileNotFoundError:
            ident = None
        except OSError as exc:
            ident = ("unreadable", _why(exc))
        if self.read_once and ident == self.ident:
            return False
        self.read_once = True
        places, problem, got = self.read_places(self.path)
        self.ident = ident if got is None else got
        before = [(p["label"], p["path"]) for p in self.places]
        if ident is None and problem is None and before:   # A-6: gone after it named places: a hole by each label
            self.gone = [label for label, _ in before]
        self.problem = problem
        self.places = places if problem is None else []
        self._line_of()
        return before != [(p["label"], p["path"]) for p in self.places]

    def _line_of(self):
        """The helper's line of the places read, and those left out of it."""
        home = [p for p in self.places if self.home and at_home_resolved(p["path"], self.home)]   # G-7, I-10
        handed = [p for p in self.places if p not in home]
        if handed:
            self.line, kept, self.left = places_line(handed, self.refused if self.fell is None else ())
        else:
            self.line, self.left = None, []
        self.left = self.left + [(p["label"], WATCH_HOME) for p in home]

    def round(self):
        with self.lock:
            self.refusing_now = None
            out = self._round()
            if self.refused or self.refusing_was:
                out.setdefault("holes", [])
                out.setdefault("said", [])
                self._refusing_said(out)
            return out

    def _round(self):
        out = {"file": None, "places": [], "reaches": [], "episode": None, "counts": None, "left": [],
               "changed": False}
        if self.closed is not None:
            out["episode"] = EPISODE_NOT_STARTED % self.closed
            return out
        try:
            changed = self._file()
        except Exception as exc:
            self.problem, self.places, self.line, changed = "it cannot be read (%s)" % _flat(exc), [], None, True
        if self.switched:   # P13.4: the switch turned: the helper is started again, told of it
            self.switched = False
            self._line_of()
            changed = True
        if self.refused:
            out.update(holes=[], said=[])
        if changed:
            self._last_asked(out)
            # what was said of a place that is another now stands no more: whatever it is is said again (A-5)
            self.refusing_was = {label: None if label in self.refused else was
                                 for label, was in self.refusing_was.items()}
        out.update(file=self.problem, changed=changed, left=list(self.left), gone=self.gone)
        self.gone = []
        if changed:   # the places changed: the helper of the old ones is ended, one of the new ones started
            self._stop_client(self.timeout)
            self.starts, self.final, self.states = 0, None, []
            if self.line is not None:
                self._start()
        if self.line is None:   # no place, or (P4.3b, G-7) none but those of the watch's own home: no helper
            return out
        if self.final is not None:
            out.update(episode=self.final, places=self._not_protected(self.final))
            return out
        handed = self._hand(out)
        try:
            answer, why = self.client.ask(self.timeout)
        except Exception as exc:
            answer, why = None, procevents.ENDED
            self.problems.append("the helper's client failed: %s" % _flat(exc))
        if why == procevents.STARTING:
            out["places"] = self.states or self._not_protected("the helper is starting: not marked yet")
            return out
        if why == procevents.REFUSED:
            self.final = EPISODE_REFUSED % words(getattr(self.client, "refused", None) or "no reason given")
            self._stop_client(self.timeout)
            out.update(episode=self.final, places=self._not_protected(self.final))
            return out
        if why == procevents.ENDED:
            said = getattr(self.client, "ended_why", None)
            episode = self._ended(words(said) if isinstance(said, str) and said else "its output ended")
            out.update(episode=episode, places=self._not_protected(episode))
            return out
        if why == procevents.LATE:
            self.late_run += 1
            if self.late_run >= LATE_RUN:
                episode = self._ended(LATE_WHY % (LATE_RUN, self.timeout))
                out.update(episode=episode, places=self._not_protected(episode))
                return out
            out.update(episode=EPISODE_LATE % self.timeout, places=self.states or self._not_protected(
                "the helper has not answered yet"))
            return out
        reaches, places, counts = (answer or {}).get("reaches"), (answer or {}).get("places"), \
            (answer or {}).get("counts")
        if why is not None or not (isinstance(reaches, list) and isinstance(places, list)
                                   and all(place_ok(p) for p in places) and isinstance(counts, dict)):
            # P4.2b (C-10, G-3): what it told is lost: every place NOT protected, by its label, until a good one
            self.states = []
            out.update(episode=EPISODE_NOT_A_LINE, places=self._not_protected(EPISODE_NOT_A_LINE))
            return out
        self.late_run = 0
        known = {p["label"] for p in self.places}
        dropped = {}   # A-4: a reach not of its shape is dropped, counted by its label (one it names, or none)
        for r in reaches:
            if not reach_ok(r):
                label = r.get("label") if isinstance(r, dict) and r.get("label") in known else UNLABELLED
                dropped[label] = dropped.get(label, 0) + 1
        self.states = [{"label": p["label"], "state": p["state"], "why": p.get("why")} for p in places
                       if p["label"] in known]
        out.update(places=list(self.states), reaches=leaving(
            [r if "refused" not in r else dict(r, pid=OpenerPid.of(r["pid"], r["refused"]))   # P13.5 (A-8)
             for r in reaches if reach_ok(r) and r["label"] in known], self.places),
            counts=counts, more=answer.get("more"), dropped=dropped)
        if self.refused:
            self._refusing_word(out, places, counts)
            if not handed:   # the helper was not ready before this ask: now it waits for a line
                self._hand(out)
        ended = counts.get("ended")
        if isinstance(ended, str) and ended:   # A-4: its marks go with it: every place NOT protected
            episode = self._ended("its reading ended: %s" % words(ended))
            out.update(episode=episode, places=self._not_protected(episode))
        return out

    # P13.4 (ADR-0027): what the switch asks of a round
    def _hand(self, out):
        """The watch's record handed to the helper, where a place is refused and the helper waits for a line now."""
        if not self.refused or self.fell is not None or self.client is None or not getattr(self.client, "ready", True):
            return False
        try:
            own = {pid for pid in (os.getpid(), getattr(getattr(self.client, "proc", None), "pid", None)) if _num(pid)}
            own |= {pid for pid in self.own if _num(pid)}
            members, records, sampled, *trees = self.record()
            if members is not self.record_was or self.record_at is None:   # A-9: made anew since it was last handed
                self.record_was, self.record_at = members, self.clock()
            left = RECORD_ROUNDS * self.every - (self.clock() - self.record_at)
            trees = trees[0] if trees else {}
            held, _unsure = held_now(members, records, sampled, own=own, trees=trees)
            return self.client.hand(held_line(held, own=own, aside=aside_now(members, trees), left=left))
        except Exception as exc:
            out["holes"].append((None, "refusing record", "the watch's record of processes could not be handed to the"
                                 " asking listener (%s): who opens a file of %s is judged by the record handed before,"
                                 " or by none" % (_flat(exc), self._refused_labels())))
            return True

    def _refused_labels(self):
        return ", ".join('"%s"' % p["label"] for p in self.places if p["label"] in self.refused) or "no place"

    def _refusing_word(self, out, places, counts):
        """What the asking listener counted since the answer before (ADR-0027 decision 6), each a line of its own; each
        refusal in words, with its tree; and what each place set to be refused is now, kept for _refusing_said."""
        got = counts.get("refusing") if isinstance(counts.get("refusing"), dict) else {}
        self._refusing_counts(out, got)
        if isinstance(got.get("ended"), str) and got["ended"] and self.fell is None:
            self.fell = words(got["ended"])
            self.refusing_totals["ended"] += 1
            self.untold_end = got["untold_end"] if _num(got.get("untold_end")) else 0
        out["counts"] = dict(counts, refusing=self.refusing_totals)   # A-5: into the watch's state (COUNT_KEYS)
        self.refusing_now = {p["label"]: p.get("refusing", NOT_YET) for p in places}
        self._refusals_said(out)

    def _last_asked(self, out):
        """A-5: a helper about to be replaced is asked once more: what its listener refused since its last answer is
        lines of places that may be no more, so they are told as a count."""
        if self.client is None or not self.asking or self.fell is not None:
            return
        try:
            answer, _why = self.client.ask(self.timeout)
        except Exception:
            answer = None
        holes, labels = out.setdefault("holes", []), self._refused_labels()
        if not isinstance(answer, dict) or not isinstance(answer.get("reaches"), list):
            holes.append((None, "refusing helper replaced", "the helper that refuses in %s was replaced and did not"
                          " answer first: what its listener refused after its last answer was told to nobody, and how"
                          " many is not known" % labels))
            return
        counts = answer.get("counts")
        self._refusing_counts(out, counts["refusing"] if isinstance(counts, dict) and isinstance(
            counts.get("refusing"), dict) else {})
        n = sum(1 for r in answer["reaches"] if reach_ok(r) and "refused" in r)
        self.refusing_totals["untold_end"] += n
        if n:
            holes.append((None, "refusing helper replaced", "%d opening(s) refused in %s after the helper's last answer"
                          " were told to nobody, by no line of their own: the helper was replaced%s" % (
                              n, labels, "; there were more" if answer.get("more") else "")))

    def _refusing_said(self, out):
        """A-5: what each place set to be refused is now, said where it is another than was said last, however many
        times: the last word said of a place is its true state."""
        out["holes"] += [(None, kind, text) for kind, text in self.endings]
        self.endings = []
        for p in out["places"]:
            label = p["label"]
            if label not in self.refused:
                continue
            if p["state"] != WATCHED:
                now = NOT_WATCHED
            elif self.fell is not None:
                now = self.fell
            elif self.refusing_now is None:   # no answer this round: what was said of it stands
                continue
            else:
                now = self.refusing_now.get(label, NOT_YET)
                now = now if now is True or isinstance(now, str) else NOT_YET
            if label in self.refusing_was and self.refusing_was[label] == now or now == NOT_WATCHED and \
                    label not in self.refusing_was:   # nothing was said of it yet, and the watch says why it is not
                continue
            self.refusing_was[label] = now
            self._state_said(out, label, now)
        for label in sorted(set(self.refusing_was) - self.refused):
            del self.refusing_was[label]
            out["said"].append('the protected place "%s" is no longer set to be refused: it is watched alone' % label)

    def _state_said(self, out, label, now):
        """One change of a place's state, a line; where it is refused no more for a reason of its own a hole too, whose
        kind is that reason. The watch folds a hole said again into a count, so the line says the reason then."""
        if now is True:
            out["said"].append('the protected place "%s" is refused to agents: the opening of a file of it by a'
                               " process shown to be in an agent's tree is refused, every other let go" % label)
        elif now == NOT_YET:
            out["said"].append('the protected place "%s" is set to be refused and is not yet: watched' % label)
        elif now == NOT_WATCHED:
            out["said"].append('the protected place "%s" is not refused: %s' % (label, NOT_WATCHED))
        else:
            why = words(now)
            known = (label, "".join("#" if c.isdigit() else c for c in why))
            again = known in self.refusing_kinds or len(self.refusing_kinds) >= REFUSING_KINDS_MAX
            self.refusing_kinds |= set() if again else {known}
            ending = "" if self.fell is None else ("; openings it had refused and told to nobody, by its last word: %d"
                                                   " (what it refused after that word is not known)" % self.untold_end)
            out["holes"].append((label, "not refused: " + why, 'the protected place "%s" is set to be refused and is'
                                 " NOT refused, it is watched: %s%s" % (label, why, ending)))
            out["said"].append('the protected place "%s" is NOT refused, it is watched%s' % (
                label, ": " + why if again else ": the hole of this round says why"))

    def _refusing_counts(self, out, got):
        base, labels, new = self.refusing_base, self._refused_labels(), {}
        for key in REFUSING_TOTALS:
            now = got.get(key) if _num(got.get(key)) else 0
            before, base[key] = base.get(key, 0), now
            new[key] = max(0, now - before)
            if key != "ended":
                self.refusing_totals[key] += new[key]
        kinds = got.get("unread_kinds")
        kinds = words(", ".join(sorted(kinds))) if isinstance(kinds, dict) and kinds else "not a line of its form"
        for kind, text in (
                ("late", "{n} opening(s) in the place(s) {labels} were let go for want of time (no answer within {ms:g}"
                 " ms), {held} of them by a process of an agent's tree: not refused"),
                ("overflow", "the kernel's queue of the openings asked about overflowed {n} time(s): for that time"
                 " nothing was refused in {labels}, and what was opened is not known"),
                ("aged", "{n} time(s) the watch's record of processes was not made anew for {rounds} rounds: meanwhile"
                 " nothing was refused in {labels} ({old} opening(s) by a process it held as an agent's were let go)"),
                ("deep", "{n} opening(s) in {labels} were let go, not placed: their openers' parents go further than"
                 " the {steps} that are read"),
                ("past", "{n} process(es) of agents' trees passed the bound of what the asking listener holds ({most},"
                 " or its descriptors, or a line of the record): their openings in {labels} are let go"),
                ("untold", "{n} line(s) of the asking listener's were not told (its bound): an opening may have been"
                 " refused in {labels} with no line of its own"),
                ("no_place", "{n} opening(s) refused could not be held to a place by the file or its folder (moved"
                 " since, or seen through another view of the file system): of {labels}, with no line of their own"),
                ("unread", "{n} message(s) between the kernel, the asking listener and the helper were not read"
                 " ({kinds}): an opening in {labels} may have been let go, or refused by the kernel itself"),
                ("held_unread", "{n} record(s) of processes handed to the helper were not of their form: who opens a"
                 " file of {labels} is judged by the record handed before")):
            if new[kind] > 0:
                out["holes"].append((None, "refusing " + kind.replace("_", " "), text.format(
                    n=new[kind], labels=labels, ms=ANSWER_SECONDS * 1000, held=new["late_held"], most=HELD_MAX,
                    kinds=kinds, rounds=RECORD_ROUNDS, old=new["old"], steps=WALK_MOST)))

    def _counts_words(self, c):
        """The report's line of the helper's counts, as the watch writes it where nothing is refused (raqib/host.py
        protected_lines), and beside it what the watch's state keeps of the refusing (A-5)."""
        kept = c.get("refusing") if isinstance(c.get("refusing"), dict) else {}
        return ("  the helper's last answer: folders marked %s; its own reads, not told: %s; reaches of no place (moved"
                " out before they were read, or of a place NOT protected): %s; marks left with the kernel on what was"
                " renamed out of a place: %s; the refusing, since the watch began: %s" % (
                    c.get("folders"), c.get("own"), c.get("outside"), c.get("marks_left"), ", ".join(
                        "%s %s" % (words(key.replace("_", " ")), kept[key]) for key in REFUSING_TOTALS if key in kept)))

    def _refusals_said(self, out):
        """Each refusal that was told in words too, by its place, its process and the tree it was refused by, whatever
        becomes of its line; one told to nobody is in the counts said with the ending (A-5). Never a path; a program's
        name as a line holds it."""
        many = collections.OrderedDict()
        for r in out["reaches"]:
            if by_ok(r.get("refused")):
                image = r["refused"]["image"] if names_leave(r) or r.get("program") == PROGRAM_OUTSIDE else None
                key = (r["label"], r["pid"], words(image, 80) if image else "its name kept, or not known",
                       tree_words(r["refused"]))
                many[key] = many.get(key, 0) + 1
        for i, ((label, pid, image, tree), n) in enumerate(many.items()):
            if i == SAID_REFUSED_MAX:
                out["said"].append("and the opening(s) refused of %d more process(es) this round" % (len(many) - i))
                break
            out["said"].append('%d opening(s) refused in the protected place "%s": pid %d (%s) of the agent\'s tree'
                               " %s" % (n, label, pid, image, tree))

    def close(self, why="the watch stopped (Stop)"):
        with self.lock:
            self.closed = why
            self._stop_client()
            problems, self.problems = self.problems, []
            return problems


# --- whose a reach is (decision 5) --------------------------------------------------------------------------------
SLACK = 1.0       # seconds: a process that began later than a reach was read by more than this did not make it
DEPTH_MOST = 64   # parents walked at most
AGENT, NOBODY, UNKNOWN = "agent", "nobody", "unknown"
UNKNOWN_WORDS = ("the watch's record of processes does not hold it: it ended before it was known, or its beginning"
                 " was not heard")
DEEP_WORDS = "its parents in the record go deeper than %d" % DEPTH_MOST
SAMPLED_WORDS = "it is in the round's process sample and in no tree the watch holds"
PARENTS_WORDS = ("a parent of it, by the process events' record, stands in the round's process sample in no tree the"
                 " watch holds")
REFUSED_TREE_GONE = "the tree its opening was refused by is held by the watch no more"   # P13.5 (A-8)
PARENT_UNKNOWN_WORDS = ("a parent of it, by the process events' record, is a process the watch's record does not hold"
                        " (it ended unheard, or its record was let go at its bound)")
FIRST_WORDS = "its parents, by the process events' record, lead to the system's first process, in no tree"
# P4.2b (ADR-0014 C-10, G-1): a record whose beginning was not heard names no parent of the process's own
NO_BEGIN_WORDS = ("a record of it, or of a parent, holds no beginning that was heard: the parent it names is the one it"
                  " had when it was read, not a record of its parent")
# C-10 (G-2, A-9): a member of a tree with no start known is not believed for its number alone
NO_START_WORDS = ("a member of a tree holds its number, or a parent's, with no start known: it is not believed for a"
                  " number alone")


def _ticks(start):
    """The ticks since boot of a start key "boot+N", or None."""
    if isinstance(start, str) and start.startswith("boot+"):
        try:
            return int(start[5:])
        except ValueError:
            return None
    return None


class OpenerPid(int):
    """P13.5 (ADR-0027 A-8): the number of a process that was refused, with whose it was then (`by`: by_ok). A number as
    any other to whoever reads it; place() gives a refusal the tree it was refused by, and looks for no other."""
    by = None

    @classmethod
    def of(cls, pid, by):
        opener = cls(pid)
        opener.by = by
        return opener


def _wall(start):
    """P4.2: the wall seconds of a start key that is a UTC time (Windows: the live reader's CreationDate, a Sysmon
    UtcTime: "2026-12-02T10:00:00.123456Z", the fraction optional and at most seven digits), or None."""
    if not isinstance(start, str) or not start.endswith("Z") or "T" not in start:
        return None
    head, _, frac = start[:-1].partition(".")
    if frac and (not frac.isdigit() or len(frac) > 7):
        return None
    try:
        moment = datetime.datetime.strptime(head, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None
    return moment.timestamp() + (int(frac) / 10.0 ** len(frac) if frac else 0.0)


def _known(ticks):
    return ticks if isinstance(ticks, int) and not isinstance(ticks, bool) else None


def _other_start(p, start, records, sampled):
    """A-9 (ADR-0014): the round's sample, or the newest record of pid p, gives it another start than `start`."""
    mine = _ticks(start)
    if mine is None:   # P4.2: a UTC start (Windows): the sample's start of the number, a second apart or more
        mine, theirs = _wall(start), _wall(sampled.get(p)) if p in sampled else None
        return mine is not None and theirs is not None and abs(theirs - mine) > SLACK
    theirs = _ticks(sampled.get(p)) if p in sampled else None
    if theirs is not None and theirs != mine:
        return True
    newest = (records.get(p) or [None])[-1]
    ticks = _known(newest.get("ticks")) if isinstance(newest, dict) else None
    return ticks is not None and ticks != mine


def place(pid, at, boot, hz, members, records, sampled, depth_most=DEPTH_MOST):
    """Whose the reach of process `pid`, read at `at` (wall seconds) and `boot` (seconds since boot), is, by the
    watch's own record of processes alone - nothing of the system is read here (a short process is gone by then:
    measured). members: {pid: [(tree key, its start key or None, its depth in the tree, its image)]}, the trees
    the watch holds (their roots, their process acts, the children they kept); records: {pid: [{"ppid", "ticks",
    "began" (wall seconds), "image"}]}, the process events' records (newest last); sampled: {pid: start key or
    None}, the round's process sample; hz: clock ticks a second (None: start keys are not compared).

    A process that began later than the reach by more than SLACK is not the one that made it; A-9: nor is a member
    whose number the round's sample, or the newest record of it, gives another start than the member's. The walk
    goes up the parents the records give. A-2: the reach is nobody's (NOBODY) only where the record shows the
    process, or a parent of it, standing outside every tree - in the round's sample, begun before the reach (and,
    a parent, before its child), or the system's first process; where the walk meets a process the record does
    not hold, it is not placed (UNKNOWN): kept, never dropped. Returns (AGENT, key, depth, image), (NOBODY, why)
    or (UNKNOWN, why). P4.2: a start key that is a UTC time (Windows' sample) is held to the reach's wall time, and
    to the sample's start of the same number, as the ticks are held to its boot time (SLACK each way). P4.2b
    (C-10): a member with no start known is not believed for its number alone - where nothing else places the
    reach it is not placed (NO_START_WORDS), never nobody's; a record whose beginning was not heard ("began" not
    read) names no parent of its own: the walk ends there, not placed (NO_BEGIN_WORDS). P13.5 (ADR-0027 A-2): a parent
    that began after its child, by the ticks of both, is another process that took the number: neither the member nor
    the record of it is believed. A-8: a refusal's process (OpenerPid) is of the tree it was refused by, while the watch
    holds that tree (AGENT), or not placed (REFUSED_TREE_GONE)."""
    if isinstance(pid, OpenerPid) and by_ok(pid.by):
        key = tuple(pid.by["tree"])
        if any(entry[0] == key for entry in members.get(key[0]) or ()):
            return AGENT, key, pid.by["depth"], pid.by["image"]
        return UNKNOWN, REFUSED_TREE_GONE

    def began_ok(start):
        ticks = _ticks(start)
        if ticks is None:
            wall = _wall(start)
            return wall is None or at is None or wall <= at + SLACK
        return not hz or boot is None or ticks / hz <= boot + SLACK

    def record(p):
        for rec in reversed(records.get(p) or ()):
            ticks, began = rec.get("ticks"), rec.get("began")
            if isinstance(ticks, int) and hz and boot is not None and ticks / hz > boot + SLACK:
                continue
            if isinstance(began, (int, float)) and at is not None and began > at + SLACK:
                continue
            return rec
        return None

    def later(ticks):
        return child is not None and ticks is not None and ticks > child

    image, child, unsure = None, None, False
    p, steps, seen = pid, 0, set()
    while True:
        for key, start, depth, mimage in members.get(p) or ():
            if start is None:   # C-10 (G-2): no start known: not believed for its number alone
                unsure = True
                continue
            if began_ok(start) and not _other_start(p, start, records, sampled) and not later(_ticks(start)):
                return AGENT, key, depth + steps, image if steps else (mimage or image)
        rec = record(p)
        if rec is not None and later(_known(rec.get("ticks"))):
            rec = None
        if steps == 0 and rec is not None:
            image = rec.get("image")
        if rec is None:
            standing = p in sampled and began_ok(sampled[p])
            if standing and steps and child is not None and _ticks(sampled[p]) is not None and \
                    _ticks(sampled[p]) > child:
                standing = False   # it began after its child: another process holds the parent's number now
            if unsure:
                return UNKNOWN, NO_START_WORDS
            if standing:
                return NOBODY, SAMPLED_WORDS if steps == 0 else PARENTS_WORDS
            return UNKNOWN, UNKNOWN_WORDS if steps == 0 else PARENT_UNKNOWN_WORDS
        if not isinstance(rec.get("began"), (int, float)) or isinstance(rec.get("began"), bool):
            return UNKNOWN, NO_START_WORDS if unsure else NO_BEGIN_WORDS   # C-10 (G-1): no parent of its own
        seen.add(p)
        child = _known(rec.get("ticks"))
        p, steps = rec.get("ppid"), steps + 1
        if steps > depth_most:
            return UNKNOWN, DEEP_WORDS
        if not isinstance(p, int) or isinstance(p, bool) or p < 0 or p in seen:
            return UNKNOWN, NO_START_WORDS if unsure else PARENT_UNKNOWN_WORDS
        if p <= 1:
            return (UNKNOWN, NO_START_WORDS) if unsure else (NOBODY, FIRST_WORDS)


# --- P13.5 (ADR-0027 A-1): which of the trees the watch holds are an agent's for a refusal ---------------------------
# The watch holds a tree where a process merely talks outward and has a child: a person's browser is one. So each class
# of the engine's trees is named here with the side it falls on, and one alone is refused. What the engine calls a
# judgement - of the program's own name, exactly - is one; what it calls a finding and no verdict is none.
TREE_KNOWN = "known by its mark: the catalog's agent, by its program's own name"
TREE_BENIGN = "marked benign by the watch"
TREE_EDITOR = "an editor that the catalog lists as an agent: a person sits at it"
TREE_DESKTOP = "a desktop program of an agent's name: a person sits at it"
TREE_NAME_ALIKE = "a program whose name only begins as an agent's"
TREE_ENDPOINT = "named by the address it talks to alone: a browser may talk to the same"
TREE_RHYTHM = "found by its rhythm alone (HOST-RHYTHM: a finding, not a verdict; an editor may have the same)"
TREE_ACT_ROOT = "a root of acts"
TREE_INVENTORY = "the inventory's alone: it has a connection outward and a child"
TREE_NOT_KNOWN = "what the watch holds of it does not say"
TREES_REFUSED = (TREE_KNOWN,)
TREES_ASIDE = (TREE_BENIGN, TREE_EDITOR)   # what is below them is nobody's agent's by who began them
# the agents of the catalog (raqib/discover/endpoints.yaml, footprints), each placed on a side: a test holds them equal
AGENTS_BY_NAME = ("aider", "claude", "codex", "gemini", "kimi")
EDITORS_BY_NAME = ("cursor",)


def _program_name(path):
    """A program's own name as raqib/discover.py image_name gives it, a file replaced since it began not lost."""
    if not isinstance(path, str):
        return None
    path = path[:-len(DELETED)] if path.endswith(DELETED) else path
    name = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return name[:-len(".exe")] if name.endswith(".exe") else name


def tree_class(entry):
    """The class of a tree by what the watch holds of it (raqib/host.py HostWatch.trees), one of the TREE_ words. What
    does not say that it is not benign is not known: it is not refused."""
    if not isinstance(entry, dict) or not isinstance(entry.get("benign"), bool):
        return TREE_NOT_KNOWN
    names = {_program_name(entry.get("image")), _program_name(entry.get("exe"))}
    if entry["benign"]:
        return TREE_BENIGN
    if names & set(EDITORS_BY_NAME):
        return TREE_EDITOR
    if entry.get("claude_code") is True:   # the engine's own judgement of Claude Code, also where node runs it
        return TREE_KNOWN
    if "claude" in names:
        return TREE_DESKTOP
    if entry.get("named") is True:
        if names & set(AGENTS_BY_NAME):
            return TREE_KNOWN
        return TREE_NAME_ALIKE if str(entry.get("named_by")).startswith("image ") else TREE_ENDPOINT
    if entry.get("rhythm_rounds"):
        return TREE_RHYTHM
    return TREE_ACT_ROOT if entry.get("class") == "act-root" else TREE_INVENTORY


# --- P13.4 (ADR-0027 decision 1): the watch's record, as the asking listener is given it ---------------------------
def _held(pid, members, records, sampled, classes, own):
    """(the tree's key, the process's depth in it, its program, its start in ticks) where the record shows the process
    to be in an agent's tree (TREES_REFUSED), else None. A-2: at each step up the parent began before its child, by the
    ticks of both, in a member, a record and the sample alike: where a start is not known, or is the child's own, it is
    not shown here - the listener reads such an opener's parents at the event. A-1: the nearest tree says: one set aside
    ends the walk; one of another class is passed through its root, which an agent may have begun."""
    p, child, steps, image, mine, seen = pid, None, 0, None, None, set()
    while steps <= DEPTH_MOST and p not in seen and p not in own:
        seen.add(p)
        rows = []
        for key, start, depth, name in members.get(p) or ():
            ticks, root = _ticks(start), _ticks(key[2])
            if ticks is None or root is None or root > ticks or child is not None and ticks >= child:
                continue
            if not _other_start(p, start, records, sampled):
                rows.append((depth, classes[key] not in TREES_ASIDE, key, ticks, name))
        rows.sort(key=lambda row: row[:2])
        for depth, _aside, key, ticks, name in rows:
            mine, image = (ticks, name) if mine is None else (mine, image)
            if classes[key] in TREES_ASIDE:
                return None
            if classes[key] in TREES_REFUSED:
                return key, depth + steps, image, mine
        if rows and rows[0][2][0] != p:   # up to the root of the nearest tree: the inventory saw the way
            depth, _aside, key, _start, _name = rows[0]
            p, child, steps = key[0], rows[0][3], steps + depth
            continue
        rec = (records.get(p) or [None])[-1]
        ticks = _known(rec.get("ticks")) if isinstance(rec, dict) else None
        if ticks is None or child is not None and ticks >= child or not isinstance(rec.get("began"), (int, float)) \
                or isinstance(rec["began"], bool) or p in sampled and _ticks(sampled[p]) not in (None, ticks):
            return None
        mine, image = (ticks, rec.get("image")) if mine is None else (mine, image)
        p, child, steps = rec.get("ppid"), ticks, steps + 1
        if not _num(p) or p <= 1:
            return None
    return None


def held_now(members, records, sampled, own=(), trees=None):
    """({pid: (its start in ticks, whose it is)}, how many were left out for want of a start that shows them): every
    process that the watch's own record shows to be in a tree that is an agent's for a refusal (tree_class and
    TREES_REFUSED: A-1), each parent shown to be itself (A-2). trees: {key: what the watch holds of the tree}; a tree it
    does not hold is not known, and nobody's. own: numbers never held, nor passed through: the product's own (A-9)."""
    held, unsure = {}, 0
    trees = trees or {}
    classes = {row[0]: tree_class(trees.get(row[0])) for rows in members.values() for row in rows}
    for pid in set(members) | set(records):
        if not _num(pid) or pid <= 1 or pid in own:
            continue
        got = _held(pid, members, records, sampled, classes, own)
        if got is None:
            by = place(pid, None, None, None, members, records, sampled)
            unsure += 1 if by[0] == AGENT and classes[by[1]] in TREES_REFUSED else 0
            continue
        held[pid] = (got[3], {"tree": list(got[0][:3]), "image": got[2], "depth": got[1]})
    return held, unsure


def aside_now(members, trees):
    """A-1: {pid: its start in ticks, or None} of the roots of the trees that a person sits at (TREES_ASIDE): what is
    below one is let go, whoever began it."""
    keys = {row[0] for rows in members.values() for row in rows}
    roots = sorted((key[0], _ticks(key[2])) for key in keys if _num(key[0]) and tree_class((trees or {}).get(key)) in
                   TREES_ASIDE)
    return dict(roots[:ASIDE_MAX])


def held_line(held, own=(), aside=None, left=None):
    """`held ` and the record as JSON: {"trees": [whose root], "held": [[pid, start, its tree, depth, image], ...],
    "past": how many are left out}, at most PLACES_BYTES_MAX bytes, the nearest to their tree's root first. P13.5: with
    `left`, the seconds it may be believed for (A-9), it holds too the product's own numbers ("own") and the roots of
    the trees set aside ("aside": [[pid, start or None], ...])."""
    beside = {} if left is None else {"own": sorted(own)[:ASIDE_MAX], "aside": sorted(
        [pid, start] for pid, start in (aside or {}).items())[:ASIDE_MAX], "left": round(max(0.0, left), 3)}
    trees, rows, size = [], [], len(HELD_WORD) + 64 + len(json.dumps(beside))
    ordered = sorted(held.items(), key=lambda x: (x[1][1]["depth"], x[0]))
    for pid, (start, by) in ordered:
        row = [pid, start, trees.index(by["tree"]) if by["tree"] in trees else len(trees), by["depth"], by["image"]]
        cost = len(json.dumps(row, ensure_ascii=True)) + 2
        cost += len(json.dumps(by["tree"], ensure_ascii=True)) + 2 if row[2] == len(trees) else 0
        if size + cost > PLACES_BYTES_MAX or len(rows) >= HELD_MAX:
            break
        size += cost
        trees += [by["tree"]] if row[2] == len(trees) else []
        rows.append(row)
    return "%s%s\n" % (HELD_WORD, json.dumps(dict(beside, trees=trees, held=rows, past=len(ordered) - len(rows)),
                                             ensure_ascii=True, sort_keys=True))


BESIDE_KEYS = ("own", "aside", "left")


def _beside_ok(doc):
    if not any(k in doc for k in BESIDE_KEYS):
        return True
    return (all(k in doc for k in BESIDE_KEYS) and isinstance(doc["own"], list) and all(_num(x) for x in doc["own"])
            and isinstance(doc["aside"], list) and all(isinstance(x, list) and len(x) == 2 and _num(x[0]) and (
                x[1] is None or _num(x[1])) for x in doc["aside"])
            and isinstance(doc["left"], (int, float)) and not isinstance(doc["left"], bool) and doc["left"] >= 0)


def read_beside(line):
    """P13.5: (the product's own numbers, {pid: start or None} of the ones set aside, the seconds the record may be
    believed for) of a line read_held took, or None where it holds none."""
    doc = json.loads(line[len(HELD_WORD):])
    return (doc["own"], {pid: start for pid, start in doc["aside"]}, doc["left"]) if "left" in doc else None


def read_held(line):
    """({pid: (start, whose)}, how many were left out) of held_line's line, or None where it is not of its form."""
    try:
        doc = json.loads(line[len(HELD_WORD):])
    except (ValueError, RecursionError):
        return None
    if not isinstance(doc, dict) or set(doc) - set(BESIDE_KEYS) != {"trees", "held", "past"} or not _num(
            doc["past"]) or not all(isinstance(doc[k], list) for k in ("trees", "held")) or not _beside_ok(doc):
        return None
    out = {}
    for row in doc["held"]:
        if not (isinstance(row, list) and len(row) == 5 and all(_num(x) for x in row[:4])
                and row[2] < len(doc["trees"])):
            return None
        by = {"tree": doc["trees"][row[2]], "image": row[4], "depth": row[3]}
        if not by_ok(by):
            return None
        out[row[0]] = (row[1], by)
    return out, doc["past"]


def tree_words(by):
    """An agent's tree in words, by its root: its program and its number."""
    return "%s (pid %d)" % (words(by["tree"][1] or "a program not known", 80), by["tree"][0])


# --- the line (decision 2) ------------------------------------------------------------------------------------------
TOOL = "file"
SOURCE = "os"
CWD = "host"      # no working directory is read for a reach: the host lines' word (raqib/host.py CWD)


def iso_ms(seconds):
    moment = datetime.datetime.fromtimestamp(seconds, tz=datetime.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


def reach_time(reach):
    """The wall seconds of a reach's `at`, or None."""
    try:
        return datetime.datetime.strptime(reach["at"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(
            tzinfo=datetime.timezone.utc).timestamp()
    except (KeyError, TypeError, ValueError):
        return None


NAMES_KEPT = "kept on the machine"   # P4.3 (E-2): a line's input_meta.names where the names inside may not leave
# P4.3b (G-3): the line's image where names are kept and the program that reached lies inside the place, or where
# whether it does is not known: its name is a name inside the place, kept as the path is
IMAGE_KEPT = "(its program's name kept on the machine: %s)"
IMAGE_WHY = {PROGRAM_INSIDE: "it lies inside the place", PROGRAM_UNKNOWN: "whether it lies inside the place is not known"}


def names_leave(reach):
    """P4.3 (ADR-0014 E-2): whether the names inside the reach's place may leave the machine - only where its place
    said so (the feed's "leave"); a reach that does not say it is one whose names may not (the careful default)."""
    return reach.get("leave") is True


def line_pair(sid, seq, reach, placed, image=None, depth=None, unplaced=None, extra=None):
    """The two lines (pre, post) of one reach, as the engine's os file lines are (raqib/hooks/os_sysmon.py: one seq,
    tool file, source os, the path redacted as the hook redacts it and only its hash beside it): input_meta {"path",
    "label", "done" (words joined by ", "), "kind", "pid", "placed", "image", "depth", "time_from": "read"} - and
    "unplaced", why, on a reach not placed. The time is when the helper read the event (the kernel's event has
    none). P4.2: a reach of Windows carries its own time_from ("logged": the Security log's time of the event) and
    the program its event names (its "image"), the line's image where the placing gives none. P4.3 (ADR-0014 E-2):
    where the names inside the place may not leave the machine (names_leave), the line holds no path, nor anything
    made from it - no digest, no length, no last part: input_meta.names says NAMES_KEPT; P4.3b (G-2) input_sha256 is
    the digest of the line's own place in its tree's record (its session and its seq) and its label, so that one
    reach is one act; (G-3) the program's name is held back (IMAGE_KEPT) where the program lies inside the place, or
    where that is not known. The whole reach is kept in the watch's own record (raqib/host.py). P13.4: a refusal's line
    says the agent's tree it was refused by (input_meta.refused_tree), and its post that it was not done (ok false)."""
    from raqib.hooks import common
    at = reach_time(reach)
    leave = names_leave(reach)
    meta = {"label": reach["label"], "done": ", ".join(reach["done"]),
            "kind": reach["kind"], "pid": reach["pid"], "placed": bool(placed),
            "image": image if image is not None else reach.get("image"), "time_from": reach.get("time_from") or "read"}
    if leave:
        meta["path"] = common.redact(reach["path"])
    else:
        meta["names"] = NAMES_KEPT
        program = reach.get("program") if reach.get("program") in PROGRAMS else PROGRAM_UNKNOWN
        if program != PROGRAM_OUTSIDE and meta["image"] is not None:   # G-3: its name is a name inside the place
            meta["image"] = IMAGE_KEPT % IMAGE_WHY[program]
    if placed:
        meta["depth"] = depth
    else:
        meta["unplaced"] = unplaced
    refused = by_ok(reach.get("refused"))   # P13.4 (ADR-0027 decision 6): the tree it was refused by, and not done
    if refused:
        meta["refused_tree"] = tree_words(reach["refused"])
    if extra:
        meta.update(extra)
    # P4.3b (G-2): where names are kept, one reach is one act by what its line holds of itself - its place in its
    # tree's record (its session and its seq) - whatever its file and the instant it was read in
    digest = common.canonical_sha256({"path": reach["path"]}) if leave else common.canonical_sha256({
        "session_id": sid, "seq": seq, "label": reach["label"], "names": NAMES_KEPT})
    base = {"ts": iso_ms(at) if at is not None else reach["at"], "seq": seq, "session_id": sid, "cwd": CWD,
            "source": SOURCE, "tool": TOOL, "input_sha256": digest}
    return [dict(base, phase="pre", input_meta=dict(meta)),
            dict(base, phase="post", input_meta=dict(meta), output_meta={}, ok=not refused)]


if __name__ == "__main__":
    sys.exit(main())
