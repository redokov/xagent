"""Минимальный мок SMTP-сервера для теста e-mail администратору (ERROR).

Принимает любое количество соединений на 127.0.0.1:<MOCK_SMTP_PORT>
(по умолчанию 2525), отвечает минимальным успешным диалогом:

    220 greeting; HELO/EHLO/MAIL/RCPT/RSET/NOOP -> 250; DATA -> 354,
    приём до строки ".", -> 250; QUIT -> 221.

Диалог каждого письма дописывается в tests/logs/mock_smtp_conversation.log
(open-append-close, как mock_llm_requests.log), включая ТЕКСТ письма —
тест проверяет RCPT TO (адрес админа) и Subject.

Аутентификацию не поддерживает (AUTH -> 502): тестовая учётная запись
создаётся без ПользовательSMTP/ТребуетсяВходНаСерверПередОтправкой.
"""
import os
import socket
import threading

HOST = "127.0.0.1"
PORT = int(os.environ.get("MOCK_SMTP_PORT", "2525"))
CONV_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "logs", "mock_smtp_conversation.log")


def log_conversation(lines):
    """Дописать диалог письма в лог (открыть-записать-закрыть)."""
    with open(CONV_LOG, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n=== EOM ===\n")


def handle_conn(conn):
    buf = b""
    lines = []       # накопленный диалог письма (команды + DATA)
    in_data = False  # режим приёма тела письма
    data_lines = []

    def send(code_text):
        conn.sendall((code_text + "\r\n").encode("utf-8"))

    send("220 mock-smtp ESMTP ready")
    try:
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            buf += chunk
            while b"\r\n" in buf:
                raw, buf = buf.split(b"\r\n", 1)
                line = raw.decode("utf-8", errors="replace")
                if in_data:
                    if line == ".":
                        in_data = False
                        lines.extend(data_lines)
                        send("250 OK: message accepted")
                        log_conversation(lines)
                        lines = []
                        data_lines = []
                    else:
                        # rfc5321: отмену экранирования точки не делаем —
                        # для тестовых проверок достаточно «как есть».
                        data_lines.append(line)
                else:
                    verb = line.split(":", 1)[0].split(" ", 1)[0].upper()
                    if verb in ("HELO", "EHLO"):
                        send("250 mock-smtp")
                    elif verb == "MAIL":
                        lines.append(line)
                        send("250 OK")
                    elif verb == "RCPT":
                        lines.append(line)
                        send("250 OK")
                    elif verb == "DATA":
                        lines.append(line)
                        in_data = True
                        send("354 End data with <CR><LF>.<CR><LF>")
                    elif verb == "QUIT":
                        send("221 Bye")
                        return
                    elif verb == "AUTH":
                        send("502 auth not supported")
                    else:  # RSET, NOOP, VRFY и прочее
                        send("250 OK")
    except OSError:
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


def main():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(8)
    sys_log = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "logs", "mock_smtp_server.log")
    with open(sys_log, "a", encoding="utf-8") as f:
        f.write("listening on %s:%d\n" % (HOST, PORT))
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle_conn, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()
