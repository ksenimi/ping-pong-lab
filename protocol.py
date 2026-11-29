from typing import BinaryIO, Optional

MAX_FRAME_BYTES = 128


class FrameError(ValueError):
    pass


def encode_message(message: str) -> bytes:
    """Превращает текст в байты UTF-8 и добавляет перевод строки"""
    if "\n" in message:
        raise FrameError("message contains a newline")

    frame = message.encode("utf-8") + b"\n"
    if len(frame) > MAX_FRAME_BYTES:
        raise FrameError(f"message exceeds {MAX_FRAME_BYTES} bytes including LF")
    return frame


def read_message(reader: BinaryIO) -> Optional[str]:
    """Читает одно сообщение. При закрытии между сообщениями возвращает None"""
    frame = reader.readline(MAX_FRAME_BYTES + 1)
    if not frame:
        return None
    if len(frame) > MAX_FRAME_BYTES:
        raise FrameError(f"message exceeds {MAX_FRAME_BYTES} bytes including LF")
    if not frame.endswith(b"\n"):
        raise FrameError("connection closed before the end of the message")
    return frame[:-1].decode("utf-8")
