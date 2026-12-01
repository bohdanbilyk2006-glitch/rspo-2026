"""Рамка повідомлення: як відділити одне повідомлення від наступного в потоці TCP.

Формат: 4 байти довжини (big-endian) + JSON у UTF-8.

    nadislaty(sock, {"dia": "stan"})
    vidpovid = otrymaty(sock)

`otrymaty` читає заголовок і тіло повідомлення за вказаною довжиною.
Перевірка: `python perevirka_ramky.py`.

Цей файл імпортують `koordynator.py`, `pratsivnyk.py` і `sposterigach.py`.
Брокер має власну рамку й від цього файлу не залежить.
"""

import json
import os
import socket
import struct

HOST = os.environ.get("BROKER_HOST", "127.0.0.1")   # у контейнерах — ім'я служби брокера


def nadislaty(sock, obj):
    """Повідомлення = довжина (4 байти) + сам JSON. sendall, а не send: send може
    відправити лише частину й повернути, скільки встиг."""
    dani = json.dumps(obj, ensure_ascii=False).encode()
    sock.sendall(struct.pack(">I", len(dani)) + dani)


def otrymaty_rivno(sock, kilkist):
    """Прочитати рівно вказану кількість байтів."""
    dani = bytearray()
    while len(dani) < kilkist:
        chastyna = sock.recv(kilkist - len(dani))
        if not chastyna:
            raise ConnectionError("з'єднання закрито")
        dani.extend(chastyna)
    return dani


def otrymaty(sock):
    """Прочитати одне повідомлення JSON з потоку TCP."""
    zaholovok = otrymaty_rivno(sock, 4)
    dovzhyna, = struct.unpack(">I", zaholovok)
    dani = otrymaty_rivno(sock, dovzhyna)
    return json.loads(dani.decode("utf-8"))


# --------------------------------------------------------- зручні обгортки

def pidkliuchytys(port, taimaut=None):
    sock = socket.create_connection((HOST, port), timeout=taimaut)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return sock


def zapyt(sock, obj):
    """Надіслати запит і дочекатись відповіді — синхронно, як RPC."""
    nadislaty(sock, obj)
    return otrymaty(sock)
