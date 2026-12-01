# GitHub's Windows machine, read for ADR-0010 - 2026-12-01

ADR-0010 decision 8 asks that what the design rests on be measured before it is built. A probe was run by hand
on GitHub's Windows machine (the workflow's run 46571342164, on the branch measure/windows-1, which is never
merged), by the Table. It reads; what it makes is in a temporary folder of its own. What follows is what it
printed, with the machine's and its user's names, the machine's part of a user's SID, hardware addresses and the
probe's own folder masked, lines past 700 characters cut, and the second run's list of imports left out as the
same as the first's.

## What it shows

- The package for embedding, as it comes. python.org's package for x64 at 3.13.17 (its digest is in the first
  line below) runs a folder that holds a `__main__`, finds the code beside it, and runs a child of itself the
  same way. It is isolated by itself: with the environment naming another path and another home, neither is in
  its path, and its flags say isolated and the environment ignored. It has the system's calls (ctypes), TLS
  (OpenSSL 3.5.9, the system's store read: 410 authorities), sockets, threads and the registry. It has no pip,
  no venv and no ensurepip.
- A folder's owner and list. The system's calls give them as text, for a folder and a file, and say 2 for a path
  that is not there. A folder made by an administrator in a temporary place inherits full control for the
  system, administrators and the owner. `icacls` with inheritance cut and the two granted leaves a protected
  list of the system and administrators, with one entry for the owner that is inherit-only and so not in force
  on the folder itself; a file made after has the system and administrators alone.
- The folders above ours. The folder for programs' data lets ordinary users read, and add files and folders. The
  folder for programs lets them read and run, and no more; its owner is the system's installer service.
- Identity. The machine is Windows Server 2025 (10.0.26100), x64. PowerShell's reading of the interfaces took
  3.0 s and of the addresses 1.0 s; `getmac` 0.3 s, with less.

## Not read

python.exe's signature (the probe's command for it was wrong). A Windows for people's machines (10, 11): this
machine is a server. ARM64. Anything as LocalSystem: the probe ran as the runner's administrator. A service:
that is the rig's (ADR-0010 decision 8).

## What it printed

```
- | the probe's own Python | 3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]
A | the package | python-3.13.17-embed-amd64.zip (python.org, under ftp/python/3.13.17/), 11441267 bytes, sha256 9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38
A | its files (34) | LICENSE.txt, _asyncio.pyd, _bz2.pyd, _ctypes.pyd, _decimal.pyd, _elementtree.pyd, _hashlib.pyd, _lzma.pyd, _multiprocessing.pyd, _overlapped.pyd, _queue.pyd, _socket.pyd, _sqlite3.pyd, _ssl.pyd, _uuid.pyd, _wmi.pyd, _zoneinfo.pyd, libcrypto-3.dll, libffi-8.dll, libssl-3.dll, pyexpat.pyd, python.cat, python.exe, python3.dll, python313._pth, python313.dll, python313.zip, pythonw.exe, select.pyd, sqlite3.dll, unicodedata.pyd, vcruntime140.dll, vcruntime140_1.dll, winsound.pyd
A | python313._pth as it comes | 'python313.zip\n.\n\n# Uncomment to run site.main() automatically\n#import site\n'
A | run: the folder, the environment naming another path and home | exit 0 in 0.70s
A |   version | "3.13.17 (tags/v3.13.17:64e080d, Oct 21 2026, 14:08:53) [MSC v.1944 64 bit (AMD64)]"
A |   argv | ["parent"]
A |   executable | "<the probe's folder>\\py\\python.exe"
A |   path | ["<the probe's folder>\\app", "<the probe's folder>\\py\\python313.zip", "<the probe's folder>\\py"]
A |   flags | {"isolated": 1, "ignore_environment": 1, "no_user_site": 0, "safe_path": true, "no_site": 1, "dont_write_bytecode": 0}
A |   prefix | "<the probe's folder>\\py"
A |   cwd | "<the probe's folder>"
A |   beside | "the code beside it was found"
A |   import ctypes | "ok"
A |   import ctypes.wintypes | "ok"
A |   import ssl | "ok"
A |   import socket | "ok"
A |   import hashlib | "ok"
A |   import json | "ok"
A |   import urllib.request | "ok"
A |   import http.client | "ok"
A |   import subprocess | "ok"
A |   import threading | "ok"
A |   import sqlite3 | "ok"
A |   import zipfile | "ok"
A |   import logging | "ok"
A |   import winreg | "ok"
A |   import msvcrt | "ok"
A |   import _overlapped | "ok"
A |   import asyncio | "ok"
A |   import venv | "NO: ModuleNotFoundError(\"No module named 'venv'\")"
A |   import ensurepip | "NO: ModuleNotFoundError(\"No module named 'ensurepip'\")"
A |   import pip | "NO: ModuleNotFoundError(\"No module named 'pip'\")"
A |   ssl | {"library": "OpenSSL 3.5.9 29 Sep 2026", "the system's store": {"x509": 415, "crl": 0, "x509_ca": 410}, "minimum": "771"}
A |   a child run by sys.executable | {"code": 0, "said argv": ["child"]}
A | run: the folder with -I | exit 0 in 0.27s
A |   version | "3.13.17 (tags/v3.13.17:64e080d, Oct 21 2026, 14:08:53) [MSC v.1944 64 bit (AMD64)]"
A |   argv | ["one"]
A |   executable | "<the probe's folder>\\py\\python.exe"
A |   path | ["<the probe's folder>\\app", "<the probe's folder>\\py\\python313.zip", "<the probe's folder>\\py"]
A |   flags | {"isolated": 1, "ignore_environment": 1, "no_user_site": 1, "safe_path": true, "no_site": 1, "dont_write_bytecode": 0}
A |   prefix | "<the probe's folder>\\py"
A |   cwd | "<the probe's folder>"
A |   beside | "the code beside it was found"
A |   ssl | {"library": "OpenSSL 3.5.9 29 Sep 2026", "the system's store": {"x509": 415, "crl": 0, "x509_ca": 410}, "minimum": "771"}
A | python.exe's signature, as the system reads it | not read: the probe's own command was wrong
B | this process is an administrator | True
B | a new folder, as made | ('O:BAG:S-1-5-21-<a machine>-513D:(A;OICIID;FA;;;SY)(A;OICIID;FA;;;BA)(A;OICIID;FA;;;OW)', None)
B | a file in it, as made | ('O:BAG:S-1-5-21-<a machine>-513D:(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;ID;FA;;;OW)', None)
B | icacls: inheritance cut, the system and administrators alone | exit 0 in 0.01s: processed file: <the probe's folder>\place ; Successfully processed 1 files; Failed processing 0 files ;  
B | icacls: the owner set to administrators | exit 0: processed file: <the probe's folder>\place ; processed file: <the probe's folder>\place\a-file ; Successfully processed 2 files; Failed processing 0 files ;  
B | the folder after | ('O:BAG:S-1-5-21-<a machine>-513D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;IO;FA;;;OW)', None)
B | the file made before, after | ('O:BAG:S-1-5-21-<a machine>-513D:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;IOID;FA;;;OW)', None)
B | a file made after | ('O:BAG:S-1-5-21-<a machine>-513D:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)', None)
B | the folder the environment names ProgramData | ('O:SYG:SYD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICIIO;GA;;;CO)(A;OICI;0x1200a9;;;BU)(A;CI;DCLCRPCR;;;BU)', None)
B | the folder the environment names ProgramFiles | ('O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;;FA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;CIIO;GA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;BA)(A;OICIIO;GA;;;BA)(A;;0x1200a9;;;BU)(A;OICIIO;GXGR;;;BU)(A;OICIIO;GA;;;CO)(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)(A;;0x1200a9;;;S-1-15-2-2)(A;OICIIO;GXGR;;;S-1-15-2-2)', None)
B | the folder the environment names SystemRoot | ('O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;;FA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;CIIO;GA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;BA)(A;OICIIO;GA;;;BA)(A;;0x1200a9;;;BU)(A;OICIIO;GXGR;;;BU)(A;OICIIO;GA;;;CO)(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)(A;;0x1200a9;;;S-1-15-2-2)(A;OICIIO;GXGR;;;S-1-15-2-2)', None)
B | a path that is not there | (None, 'GetNamedSecurityInfoW answered 2')
C | platform | Windows | 10.0.26100 | ('2025Server', '10.0.26100', 'SP0', 'Multiprocessor Free') | ServerDatacenter
C | machine | AMD64
C | Get-NetAdapter | exit 0 in 2.99s, 1572 bytes
C |   what it printed | [{"Name":"vEthernet (nat)","InterfaceDescription":"Hyper-V Virtual Ethernet Adapter","Status":"Up","MacAddress":"<a hardware address>","ifIndex":12,"Virtual":true,"HardwareInterface":false,"MediaType":"802.3"},{"Name":"Ethernet 5","InterfaceDescription":"Mellanox ConnectX-4 Lx Virtual Ethernet Adapter","Status":"Up","MacAddress":"<a hardware address>","ifIndex":5,"Virtual":false,"HardwareInterface":true,"MediaType":"802.3"},{"Name":"Teredo Tunneling Pseudo-Interface","InterfaceDescription":"","Status":"Not Present","MacAddress":"","ifIndex":8,"Virtual":true,"HardwareInterface":false,"MediaType":"Tunnel"},{"Name":"Ethernet 4","InterfaceDescription":"Microsoft Hyper-V N ...
C | Get-NetIPAddress | exit 0 in 0.97s, 881 bytes
C |   what it printed | [{"InterfaceIndex":12,"InterfaceAlias":"vEthernet (nat)","AddressFamily":23,"PrefixLength":64,"PrefixOrigin":2,"SuffixOrigin":4,"AddressState":4},{"InterfaceIndex":15,"InterfaceAlias":"Ethernet 4","AddressFamily":23,"PrefixLength":64,"PrefixOrigin":2,"SuffixOrigin":4,"AddressState":4},{"InterfaceIndex":1,"InterfaceAlias":"Loopback Pseudo-Interface 1","AddressFamily":23,"PrefixLength":128,"PrefixOrigin":2,"SuffixOrigin":2,"AddressState":4},{"InterfaceIndex":12,"InterfaceAlias":"vEthernet (nat)","AddressFamily":2,"PrefixLength":20,"PrefixOrigin":1,"SuffixOrigin":1,"AddressState":4},{"InterfaceIndex":15,"InterfaceAlias":"Ethernet 4","AddressFamily":2,"PrefixLength":20,"P ...
C | getmac /v | exit 0 in 0.29s: "Ethernet 5","Mellanox ConnectX-4 Lx Virtual Ethernet Adapter","<a hardware address>","N/A" ; "Ethernet 4","Microsoft Hyper-V Network Adapter #4","<a hardware address>","\Device\Tcpip_{<an id>}"
C | uuid.getnode() | a number of 47 bits; its multicast bit False
```

## A second reading, for the console's command (ADR-0010 decision 6)

The same day, the same branch and machine (run 46611871909): the system's own tools with a certificate of the
test's own that no authority signed, served on the machine's own loopback. What it shows: the system's curl
(8.21.0, Schannel) refuses such a server where no certificate is named (its exit 60) and fetches the file whole
where the certificate is named to it, also with https alone, no redirect and TLS 1.2 or later asked; the
system's certutil prints a file's SHA-256 as the second of three lines; the system's tar unpacks a zip into a
folder given. Not read: PowerShell's own digest command (the probe's command for it failed); a name the
certificate does not hold (the test's server did not listen there, so nothing was judged); a key pinned in place
of a certificate. What it printed, masked as above:

```
the system's own tool there | curl.exe: True
the system's own tool there | tar.exe: True
the system's own tool there | certutil.exe: True
curl --version | curl 8.21.0 (Windows) libcurl/8.21.0 Schannel zlib/1.3.2 WinIDN WinLDAP ; Release-Date: 2026-06-24 ; Protocols: dict file ftp ftps gopher gophers http https imap imaps ipfs ipns ldap ldaps mqtt mqtts pop3 pop3s smtp smtps telnet tftp ws wss ; Features: alt-svc AsynchDNS HSTS HTTPS-proxy IDN IPv6 Kerberos Largefile libz SPNEGO SSL SSPI threadsafe Unicode UnixSockets
an openssl to make the test's certificate (Git's own) | C:\Program Files\Git\usr\bin\openssl.exe
a certificate of the test's own, signed by no authority | exit 0 
curl, no certificate named: the system's store alone | exit 60 in 0.25s; the file fetched whole: False; its error stream:  by an authority that is not trusted.
curl --cacert the test's certificate | exit 0 in 0.27s; the file fetched whole: True; its error stream: nothing
curl --cacert, the name not in the certificate (the loopback's other name) | exit 7 in 2.03s; the file fetched whole: False; its error stream: curl: (7) Failed to connect to <the loopback's other address and the port> after 2017 ms: Could not connect to server
curl --cacert --ssl-no-revoke | exit 0 in 0.26s; the file fetched whole: True; its error stream: nothing
curl --cacert --proto =https --max-redirs 0 --tlsv1.2 | exit 0 in 0.26s; the file fetched whole: True; its error stream: nothing
certutil -hashfile FILE SHA256 | exit 0; 3 lines; the second is the digest: True; the lines' shapes: sha256 hash of <the probe's folder>\served\bundle.zip: ; <the digest> ; certutil: -hashfile command completed successfully.
PowerShell Get-FileHash | exit 1 in 3.45s; the digest: False
tar -xf a zip -C a folder | exit 0 in 0.06s; ['top/app/b.txt', 'top/python/a.txt']; nothing said
PowerShell's version | exit 0 in 0.19s: 5.1.26100.33822
ver | Microsoft Windows [Version 10.0.26100.33828]
```
