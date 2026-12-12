"""Prefer IPv4 DNS results on Windows networks where IPv6 routes blackhole."""
from __future__ import annotations

import os
import socket

_PATCHED = False


def enable_ipv4_preference() -> None:
    """Filter or prioritize IPv4 (AF_INET) in socket.getaddrinfo unless disabled."""
    global _PATCHED
    if _PATCHED or os.environ.get("STUDIO_ALLOW_IPV6") == "1":
        return

    orig_getaddrinfo = socket.getaddrinfo

    def _ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        # If caller explicitly asked for IPv6, honor it; otherwise prefer/use IPv4.
        if family == socket.AF_INET6:
            return orig_getaddrinfo(host, port, family, type, proto, flags)
        try:
            res = orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
            if res:
                return res
        except socket.gaierror:
            pass
        return orig_getaddrinfo(host, port, family, type, proto, flags)

    socket.getaddrinfo = _ipv4_getaddrinfo
    _PATCHED = True
