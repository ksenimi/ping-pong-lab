"""Интерактивный TCP-клиент ping/pong."""
import argparse
from io import BytesIO
import math
import socket
import sys
import time

from protocol import MAX_FRAME_BYTES, FrameError, encode_message, read_message


def receive_reply(sock, timeout):
    """Один срок на весь ответ, даже если байты приходят по частям."""
    deadline = time.monotonic() + timeout
    frame = bytearray()
    while b"\n" not in frame and len(frame) <= MAX_FRAME_BYTES:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise socket.timeout()
        sock.settimeout(remaining)
        chunk = sock.recv(MAX_FRAME_BYTES + 1 - len(frame))
        if not chunk:
            break
        frame.extend(chunk)

    reply = read_message(BytesIO(frame))
    if reply is None:
        raise ConnectionError("сервер закрыл соединение без ответа")
    return reply


def run_client(host, port, timeout):
    sock = None
    try:
        while True:
            try:
                text = input("> " if sys.stdin.isatty() else "")
            except EOFError:
                return
            if text == "/quit":
                return

            stage = "подключение к серверу"
            try:
                if sock is None:
                    sock = socket.create_connection((host, port), timeout=timeout)

                try:
                    frame = encode_message(text)
                except ValueError as exc:
                    print(f"Ошибка ввода: {exc}", file=sys.stderr, flush=True)
                    continue

                stage = "отправка запроса"
                sock.settimeout(timeout)
                sock.sendall(frame)
                stage = "ожидание ответа"
                reply = receive_reply(sock, timeout)
            except (OSError, FrameError, UnicodeError) as exc:
                if sock is not None:
                    sock.close()
                    sock = None
                if isinstance(exc, socket.timeout):
                    if stage == "ожидание ответа":
                        reason = f"сервер не прислал полный ответ за {timeout:g} с"
                    else:
                        reason = f"истёк тайм-аут ({timeout:g} с)"
                elif isinstance(exc, ConnectionRefusedError):
                    reason = "сервер отклонил подключение"
                else:
                    reason = str(exc)
                print(f"Ошибка связи ({stage}): {reason}. "
                      "При следующем вводе клиент подключится заново.",
                      file=sys.stderr, flush=True)
                continue
            print(reply, flush=True)
    finally:
        if sock is not None:
            sock.close()


def main():
    parser = argparse.ArgumentParser(description="TCP-клиент ping/pong")
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--timeout", type=float, default=5)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("порт должен быть от 1 до 65535")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("тайм-аут должен быть положительным конечным числом")
    try:
        run_client(args.host, args.port, args.timeout)
    except KeyboardInterrupt:
        print("\nКлиент завершён.", file=sys.stderr)


if __name__ == "__main__":
    main()
