"""Показ на швидкому ПК. Спершу в іншому терміналі запустіть python zapuskach.py up.

    python pokaz.py stop P2
    python pokaz.py pauza P2 15
    python pokaz.py stop broker
"""

import argparse
import re
import subprocess
import sys
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

from zapuskach import nadislaty

TEKA = Path(__file__).resolve().parent


def smuhy(koordynator, zhurnaly, imena, mezha):
    while time.monotonic() < mezha:
        for imya in imena:
            for riadok in zhurnaly[imya]:
                m = re.match(r"(\S+) \[\w+\] запуск (\S+) [^\w\s] беру рядки (\d+)-(\d+)", riadok)
                if m:
                    yield imya, *m.groups()
        if koordynator.poll() is not None:
            break
        time.sleep(0.005)


def pokaz(k, zhurnaly, komanda, mezha):
    # У центрі зображення обчислення довші, тому встигаємо зупинити P2.
    for _, _, zapusk, y0, y1 in smuhy(k, zhurnaly, ["P2"], mezha):
        if 300 <= int(y0) <= 500 and k.poll() is None:
            break
    else:
        sys.exit("P2 не отримав потрібну смугу під час показу.")

    start = datetime.now()
    v = nadislaty(komanda)
    if not v["ok"]:
        sys.exit(v["chomu"])
    print(f"{start.isoformat(timespec='milliseconds')}, P2 взяв рядки {y0}-{y1},"
          f" команда {' '.join(sys.argv[1:])}", flush=True)
    if komanda["imya"] == "broker":
        return

    for imya, chas, nomer, a, b in smuhy(k, zhurnaly, ["P1", "P3"], mezha):
        if (nomer, a, b) == (zapusk, y0, y1):
            interval = (datetime.fromisoformat(chas) - start).total_seconds()
            print(f"{chas}, {imya} повторно взяв рядки {a}-{b} "
                  f"через {interval:.3f} с після команди", flush=True)
            return
    sys.exit("Не вдалося побачити повторну видачу смуги.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dia", choices=["stop", "pauza"])
    p.add_argument("imya", choices=["P2", "broker"])
    p.add_argument("sekund", nargs="?", type=int)
    a = p.parse_args()
    if a.dia == "pauza" and (a.imya != "P2" or not a.sekund or a.sekund < 1):
        p.error("приклад паузи - pauza P2 15")
    if a.dia == "stop" and a.sekund is not None:
        p.error("для stop вкажіть тільки вузол")

    stan = nadislaty({"dia": "stan"})
    if any(v["stan"] != "працює" for v in stan["vuzly"]):
        sys.exit("Дочекайтесь, поки всі вузли запрацюють. Перевірка - python zapuskach.py stan")

    with ExitStack() as stek:
        zhurnaly = {}
        for imya in ("P1", "P2", "P3"):
            f = stek.enter_context((TEKA / "zhurnaly" / f"{imya}.log").open(encoding="utf-8"))
            f.seek(0, 2)  # Пропускаємо записи попередніх запусків.
            zhurnaly[imya] = f
        k = subprocess.Popen([sys.executable, "koordynator.py", "--shmatok", "10"], cwd=TEKA)
        mezha = time.monotonic() + 60
        try:
            pokaz(k, zhurnaly, vars(a), mezha)
            return k.wait(timeout=max(0, mezha - time.monotonic()))
        except subprocess.TimeoutExpired:
            sys.exit("Координатор не завершився за 60 с.")
        finally:
            if k.poll() is None:
                k.kill()
                k.wait()


if __name__ == "__main__":
    sys.exit(main())
