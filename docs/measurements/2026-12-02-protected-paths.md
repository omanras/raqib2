# Protected paths: what Linux and Windows tell of who reached a path (measured 2026-12-02)

The Table, 2026-12-02. For docs/specs/PROTECTED-PATHS.md and ADR-0014. Read on GitHub's throwaway machines by
two probes on the measuring branch (`tools/probe_paths_linux.py`, `tools/probe_paths_windows.py`; never merged),
each run once. The machines' names, their users' and their paths are not written here. One machine of each
system, one file system each: said as that and no more.

## Linux (kernel 7.0.0, ext4, the probe as root): fanotify

- A mark on a folder, with its children, told of a child process that read a file of the folder (open and
  access) and of one that wrote it (open, modify, close after writing), each with the process's number.
- The same mark told NOTHING of a file read in a folder inside the marked one: a mark on a folder reaches its
  own entries and no deeper.
- A mark on the whole file system told of the file in the folder inside (with its path, read through the event's
  own descriptor), and of everything else opened on that file system: 23 events in three seconds on an idle
  machine, one of them the probe's.
- A mark that tells by name told of a file made, renamed and removed in the folder, each with the process's
  number; these events carry no descriptor of the file.
- The process: where the events were read while the process lived, its entry under /proc was there. Where a
  short program (the system's `cat`) had ended before the events were read, a second later, the events still
  named its number and nothing of it could be read any more.
- Asked before an open (the mechanism of decision D-7; read, not built): the service's answer refused one
  process's open - the process was told "operation not permitted" - and allowed another's of the same file. An
  open nobody answered was still waiting after three seconds; when the service's descriptor was closed the open
  went through.

## Windows (Server 2025, build 26100, the probe as the built-in administrator): the audit of the file system

- The audit policy's subcategory "File System" was off as the machine came. Turned on, with one audit entry on a
  folder (for everybody: read, write, append, delete; inherited by what is in it), the Security log told, as
  events 4663, of a child process that read a file made after the entry, a file that was there before it, and a
  file of a folder inside; that wrote a file; that renamed and removed one (told as delete, twice, and a write
  to the folder); and that only listed the folder (told as a read of the folder).
- Each event named the process's number and its program. A short program of the system (`cmd /c type`) that had
  ended was named as well: the log keeps the name.
- The events were read from the log about one second after the child ended (the probe looks twice a second); no
  shorter time was measured.
- Of the log's newest four hundred file events, 12 named the probe's folder and 58 another place: with the
  subcategory on, the system itself writes file events that are not the folder's.

## Not measured

- Any other kernel, file system or version of Windows; a network share; a folder with many thousands of folders
  inside (how many marks one service may hold); a file opened in a folder made a moment before, before its own
  mark could be set; how fast a service must read to find a short process still there; a machine under load; an
  organisation's own audit policy laid over ours; the Security log filling or turning over; the cost to the
  machine of either way. Nothing of macOS (D-18). No AI agent was run: the children were the probe's own.
