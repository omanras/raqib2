"""ADR-0010 decision 7, Amendment A-4: the identity on Windows - the system's version by platform's own reading, the
interfaces by the system's list of adapters (raqib2/winnet.py). What was read is parsed by pure functions, tested on
every system with records of the shape read() gives, made after the measurement (its names; documentation addresses
and hardware addresses in place of the machine's, which were masked); the reading itself is Windows' alone, read
there by this test, and said elsewhere."""

import ipaddress
import os
import struct

from raqib2 import agent, winnet


def v4(text):
    return struct.pack("<HH4s8x", winnet.AF_INET, 0, ipaddress.IPv4Address(text).packed)


def v6(text):
    return struct.pack("<HHI16sI", winnet.AF_INET6, 0, 0, ipaddress.IPv6Address(text).packed, 5)


def mac(last):
    return bytes([0x00, 0x00, 0x5E, 0x00, 0x53, last])


RECORDS = [
    {"index": 12, "name": "vEthernet (nat)", "type": 6, "status": 1, "physical": mac(1),
     "addresses": [v6("2001:db8::12"), v4("192.0.2.12")]},
    {"index": 5, "name": "Ethernet 5", "type": 6, "status": 1, "physical": mac(2), "addresses": [v4("198.51.100.5"),
                                                                                                  v6("2001:db8::5")]},
    {"index": 8, "name": "Teredo Tunneling Pseudo-Interface", "type": 131, "status": 6, "physical": b"",
     "addresses": []},
    {"index": 1, "name": "Loopback Pseudo-Interface 1", "type": 24, "status": 1, "physical": b"",
     "addresses": [v6("::1"), v4("127.0.0.1")]},
    {"index": 20, "name": "a tunnel", "type": 131, "status": 1, "physical": bytes(8), "addresses": [v6("2001:db8::20")]},
]


def test_an_address_of_a_sockaddr_s_bytes_and_a_hardware_address():
    assert winnet.address_of(v4("192.0.2.1")) == "192.0.2.1"
    assert winnet.address_of(v6("2001:db8::1")) == "2001:db8::1"   # no zone: the scope id is not said
    for raw in (b"", b"\x02", v4("192.0.2.1")[:7], v6("2001:db8::1")[:23], struct.pack("<H", 17) + bytes(20), None):
        assert winnet.address_of(raw) is None
    assert winnet.mac_of(mac(1)) == "00:00:5e:00:53:01"
    for physical in (b"", bytes(6), b"\x01\x02", None, bytes(range(1, 22))):
        assert winnet.mac_of(physical) is None


def test_the_interfaces_up_and_not_the_loopback_in_the_shape_linux_gives():
    assert winnet.interfaces(RECORDS) == [
        {"name": "vEthernet (nat)", "mac": "00:00:5e:00:53:01", "device": None, "ipv4": ["192.0.2.12"],
         "ipv6": ["2001:db8::12"]},
        {"name": "Ethernet 5", "mac": "00:00:5e:00:53:02", "device": None, "ipv4": ["198.51.100.5"],
         "ipv6": ["2001:db8::5"]},
        {"name": "a tunnel", "mac": None, "device": False, "ipv4": [], "ipv6": ["2001:db8::20"]}]
    assert winnet.interfaces([None, {"status": 2}, {}]) == []


def test_the_identity_on_windows_says_its_version_its_interfaces_and_what_it_cannot_tell(monkeypatch):
    monkeypatch.setattr(agent, "ADAPTERS", lambda: (RECORDS, None, ["adapters past the bound of 256: not read"]))
    monkeypatch.setattr(agent.platform, "win32_ver", lambda: ("2025Server", "10.0.26100", "SP0", "Multiprocessor Free"))
    monkeypatch.setattr(agent.platform, "win32_edition", lambda: "ServerDatacenter")
    said = agent.identity(system_name="windows", unjudged=["a line of a list not read"])
    assert said["system"] == "windows" and said["version"] == "2025Server 10.0.26100 ServerDatacenter"
    assert [entry["name"] for entry in said["interfaces"]] == ["Ethernet 5", "a tunnel", "vEthernet (nat)"]
    assert said["interfaces"][1] == {"name": "a tunnel", "mac": None, "device": False, "ipv4": [],
                                     "ipv6": ["2001:db8::20"]}
    assert said["not read"] == ["a line of a list not read", "adapters past the bound of 256: not read",
                                "the interface a tunnel: no hardware address is given by the system",
                                winnet.DEVICE_NOT_TOLD]
    many = [dict(RECORDS[1], name="Ethernet %d" % n, addresses=[v4("192.0.2.%d" % k) for k in range(1, 11)])
            for n in range(20)]
    monkeypatch.setattr(agent, "ADAPTERS", lambda: (many, None, []))
    said = agent.identity(system_name="windows")
    assert len(said["interfaces"]) == agent.IDENTITY_INTERFACES and all(
        len(e["ipv4"]) == agent.IDENTITY_ADDRESSES for e in said["interfaces"])
    assert "4 interfaces more, left out by the bound of 16" in said["not read"]
    assert "the interface Ethernet 0: 2 addresses more, left out by the bound of 8" in said["not read"]
    monkeypatch.setattr(agent, "ADAPTERS", lambda: (None, "GetAdaptersAddresses answered 87", []))
    said = agent.identity(system_name="windows")
    assert said["interfaces"] == [] and said["not read"] == [
        "its interfaces: the system's list of adapters could not be read (GetAdaptersAddresses answered 87)"]
    monkeypatch.setattr(agent.platform, "win32_ver", lambda: ("", "", "", ""))
    monkeypatch.setattr(agent.platform, "win32_edition", lambda: None)
    assert "its system's version: the system said none" in agent.identity(system_name="windows")["not read"]


def test_the_system_s_reading_on_windows_and_its_word_elsewhere():
    if os.name != "nt":
        assert winnet.read() == (None, winnet.NOT_WINDOWS, [])
        said = agent.identity(system_name="windows")
        assert ("its interfaces: the system's list of adapters could not be read (%s)" % winnet.NOT_WINDOWS
                in said["not read"])
        return
    records, fault, notes = winnet.read()   # Windows: the system's call, read on this machine
    assert fault is None and notes == [] and records
    for record in records:
        assert set(record) == {"index", "type", "status", "name", "physical", "addresses"}
        assert isinstance(record["name"], str) and all(isinstance(raw, bytes) for raw in record["addresses"])
    said = agent.identity()
    assert said["system"] == "windows" and said["version"] and said["interfaces"]
    assert not [line for line in said["not read"] if "could not be read" in line]
    assert winnet.read(system="posix") == (None, winnet.NOT_WINDOWS, [])
