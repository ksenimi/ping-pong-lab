"""Интерактивный TCP-клиент ping/pong."""
import argparse
from contextlib import ExitStack
import math
import socket
import sys

from protocol import FrameError, encode_message, read_message


def run_client(host, port, timeout):
    with ExitStack() as connection:
        sock = None
        while True:
            try:
                text = input("> " if sys.stdin.isatty() else "")
            except EOFError:
                return
            if text == "/quit":
                return

            try:
                frame = encode_message(text)
            except (FrameError, ValueError) as exc:
                print(f"Ошибка ввода: {exc}. Введите другую строку.", file=sys.stderr)
                continue

            try:
                if sock is None:
                    sock = connection.enter_context(
                        socket.create_connection((host, port), timeout=timeout)
                    )
                    reader = connection.enter_context(sock.makefile("rb"))
                sock.sendall(frame)
                reply = read_message(reader)
                if reply is None:
                    raise ConnectionError("сервер закрыл соединение")
            except (OSError, FrameError, UnicodeError) as exc:
                connection.close()
                sock = None
                reason = "истёк тайм-аут" if isinstance(exc, socket.timeout) else str(exc)
                print(f"Ошибка обмена: {reason}. Следующий ввод откроет новое соединение.",
                      file=sys.stderr)
                continue
            print(reply, flush=True)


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
