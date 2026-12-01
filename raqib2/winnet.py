"""The interfaces of a Windows machine, with their hardware and IP addresses (ADR-0007 decision 1, ADR-0010 decision
7, Amendment A-4): the standard library alone, by the system's call, not by PowerShell (3 s a reading, measured).

read() - Windows alone - asks GetAdaptersAddresses (iphlpapi; AF_UNSPEC, no anycast, multicast or DNS server) for
the list of adapters and copies out of it, for each, at most ADAPTERS_MOST of them: its index (IfIndex), its
friendly name (FriendlyName), its type (IfType), its state (OperStatus), its hardware address (PhysicalAddress, of
PhysicalAddressLength bytes, at most 8) and the bytes of each of its unicast addresses' sockaddr
(FirstUnicastAddress, Next, Address.lpSockaddr of Address.iSockaddrLength bytes), at most ADDRESSES_MOST of them.
Each record's own Length is read first and held against the end of the last field read (ADR-0010 B-5): a record
shorter is not read past its Length, and said. It answers (records, None, notes), or (None, the fault in words with
the system's code, notes): it never raises.

interfaces(records) is pure, tested on every system: the adapters that are up and are not the loopback, in the shape
the Linux reading gives - name, hardware address, IPv4 and IPv6 addresses (no zone) and whether a device is behind
it. That last the list of adapters does not tell for an Ethernet or a wireless adapter (a virtual switch's adapter
is of the same type: measured, "vEthernet (nat)"); it is None there, False for a tunnel, and said (DEVICE_NOT_TOLD).
"""

import ipaddress
import os

AF_INET, AF_INET6 = 2, 23                       # Windows' own numbers
IF_TYPE_SOFTWARE_LOOPBACK, IF_TYPE_TUNNEL = 24, 131
IF_OPER_STATUS_UP = 1
GAA_FLAG_SKIP_ANYCAST, GAA_FLAG_SKIP_MULTICAST, GAA_FLAG_SKIP_DNS_SERVER = 0x2, 0x4, 0x8
ERROR_BUFFER_OVERFLOW, ERROR_NO_DATA = 111, 232
ADAPTERS_MOST, ADDRESSES_MOST, NAME_MOST = 256, 64, 256
FIRST_SIZE, TRIES = 16 * 1024, 4
NOT_WINDOWS = "the system's list of adapters is read on Windows alone"
DEVICE_NOT_TOLD = ("whether a device is behind an interface: not told by the system's list of adapters on Windows, "
                   "but for a tunnel (none)")


def address_of(raw):
    """The text of an address of a sockaddr's bytes - AF_INET (its four bytes at 4), AF_INET6 (its sixteen at 8) -
    with no zone; None for another family or too few bytes."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) < 2:
        return None
    family = int.from_bytes(raw[:2], "little")
    if family == AF_INET and len(raw) >= 8:
        return str(ipaddress.IPv4Address(bytes(raw[4:8])))
    if family == AF_INET6 and len(raw) >= 24:
        return str(ipaddress.IPv6Address(bytes(raw[8:24])))
    return None


def mac_of(physical):
    """The hardware address, as Linux writes one; None where the system gave none (or only zeros)."""
    if not isinstance(physical, (bytes, bytearray)) or not 6 <= len(physical) <= 20 or not any(physical):
        return None
    return ":".join("%02x" % byte for byte in physical)


def interfaces(records):
    """[{name, mac, device, ipv4, ipv6}] of the adapters read that are up and are not the loopback."""
    found = []
    for record in records:
        if not isinstance(record, dict) or record.get("type") == IF_TYPE_SOFTWARE_LOOPBACK or record.get(
                "status") != IF_OPER_STATUS_UP:
            continue
        entry = {"name": record.get("name"), "mac": mac_of(record.get("physical")),
                 "device": False if record.get("type") == IF_TYPE_TUNNEL else None, "ipv4": [], "ipv6": []}
        for raw in record.get("addresses") or []:
            text = address_of(raw)
            if text is not None:
                entry["ipv6" if ":" in text else "ipv4"].append(text)
        found.append(entry)
    return found


def read(system=None):
    """(records, None, notes) of the system's list of adapters, or (None, the fault, notes): never raises."""
    if (system or os.name) != "nt":
        return None, NOT_WINDOWS, []
    try:
        import ctypes
        from ctypes import wintypes

        class SOCKET_ADDRESS(ctypes.Structure):
            _fields_ = [("lpSockaddr", ctypes.c_void_p), ("iSockaddrLength", ctypes.c_int)]

        class UNICAST(ctypes.Structure):   # IP_ADAPTER_UNICAST_ADDRESS_LH, its first fields alone
            pass
        UNICAST._fields_ = [("Length", wintypes.ULONG), ("Flags", wintypes.DWORD), ("Next", ctypes.POINTER(UNICAST)),
                            ("Address", SOCKET_ADDRESS)]

        class ADAPTER(ctypes.Structure):   # IP_ADAPTER_ADDRESSES_LH, its first fields alone, to OperStatus
            pass
        ADAPTER._fields_ = [("Length", wintypes.ULONG), ("IfIndex", wintypes.DWORD), ("Next", ctypes.POINTER(ADAPTER)),
                            ("AdapterName", ctypes.c_void_p), ("FirstUnicastAddress", ctypes.POINTER(UNICAST)),
                            ("FirstAnycastAddress", ctypes.c_void_p), ("FirstMulticastAddress", ctypes.c_void_p),
                            ("FirstDnsServerAddress", ctypes.c_void_p), ("DnsSuffix", ctypes.c_void_p),
                            ("Description", ctypes.c_void_p), ("FriendlyName", ctypes.c_void_p),
                            ("PhysicalAddress", ctypes.c_ubyte * 8), ("PhysicalAddressLength", wintypes.ULONG),
                            ("Flags", wintypes.ULONG), ("Mtu", wintypes.ULONG), ("IfType", wintypes.ULONG),
                            ("OperStatus", ctypes.c_int)]
        adapter_end = ADAPTER.OperStatus.offset + ctypes.sizeof(ctypes.c_int)
        unicast_end = UNICAST.Address.offset + ctypes.sizeof(SOCKET_ADDRESS)
        call = ctypes.WinDLL("iphlpapi", use_last_error=True).GetAdaptersAddresses
        call.restype = wintypes.ULONG
        call.argtypes = [wintypes.ULONG, wintypes.ULONG, ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.POINTER(wintypes.ULONG)]
    except Exception as exc:   # the call could not be had: said, never raised
        return None, "the system's call could not be had (%s)" % type(exc).__name__, []
    notes = []
    try:
        size, code, buffer = wintypes.ULONG(FIRST_SIZE), ERROR_BUFFER_OVERFLOW, None
        flags = GAA_FLAG_SKIP_ANYCAST | GAA_FLAG_SKIP_MULTICAST | GAA_FLAG_SKIP_DNS_SERVER
        for _ in range(TRIES):
            buffer = ctypes.create_string_buffer(max(size.value, ctypes.sizeof(ADAPTER)))
            code = call(0, flags, None, buffer, ctypes.byref(size))
            if code != ERROR_BUFFER_OVERFLOW:
                break
        if code == ERROR_NO_DATA:
            return [], None, notes
        if code != 0:
            return None, "GetAdaptersAddresses answered %d" % code, notes
        records, node = [], ctypes.cast(buffer, ctypes.POINTER(ADAPTER))
        while node:
            if len(records) >= ADAPTERS_MOST:
                notes.append("adapters past the bound of %d: not read" % ADAPTERS_MOST)
                break
            adapter = node.contents
            if int(adapter.Length) < adapter_end:
                notes.append("an adapter whose record is shorter (%d bytes) than the fields read (%d): not read" % (
                    int(adapter.Length), adapter_end))
                break
            length = min(int(adapter.PhysicalAddressLength), 8)
            record = {"index": int(adapter.IfIndex), "type": int(adapter.IfType), "status": int(adapter.OperStatus),
                      "name": ctypes.wstring_at(adapter.FriendlyName)[:NAME_MOST] if adapter.FriendlyName else None,
                      "physical": bytes(adapter.PhysicalAddress[:length]), "addresses": []}
            unicast = adapter.FirstUnicastAddress
            while unicast:
                if len(record["addresses"]) >= ADDRESSES_MOST:
                    notes.append("the adapter %s: addresses past the bound of %d: not read" % (record["index"],
                                                                                               ADDRESSES_MOST))
                    break
                if int(unicast.contents.Length) < unicast_end:
                    notes.append("the adapter %s: an address whose record is shorter (%d bytes) than the fields read "
                                 "(%d): not read" % (record["index"], int(unicast.contents.Length), unicast_end))
                    break
                address = unicast.contents.Address
                if address.lpSockaddr and 0 < address.iSockaddrLength <= 128:
                    record["addresses"].append(ctypes.string_at(address.lpSockaddr, address.iSockaddrLength))
                unicast = unicast.contents.Next
            records.append(record)
            node = adapter.Next
        return records, None, notes
    except Exception as exc:   # ctypes.ArgumentError among them: said, never raised
        return None, "the list of adapters could not be read (%s)" % type(exc).__name__, notes
