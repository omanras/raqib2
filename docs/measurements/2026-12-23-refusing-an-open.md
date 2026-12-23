# Refusing an open on Linux: what the kernel gives, measured first (P13.1, ADR-0026; 2026-12-23)

A measure and no design. The kernel's permission events on opens and on reads (fanotify, a listener of root's) were
measured on the rig by `tests/measure_refusal.py`, inside a folder the script made itself, with children of its own.
Nothing of the product was changed and nothing of the product refuses anything (D-1). Every number of this paper was
printed by the script as committed, except where a line says "read by hand".

## The machine and the runs

- A virtual machine: Linux 6.18.44-fc-v5705, x86_64, 2 processors, 7.8 GiB of memory; Python 3.13.18 (as the script
  printed them). The kernel is no distribution's own: it is the one the virtual machine is given.
- Read by hand: the script's folder lay on ext4, and a container's marks are on the machine (`systemd-detect-virt`
  says `kvm`, and `docker` for a container); how that bears on the numbers is NOT known.
- The command, run as root, twice, one after the other, no gate and no other heavy run beside it:

      python3 tests/measure_refusal.py all

  Its bounds were its defaults: 20000 opens for each cost, five times each case, 20 seconds at most for a listening,
  one second for a listener stuck on purpose. Before it, `python3 tests/measure_refusal.py first` with the smallest
  counts: a child that waited was let go when its listener ended. Each run ended 0.
- The numbers below are the first run's; where the second printed another median it stands after it in brackets.
  Every seen / not seen was the same in both. The first run's whole output is at the end.
- The rails, as printed by both runs: 75 listenings, 64 ended by themselves and 11 by the guard (all 11 the cases
  meant to be ended by it), none by a fault; events of processes that were not the script's own: 0, counted in 64 of
  the 75 (a listening its guard ends cannot say its count); the script's folder removed, nothing of it left.

## (a) An open refused

- The child whose opens the listener refuses is told EPERM ("operation not permitted"), 1000 of 1000; beside it the
  child whose opens it allows opened the same file 1000 of 1000. The refusal is by process, not by file.
- An open for writing that would empty the file, refused: the content was kept, 5 of 5.
- An open that would make a new file, refused: the child is told EPERM, and the new file is there all the same,
  empty, 5 of 5. A refusal of the open is not a refusal of the making.
- On reading: the same, 1000 refused of 1000 and 1000 allowed of 1000.

## (b) What an event carries

- The opener's own process number, 1000 of 1000, on opening and on reading.
- Before the answer was given, its program and its parents up to the first process (7 of them here) were read from
  /proc, 1000 of 1000. That reading took, at the median, 53.6 us [78.1] on opening and 88.0 us [66.4] on reading; the
  slowest hundredth from 249.8 us [131.3] and from 160.8 us [140.0] (1000 events each).
- The opener ended and its parent not yet told: its name and its start are still read, 5 of 5, its program is not,
  0 of 5. The opener gone: nothing of it is read, 0 of 5.
- The number given to another child (after 32373 children made one after another [32374]; 1 of 1): /proc then shows a
  program under the number, and it is the other's. The start of the process is another than the opener's: seen. So a
  number read late can name a stranger, and the start tells them apart.
- Asked for at the listener's opening, the kernel gives a handle of the process with the event, 5 of 5, on opening
  and on reading. It said that the opener had ended, 5 of 5, and still said so when the number was another's, 1 of 1.

## (c) What an allowed open costs

20000 of each, in five rounds taken in turn; microseconds; the open alone, or a read of 4096 bytes alone. The listener
was asked about every one where it watched (20000 of 20000) and about none where it did not.

| | median | slowest hundredth, from | slowest |
|---|---|---|---|
| opening, no listener | 0.8 [0.8] | 1.3 [1.2] | 54.9 [83.9] |
| opening, a listener that allows at once | 37.2 [35.4] | 78.4 [76.6] | 2007.4 [2464.3] |
| opening, a listener that reads the program and its parents first | 126.4 [108.7] | 324.8 [268.2] | 2351.3 [3511.7] |
| opening a file of a folder beside, not watched, the listener on | 0.8 [0.6] | 1.3 [1.2] | 90.1 [248.2] |
| reading, no listener | 0.5 [0.5] | 1.0 [0.7] | 119.4 [35.1] |
| reading, a listener that allows at once | 35.6 [35.6] | 80.4 [74.6] | 2865.6 [2307.1] |
| reading, a listener that reads the program and its parents first | 121.4 [116.7] | 264.3 [234.6] | 3768.1 [3576.2] |
| reading a file of a folder beside, not watched, the listener on | 0.5 [0.5] | 0.8 [0.9] | 45.2 [49.0] |

The listener is this script's, in Python, with one child asking at a time: a listener in another language, and many
programs asking at once, are NOT measured. An event on reading comes at each read and not once a file: every one of
the 20000 reads by one handle was asked about.

## (d) An open that waits

- The listener closes its handle while a child waits: the child's open is let go and succeeds, 5 of 5, within 0.3 to
  0.4 ms. The next open, with no listener, succeeds with nobody asked, 5 of 5.
- The listener never answers and its guard ends it (bound: 1.25 s): the child waits for the whole of it, 1250.5 to
  1251.1 ms, and its open then succeeds, 5 of 5. So a listener that ends or is ended lets everything open.
- The listener stuck for one second, then allowing: the child waits 1002.1 to 1002.4 ms and its open succeeds, 5 of 5.
  Nothing of the kernel's cut the wait short within these bounds; whether anything would later is NOT measured.
- A child that waits can be ended by a signal while the listener is stuck: gone after 0.4 to 0.9 ms, 5 of 5. Nothing
  of its program is read after that, 0 of 5, and the late answer for it is taken without an error, 5 of 5: the
  listener is not told by its answer that nobody was there.
- On reading: the same in each case, 5 of 5, with waits of 0.2 to 0.5 ms, 1250.1 to 1250.7 ms and 1002.0 to 1002.1 ms.

## (e) The listener's own opens

- They come back to it as events: 100 of 100 opens, and 100 of 100 reads. A listener with one thread that opened a
  file it watches would wait on itself (inferred: here a second thread opened and the first answered).
- Reads by the handle an event itself brings do not come back: 0 of 100.

## (f) What the queue and the watches are bounded by

- The queue held 16384 events: 17000 were made with none read, 16384 were told of afterwards, with the queue's own
  word that it overflowed, 1 of 1.
- An open of a watched file while the queue was full was let go at once, 5 of 5, and the listener was never asked
  about it, 0 of 5. The one trace is the word that the queue overflowed. The queue read empty, the next opens were
  asked about again, 5 of 5.
- Watches: 1000 folders asked for by one listener, 1000 held, none refused. The bound itself is NOT measured (the
  script's rails keep it from reading the system's own settings and from taking all that root may have: the
  questions file, q-1).

## (g) The event on reading, beside the one on opening

It is said in each part above. In short: refused, carried, waiting and coming back as the one on opening does; its
cost is at each read; and it does not reach every handle (below).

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
  handle was not, 0 of 5; the taker's reading was, 5 of 5, under the taker's own number. On opening alone, the taker
  is not seen at all.

## The kernel's security hooks

Read by hand and not printed by the script, as decision 2 asks for the record alone: the running kernel's own
configuration holds `CONFIG_BPF_LSM=y`, and `bpf` stands last in its `CONFIG_LSM` list, so it is built with the hooks
a program may be loaded at. Whether they are on in the running kernel was not read (the file system that would say it
is not mounted). Nothing was loaded, and nothing about them is measured.

## NOT measured

- A distribution's own kernel; every number and every seen / not seen here is this one kernel's.
- The commander's Linux test machine: the field's word of decision 7, by the same command.
- A container or another mount namespace: what a listener outside is told of an opener inside, and the reverse.
- A network file system; and any file system but the one the script's folder lay on.
- The kernel's security hooks; macOS.
- Beside decision 6's list: a program run from a watched folder; many openers at once; a listener not in Python; an
  opener with many threads; two listeners on one folder; a watch of a mount or of a whole file system (the rails
  forbid it); the bound of watches; a wait longer than two seconds.

## The first run, as printed

The script's own lines, broken for width only.

```
the machine: Linux 6.18.44-fc-v5705, x86_64; 2 processors; 7.8 GiB of memory; Python 3.13.18
the bounds: --forks 40000, --opens 20000, --queue 17000, --seconds 20.0, --stuck 1.0, --times 5, --watches 1000
(d) opening: one waits and the listener closes its handle: told done 1 after 0.3 to 0.3 ms; the next one, with no
    listener: told done 1 after 0.0 to 0.0 ms (1 of each)
(d) opening: one waits and the guard ends the listener: told done 1 after 1250.7 to 1250.7 ms; the next one, with
    no listener: told done 1 after 0.0 to 0.0 ms (1 of each)
(a) opening: a child the listener answers `refused`: told EPERM 1000 (of 1000)
(a) opening: a child the listener answers `allowed`: told done 1000 (of 1000)
(a) opening: events of the two children: 2000
(a) reading: a child the listener answers `refused`: told EPERM 1000 (of 1000)
(a) reading: a child the listener answers `allowed`: told done 1000 (of 1000)
(a) reading: events of the two children: 2000
(a) opening: an open for writing that would empty the file, refused: told EPERM 5 after 0.1 to 0.3 ms; the file's
    content is kept: seen (5 of 5)
(a) opening: an open that would make a new file, refused: told EPERM 5 after 0.1 to 0.1 ms; the new file is there
    all the same, empty: seen (5 of 5)
(b) opening: events that carry the child's own process number: 1000 of 1000; read before the answer was given: its
    program 1000 of 1000, its parents up to the first process 1000 of 1000 (7 parents)
(b) opening: that reading of /proc took: median 53.6 us, slowest hundredth from 249.8 us (1000 events)
(b) opening: the opener ended, its parent not yet told: its program not seen (0 of 5), its name seen (5 of 5), its
    start seen (5 of 5)
(b) opening: the opener gone: its program not seen (0 of 5), its name not seen (0 of 5), its start not seen (0 of
    5)
(b) opening: a handle of the process came with the event: seen (5 of 5); it says that the opener ended: seen (5 of
    5)
(b) the opener's number given to another child, after 32373 made: a program is read under the number: seen (1 of
    1); its start is another than the opener's: seen (1 of 1); the event's handle of the process still says ended:
    seen (1 of 1)
(b) reading: events that carry the child's own process number: 1000 of 1000; read before the answer was given: its
    program 1000 of 1000, its parents up to the first process 1000 of 1000 (7 parents)
(b) reading: that reading of /proc took: median 88.0 us, slowest hundredth from 160.8 us (1000 events)
(b) reading: the opener ended, its parent not yet told: its program not seen (0 of 5), its name seen (5 of 5), its
    start seen (5 of 5)
(b) reading: the opener gone: its program not seen (0 of 5), its name not seen (0 of 5), its start not seen (0 of
    5)
(b) reading: a handle of the process came with the event: seen (5 of 5); it says that the opener ended: seen (5 of
    5)
(c) opening, no listener: median 0.8 us, slowest hundredth from 1.3 us, slowest 54.9 us (20000, in 5 rounds; the
    listener was asked 0 times)
(c) opening, a listener that allows at once: median 37.2 us, slowest hundredth from 78.4 us, slowest 2007.4 us
    (20000, in 5 rounds; the listener was asked 20000 times)
(c) opening, a listener that reads the program and its parents, then allows: median 126.4 us, slowest hundredth
    from 324.8 us, slowest 2351.3 us (20000, in 5 rounds; the listener was asked 20000 times)
(c) opening, the same listener, the file in a folder beside, not watched: median 0.8 us, slowest hundredth from
    1.3 us, slowest 90.1 us (20000, in 5 rounds; the listener was asked 0 times)
(c) reading, no listener: median 0.5 us, slowest hundredth from 1.0 us, slowest 119.4 us (20000, in 5 rounds; the
    listener was asked 0 times)
(c) reading, a listener that allows at once: median 35.6 us, slowest hundredth from 80.4 us, slowest 2865.6 us
    (20000, in 5 rounds; the listener was asked 20000 times)
(c) reading, a listener that reads the program and its parents, then allows: median 121.4 us, slowest hundredth
    from 264.3 us, slowest 3768.1 us (20000, in 5 rounds; the listener was asked 20000 times)
(c) reading, the same listener, the file in a folder beside, not watched: median 0.5 us, slowest hundredth from
    0.8 us, slowest 45.2 us (20000, in 5 rounds; the listener was asked 0 times)
(d) opening: one waits and the listener closes its handle: told done 5 after 0.3 to 0.4 ms; the next one, with no
    listener: told done 5 after 0.0 to 0.0 ms (5 of each)
(d) opening: one waits and the guard ends the listener: told done 5 after 1250.5 to 1251.1 ms; the next one, with
    no listener: told done 5 after 0.0 to 0.0 ms (5 of each)
(d) reading: one waits and the listener closes its handle: told done 5 after 0.2 to 0.5 ms; the next one, with no
    listener: told done 5 after 0.0 to 0.0 ms (5 of each)
(d) reading: one waits and the guard ends the listener: told done 5 after 1250.1 to 1250.7 ms; the next one, with
    no listener: told done 5 after 0.0 to 0.1 ms (5 of each)
(d) opening: the listener stuck for 1.00 s, then it allows: the child is told done 5 after 1002.1 to 1002.4 ms;
    the listener's answer was taken: seen (5 of 5)
(d) opening: a child that waits is ended by a signal, the listener still stuck: gone after 0.4 to 0.9 ms; its
    program read after that: not seen (0 of 5); the listener's late answer for it: taken 5
(d) opening: a process that is not one of the listener's children, meanwhile: told done 5 after 0.1 to 0.2 ms
(d) reading: the listener stuck for 1.00 s, then it allows: the child is told done 5 after 1002.0 to 1002.1 ms;
    the listener's answer was taken: seen (5 of 5)
(d) reading: a child that waits is ended by a signal, the listener still stuck: gone after 0.5 to 1.6 ms; its
    program read after that: not seen (0 of 5); the listener's late answer for it: taken 5
(d) reading: a process that is not one of the listener's children, meanwhile: told done 5 after 0.1 to 0.2 ms
(e) the listener's own opens of a watched file come back to it: seen (100 of 100); its own reads: seen (100 of
    100)
(e) its reads by the handle an event brought come back to it: not seen (0 of 100)
(f) the queue: 17000 events made and none read; told of afterwards: 16384, and the queue's own word that it
    overflowed: seen (1 of 1)
(f) an open of a watched file while the queue is full: told done 5 after 0.0 to 0.0 ms; the listener was asked
    about it: not seen (0 of 5)
(f) an open after it, the queue read empty: told done 5 after 0.0 to 0.3 ms; the listener was asked about it: seen
    (5 of 5)
(f) watches asked for by one listener: 1000; held: 1000; refused: none. The bound itself is NOT measured
(5) a file of the folder, by its own name: its opening seen (5 of 5); its reading seen (5 of 5)
(5) by a handle opened before any listening began: its reading not seen (0 of 5)
(5) by a handle opened while the listener watched another folder alone, before the watch of this one: its reading
    not seen (0 of 5)
(5) the same file, opened anew after that watch: its opening seen (5 of 5); its reading seen (5 of 5)
(5) by a second name of the file, outside the folder: its opening not seen (0 of 5); its reading not seen (0 of 5)
(5) a file moved out of the folder: its opening not seen (0 of 5); its reading not seen (0 of 5)
(5) a file made new in the folder after the watch began: its opening seen (5 of 5); its reading seen (5 of 5)
(5) a file in a folder made new in it: its opening not seen (0 of 5); its reading not seen (0 of 5)
(5) a file's content mapped in memory: its opening seen (5 of 5); its mapping not seen (0 of 5); its reading in
    memory not seen (0 of 5)
(5) by a handle another program gave: the giver's opening seen (5 of 5); its taking not seen (0 of 5); its reading
    by the taker seen (5 of 5)
events of processes not the script's own, let go at once: 0 (counted in 64 of 75 listenings)
listenings ended: 64 by itself, 11 by the guard, 0 by its timer, 0 by a fault
removed: the script's own folder, 1035 folders and 17063 files in it; still there: no
```
