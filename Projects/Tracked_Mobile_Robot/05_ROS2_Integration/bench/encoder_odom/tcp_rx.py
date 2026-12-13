"""Read Linux receive counters on our own status socket without consuming any bytes."""
import socket
import struct
import sys


def decode(info):
    # Linux UAPI <linux/tcp.h> struct tcp_info. The first 228 bytes include
    # tcpi_rcv_ooopack. A shorter structure must not imply zero reordered data.
    if len(info) < 228:
        return None
    return dict(last_data_ms=struct.unpack_from("=I", info, 52)[0],
                bytes_received=struct.unpack_from("=Q", info, 128)[0],
                data_segs_in=struct.unpack_from("=I", info, 152)[0],
                rcv_ooopack=struct.unpack_from("=I", info, 224)[0])


class ReceiveProbe:
    def __init__(self):
        self.sock = None
        self.max_idle = 0
        self.ooo_at_max_idle = None

    def attach(self, fd):
        self.close()
        if sys.platform.startswith("linux") and hasattr(socket, "TCP_INFO"):
            try:
                # fromfd duplicates the descriptor. The Soup connection owns its original.
                self.sock = socket.fromfd(fd, socket.AF_INET, socket.SOCK_STREAM)
            except OSError:
                pass

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    def read(self):
        if self.sock is None:
            return None
        try:
            info = decode(self.sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 228))
        except OSError:
            info = None
        if info is None:
            self.close()
        elif info["last_data_ms"] >= self.max_idle:
            self.max_idle = info["last_data_ms"]
            self.ooo_at_max_idle = info["rcv_ooopack"]
        return info

    def sample(self):
        info = self.read()
        if info is not None:
            info.update(max_idle_ms=self.max_idle, ooo_at_max_idle=self.ooo_at_max_idle)
        self.max_idle = 0
        self.ooo_at_max_idle = None
        return info


def request_info(sock):
    """Passive snapshot for the active HTTP connection. All counters are per socket."""
    if sock is None or not sys.platform.startswith("linux") or not hasattr(socket, "TCP_INFO"):
        return None
    try:
        raw = sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 228)
    except OSError:
        return None
    info = decode(raw)
    if info is not None:
        for name, offset in (("rto_us", 8), ("unacked", 24), ("last_ack_ms", 56),
                             ("rtt_us", 68), ("total_retrans", 100)):
            info[name] = struct.unpack_from("=I", raw, offset)[0]
    return info
