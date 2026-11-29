"""Identity codec: keeps the bytes as they are. Use it to check the gate itself
and as the template for a real codec."""

NAME = "raw"


def parse(data: bytes) -> bytes:
    return bytes(data)


def serialize(obj: bytes) -> bytes:
    return bytes(obj)
