"""Linux capture instrumentation is passive and optional."""
import socket
import struct
import unittest
from unittest.mock import Mock

from tcp_rx import ReceiveProbe, decode


def info(idle, ooo):
    value = bytearray(228)
    struct.pack_into("=I", value, 52, idle)
    struct.pack_into("=Q", value, 128, 2**33 + 8)
    struct.pack_into("=I", value, 152, 91)
    struct.pack_into("=I", value, 224, ooo)
    return value


class ReceiveProbeTests(unittest.TestCase):
    def test_receive_stats_and_idle_peak(self):
        p = ReceiveProbe()
        p.sock = Mock()
        p.sock.getsockopt.side_effect = [info(240, 3), info(1, 4), info(5, 4)]
        p.read()
        self.assertEqual(p.sample(), dict(last_data_ms=1, bytes_received=2**33+8, data_segs_in=91,
                                         rcv_ooopack=4, max_idle_ms=240, ooo_at_max_idle=3))
        self.assertEqual(p.sample()["max_idle_ms"], 5)

    def test_missing_or_short_stats(self):
        self.assertIsNone(decode(bytes(224)))
        p = ReceiveProbe()
        self.assertIsNone(p.sample())
        p.sock = Mock()
        p.sock.getsockopt.side_effect = OSError
        self.assertIsNone(p.sample())
        self.assertIsNone(p.sock)

    @unittest.skipUnless(hasattr(socket, "TCP_INFO"), "Linux only")
    def test_close_keeps_original_connection_and_does_not_consume_data(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with socket.create_connection(listener.getsockname()) as client, listener.accept()[0] as server:
                probe = ReceiveProbe()
                probe.attach(client.fileno())
                server.sendall(b"test")
                self.assertGreaterEqual(probe.sample()["bytes_received"], 4)
                probe.close()
                self.assertEqual(client.recv(4), b"test")


@unittest.skipUnless(hasattr(socket, "TCP_INFO"), "Linux only")
class RequestInfoTests(unittest.TestCase):
    def test_request_snapshot(self):
        from tcp_rx import request_info
        sock = Mock()
        data = info(55, 7)
        for pos in (8, 24, 56, 68, 100):
            struct.pack_into("=I", data, pos, pos + 100)
        sock.getsockopt.return_value = data
        s = request_info(sock)
        self.assertEqual([s[k] for k in ("rto_us", "unacked", "last_ack_ms", "rtt_us",
                                         "total_retrans", "rcv_ooopack")], [108, 124, 156, 168, 200, 7])
        sock.close.assert_not_called()

    def test_incomplete_socket_does_not_break_retry(self):
        from tcp_rx import request_info
        self.assertIsNone(request_info(None))
        sock = Mock()
        sock.getsockopt.return_value = bytes(104)
        self.assertIsNone(request_info(sock))
        sock.getsockopt.side_effect = OSError("closed")
        self.assertIsNone(request_info(sock))
