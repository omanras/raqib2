# Refusing an open on Linux: what the kernel gives, measured first (P13.1, P13.2, ADR-0026; 2026-12-23)

A measure and no design. The kernel's permission events on opens and on reads (fanotify, a listener of root's) were
measured on the rig by `tests/measure_refusal.py`, inside a folder the script made itself, with children of its own.
Nothing of the product was changed and nothing of the product refuses anything (D-1).

This paper is written from one run (Amendment A-6). What the script printed is kept beside it, as it was printed:
`docs/measurements/2026-12-23-refusing-an-open.txt`. Every number here is in that file; where a line says "read by
hand" it holds a word and no number, and the file does not hold it.

The script that printed it is the one P13.2's commit holds, unchanged between that run and that commit. P13.3 changed
the script's ends and its words since (Amendment B) - more signals met as a hang-up is, two narrow moments of its end
closed, and what it says and does where a watch is refused - and no measure: none was run again, and the kept run stands
(B-4). The script of today would print the same lines of the same run, but that a watch refused, which this run did not
meet, is said in other words and ends the run.

The first writing of this paper (P13.1) rested on two earlier runs, of the script
as it was then: their numbers, some of which ADR-0026's Amendment A quotes, stand in that task's commit and not here.

## The machine and the run

- A virtual machine: Linux 6.18.44-fc-v5705, x86_64, 2 processors, 7.8 GiB of memory; Python 3.13.18 (as printed). The
  kernel is no distribution's own: it is the one the virtual machine is given.
- Read by hand: the script's folder lay on ext4, and the machine says of itself that it is both a virtual machine
  (kvm) and a container (docker); how that bears on the numbers is NOT known.
- Run as root with the system's own Python, once, the smallest check first and then the whole, no gate and no other
  heavy run beside it:

      python3 tests/measure_refusal.py first
      python3 tests/measure_refusal.py all

  The bounds were the script's defaults, printed at the head of each: 20000 opens for each cost, five times each case,
  20 seconds at most for a listening, one second for a listener stuck on purpose. Read by hand: each run ended as one
  that was not stopped does (the script does not print how it ended, but where it was stopped).
- The system's own settings of a listener, read and not measured (A-4): 16384 events for a queue, 128 listeners and
  68109 watches for a user.
- The rails, as printed by the whole: 77 listenings, 65 ended by themselves and 12 by the guard (the cases meant to be
  ended by it), none by its timer and none by a fault; events of processes that were not the script's own: 0, counted in
  65 of the 77 (a listening its guard ends cannot say its count); the script's folder removed, nothing of it left.

## (a) An open refused

- The child whose opens the listener refuses is told EPERM ("operation not permitted"), 1000 of 1000; beside it the
  child whose opens it allows opened the same file 1000 of 1000. The refusal is by process, not by file.
- On opening alone: an open for writing that would empty the file, refused, left the file's content as it was - read
  whole after each such open and compared, 5 of 5.
- On opening alone: an open that would make a new file, refused: the child is told EPERM, and the new file is there all
  the same, empty, 5 of 5. A refusal of the open is not a refusal of the making.
- On reading: 1000 refused of 1000 and 1000 allowed of 1000.

## (b) What an event carries

- The opener's own process number, 1000 of 1000, on opening and on reading.
- Before the answer was given, its program and its parents up to the first process (6 of them here) were read from
  /proc, 1000 of 1000, on opening and on reading. That reading took, at the median, 61.0 us on opening and 59.7 us on
  reading; the slowest hundredth from 118.1 us and from 111.5 us (1000 events each).
- The opener ended and its parent not yet told: its name and its start are still read, 5 of 5, its program is not,
  0 of 5. The opener gone: nothing of it is read, 0 of 5. The same on reading.
- On opening alone: the number given to another child, after 32375 children made one after another (1 of 1): /proc then
  shows a program under the number, and it is the other's. The start of the process is another than the opener's: seen.
  So a number read late can name a stranger, and the start tells them apart.
- Asked for at the listener's opening, the kernel gives a handle of the process with the event, 5 of 5, on opening and
  on reading. It said that the opener had ended, 5 of 5; and still said so when the number was another's, 1 of 1, on
  opening alone.

## (c) What an allowed open costs

20000 of each, in 5 rounds taken in turn; microseconds; the open alone, or a read alone. The listener was asked about
every one where it watched (20000 of 20000) and about none where it did not.

| | median | slowest hundredth, from | slowest |
|---|---|---|---|
| opening, no listener | 0.8 | 1.3 | 52.4 |
| opening, a listener that allows at once | 34.2 | 68.0 | 1251.8 |
| opening, a listener that reads the program and its parents first | 98.4 | 196.5 | 1658.6 |
| opening a file of a folder beside, not watched, the listener on | 0.6 | 1.2 | 61.8 |
| reading, no listener | 0.4 | 0.7 | 40.8 |
| reading, a listener that allows at once | 31.3 | 61.1 | 423.7 |
| reading, a listener that reads the program and its parents first | 95.4 | 159.1 | 2350.8 |
| reading a file of a folder beside, not watched, the listener on | 0.4 | 0.7 | 41.2 |

The listener is this script's, in Python, with one child asking at a time: a listener in another language, and many
programs asking at once, are NOT measured. An event on reading comes at each read and not once a file: every one of
the 20000 reads, by one handle in each round, was asked about.

## (d) An open that waits

| | on opening | on reading |
|---|---|---|
| the listener closes its handle: the child goes on after | 0.3 to 0.4 ms | 0.2 to 0.4 ms |
| the listener never answers and its guard ends it: after | 1250.7 to 1251.2 ms | 1250.2 to 1250.9 ms |
| the listener stuck for 1.00 s, then allowing: after | 1002.0 to 1002.2 ms | 1001.2 to 1002.3 ms |
| a child that waits ended by a signal: gone after | 0.4 to 0.6 ms | 0.4 to 0.6 ms |
| a process that is none of the listener's children, meanwhile: after | 0.1 to 0.3 ms | 0.1 to 0.2 ms |

- In each of the first three the child's open, or read, then succeeds, 5 of 5, and in the first two the next one, with
  no listener, succeeds with nobody asked, 5 of 5. So a listener that ends or is ended lets everything open, and one
  that is stuck holds whoever waits on it for as long as it is stuck. Nothing of the kernel's cut a wait short within
  these bounds; whether anything would later is NOT measured.
- Of a child ended while it waited nothing of its program is read after that, 0 of 5, and the late answer for it is
  taken without an error, 5 of 5, on opening and on reading: the listener is not told by its answer that nobody was
  there.

## (e) The listener's own opens

- They come back to it as events: 100 of 100 opens, and 100 of 100 reads. A listener with one thread that opened a
  file it watches would wait on itself (inferred: here a second thread opened and the first answered).
- Reads by the handle an event itself brings do not come back: 0 of 100.

## (f) What the queue and the watches are bounded by

On opening alone, but for the filling of the queue, which was of the closing of files, an event nobody waits on.

- The queue of the script's own listener held 16384 events, as its setting says: 17000 were made with none read, 16384
  were told of afterwards, with the queue's own word that it overflowed, 1 of 1.
- An open of a watched file while the queue was full was let go at once, 5 of 5, and the listener was never asked
  about it, 0 of 5. The one trace is the word that the queue overflowed, which names no file and no count. The queue
  read empty, the next opens were asked about again, 5 of 5.
- Watches: 1000 folders asked for by one listener, 1000 held, none refused. The bound of the watches, and that of the
  listeners, is read above and was not reached in this run: that would take what other listeners of the machine may need
  (A-4). Where others hold nearly all of it a tenth asked for may reach it: a watch is then refused, and the script asks
  for no more (B-3).

## (g) The event on reading, beside the one on opening

Measured on both, and alike: a refusal and an allowance by process (a); the number, the program and the parents before
the answer, and the handle of the process (b); every wait of (d); the listener's own coming back (e). Its cost is at
each read (c), and it does not reach every handle (below). Measured on opening alone, and so NOT measured for reading:
the two cases of writing in (a), the number given to another child in (b), and the whole of (f).

## What it could not see (decision 5)

Five rounds, each case made new in each; "an event came" is of the opening or the reading named. The two lines that
hold the count honest: a file of the folder by its own name, opening and reading, an event came 5 of 5; and the file
of the second case below, opened anew once its folder was watched, 5 of 5.

- NOT SEEN: content read by a handle opened before the listening began. No event came of its reading, 0 of 5.
- NOT SEEN: content read by a handle opened while the listener was already at work on another folder, before this
  folder's watch began. No event came of its reading, 0 of 5. The reason is NOT measured.
- NOT SEEN: a file reached by a second name outside the watched folder: its opening 0 of 5, its reading 0 of 5.
- NOT SEEN: a file moved out of the folder: its opening 0 of 5, its reading 0 of 5.
- SEEN: a file made new in the folder after the watch began: its opening 5 of 5, its reading 5 of 5.
- NOT SEEN: a file in a folder made new inside the watched one: its opening 0 of 5, its reading 0 of 5. A watch
  reaches the folder's own entries and no deeper.
- NOT SEEN: a file's content mapped in memory: its opening was seen, 5 of 5; its mapping 0 of 5 and its reading in
  memory 0 of 5. After the opening nothing more is told.
- SEEN IN PART: content read by a handle another program gave: the giver's opening was seen, 5 of 5; the taking of the
  handle was not, 0 of 5; the taker's reading was, 5 of 5. On opening alone, the taker is not seen at all.

## The kernel's security hooks

Read by hand and not printed by the script, as decision 2 asks for the record alone: the running kernel's own
configuration says that it is built with the hooks a program may be loaded at (`CONFIG_BPF_LSM`), and names them in the
list it starts with. Whether they are on in the running kernel was not read. Nothing was loaded, and nothing about them
is measured.

## NOT measured

- A distribution's own kernel; every number and every seen / not seen here is this one kernel's.
- The commander's Linux test machine: the field's word of decision 7, by the same script, in Amendment A-7's order.
- A container or another mount namespace: what a listener outside is told of an opener inside, and the reverse.
- A network file system; and any file system but the one the script's folder lay on.
- The kernel's security hooks; macOS.
- For an event on reading: an open for writing refused, a making refused, the opener's number given to another, the
  queue full, the count of watches (each was measured on opening alone).
- Beside decision 6's list: a program run from a watched folder; many openers at once; a listener not in Python; an
  opener with many threads; two listeners on one folder; a watch of a mount or of a whole file system (the rails
  forbid it); the bounds of the watches and of the listeners, which are read and not reached; a wait longer than two
  seconds; a second run of this same script, to say how the numbers move from one to the next.
