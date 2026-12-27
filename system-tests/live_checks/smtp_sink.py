"""A minimal SMTP server on 127.0.0.1:1026 (LIVE_CHECK_SMTP_PORT) that saves every message as N.eml in work/mail.

The checks read the emails from that folder (the link in a "set your password" email, for one). No STARTTLS and no
AUTH are offered, so the Core Service sends in plain text, as it does to Mailpit. Usage: python smtp_sink.py
"""

import os
import socketserver
import sys

from live_check_common import MAIL_DIRECTORY as DEFAULT_MAIL_DIRECTORY, SMTP_SINK_PORT

MAIL_DIRECTORY = sys.argv[1] if len(sys.argv) > 1 else str(DEFAULT_MAIL_DIRECTORY)
os.makedirs(MAIL_DIRECTORY, exist_ok=True)


def next_number() -> int:
    numbers = [int(name[:-4]) for name in os.listdir(MAIL_DIRECTORY) if name.endswith(".eml") and name[:-4].isdigit()]
    return max(numbers, default=0) + 1


class SmtpHandler(socketserver.StreamRequestHandler):
    def reply(self, line: str) -> None:
        self.wfile.write((line + "\r\n").encode())
        self.wfile.flush()

    def handle(self) -> None:
        self.reply("220 localhost sink")
        while True:
            raw = self.rfile.readline()
            if not raw:
                return
            command = raw.decode("utf-8", "replace").strip()
            upper = command.upper()
            if upper.startswith("EHLO"):
                self.wfile.write(b"250-localhost\r\n250 8BITMIME\r\n")
                self.wfile.flush()
            elif upper.startswith("HELO"):
                self.reply("250 localhost")
            elif upper.startswith(("MAIL FROM", "RCPT TO", "RSET", "NOOP")):
                self.reply("250 OK")
            elif upper == "DATA":
                self.reply("354 End data with <CR><LF>.<CR><LF>")
                lines = []
                while True:
                    data_line = self.rfile.readline()
                    if data_line in (b".\r\n", b".\n", b""):
                        break
                    if data_line.startswith(b".."):
                        data_line = data_line[1:]
                    lines.append(data_line)
                with open(os.path.join(MAIL_DIRECTORY, f"{next_number()}.eml"), "wb") as message_file:
                    message_file.write(b"".join(lines))
                self.reply("250 OK queued")
            elif upper == "QUIT":
                self.reply("221 Bye")
                return
            else:
                self.reply("502 Command not implemented")


class ThreadedServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    with ThreadedServer(("127.0.0.1", SMTP_SINK_PORT), SmtpHandler) as server:
        print(f"smtp sink on 127.0.0.1:{SMTP_SINK_PORT} ->", MAIL_DIRECTORY, flush=True)
        server.serve_forever()
