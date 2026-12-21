"""Як репліка зливає свою версію з чужою.

Версія — це dict:
    {"znach": <значення>, "ts": <час запису за годинником репліки>, "vuzol": "R1"}
Для журналу замірів `znach` — список записів {"id": "a1b2c3", "tekst": "...", "vuzol": "R1"}.

Перевірка: `python perevirka_zlyttia.py`.
"""


def ostannia(mia, chuzha):
    """останній запис виграє (LWW) — за часом репліки, при рівності — за іменем"""
    if mia is None:
        return chuzha
    if chuzha is None:
        return mia
    return max(mia, chuzha, key=lambda v: (v["ts"], v["vuzol"]))


def obyednaty(mia, chuzha):
    """журнал за id, решта значень за LWW"""
    nova = ostannia(mia, chuzha)
    if mia is None or chuzha is None:
        return nova
    a, b = mia["znach"], chuzha["znach"]
    if not isinstance(a, list) or not isinstance(b, list):
        return nova

    # Спільний запис має той самий id. Порядок на всіх копіях теж має збігатися.
    zapysy = {z["id"]: z for z in a + b}
    return {**nova, "znach": [zapysy[i] for i in sorted(zapysy)]}
