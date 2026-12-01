"""TCP ping/pong server for separate machines. UTF-8 lines protocol."""
import argparse
import logging
import socket
import threading
import string

from protocol import FrameError, encode_message, read_message

logger = logging.getLogger(__name__)
def is_ping(message):
    text = message.lower().strip(string.whitespace + string.punctuation + "…—–«»")
    return text in ("ping", "пинг")

def handle_client(connection, address):
    logger.info('%s: клиент подключился', address)
    try:
        with connection, connection.makefile('rb') as reader:
            connection.settimeout(60)
            while True:
                try:
                    message = read_message(reader)
                except FrameError as exc:
                    connection.sendall(encode_message(f'error: {exc}'))
                    break
                except UnicodeDecodeError:
                    connection.sendall(encode_message('error: invalid UTF-8'))
                    continue
                if message is None:
                    break
                response = 'pong' if is_ping(message) else 'error: expected ping'
                connection.sendall(encode_message(response))
                logger.info('%s: %r -> %s', address, message, response)
    except OSError as exc:
        logger.info('%s: соединение закрыто: %s', address, exc)
    finally:
        logger.info('%s: клиент отключился', address)


def main():
    parser = argparse.ArgumentParser(description='TCP-сервер ping/pong')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=5000)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='[%(threadName)s] %(message)s')
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind((args.host, args.port))
        server.listen()
        host, port = server.getsockname()
        print(f'Сервер слушает {host}:{port}. Остановка: Ctrl+C', flush=True)
        while True:
            connection, address = server.accept()
            worker = threading.Thread(target=handle_client, args=(connection, address),
                                      name=f'client-{address[0]}:{address[1]}', daemon=True)
            worker.start()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Сервер остановлен')
    except OSError as exc:
        print(f'Ошибка сервера: {exc}')
        raise SystemExit(1)
