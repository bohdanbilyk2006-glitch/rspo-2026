"""Перевірка повторної видачі та збору смуг без запуску стенда."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from broker import Broker
from koordynator import rozislaty, zibraty


class Perevirka(unittest.TestCase):
    def setUp(self):
        self.b = Broker(True, 0, vydymist=2)
        self.p1, self.p2 = object(), object()
        self.smuha = {"zapusk": "test", "y0": 10, "y1": 20}
        self.b.poklasty("zavdannya", self.smuha)

    def test_obryv(self):
        self.b.vzyaty("zavdannya", 0, self.p2)
        self.assertEqual(self.b.povernuty_nepidtverdzheni(self.p2), 1)
        mid, dani = self.b.vzyaty("zavdannya", 0, self.p1)
        self.assertEqual(dani, self.smuha)
        self.assertFalse(self.b.pidtverdyty(mid, self.p2))
        self.assertTrue(self.b.pidtverdyty(mid, self.p1))
        self.assertEqual(self.b.povernuty_nepidtverdzheni(self.p1), 0)

    @patch("broker.time.monotonic")
    def test_pauza(self, chas):
        chas.return_value = 10
        staryi, _ = self.b.vzyaty("zavdannya", 0, self.p2)
        chas.return_value = 11.99
        self.b.povernuty_prostrocheni()
        self.assertIsNone(self.b.vzyaty("zavdannya", 0, self.p1))
        chas.return_value = 12.01
        self.b.povernuty_prostrocheni()
        novyi, dani = self.b.vzyaty("zavdannya", 0, self.p1)
        self.assertEqual(dani, self.smuha)
        self.assertNotEqual(staryi, novyi)
        self.assertFalse(self.b.pidtverdyty(staryi, self.p2))
        self.assertTrue(self.b.pidtverdyty(novyi, self.p1))

    @patch("koordynator.zapyt")
    def test_pislia_vidmovy_brokera(self, zapyt):
        # Із 5 рядків готові 0 і 1. Остання смуга коротша.
        ryadky = [[1], [2], None, None, None]
        self.assertEqual(rozislaty(None, "test", ryadky, 2), 2)
        smuhy = [v.args[1]["dani"] for v in zapyt.call_args_list]
        self.assertEqual([(z["y0"], z["y1"]) for z in smuhy], [(2, 4), (4, 5)])

    def test_bez_taimautu(self):
        self.b.vydymist = 0
        self.b.vzyaty("zavdannya", 0, self.p2)
        self.b.povernuty_prostrocheni()
        self.assertIsNone(self.b.vzyaty("zavdannya", 0, self.p1))
        self.assertEqual(self.b.povernuty_nepidtverdzheni(self.p2), 1)

    @patch("koordynator.zapyt")
    def test_dublikat(self, zapyt):
        def rezultat(zapusk, y):
            return {"ok": True, "dani": {"zapusk": zapusk, "y0": y, "ryadky": [[y]],
                                          "pratsivnyk": "P1"}}

        zapyt.side_effect = [rezultat("staryi", 1), rezultat("test", 0),
                             rezultat("test", 0), rezultat("test", 1)]
        ryadky = [None, None]
        stat = {"gotovo": 0, "dublikativ": 0, "chuzhykh": 0, "hto": {}}
        zibraty(None, SimpleNamespace(bez_postupu=True, taimaut=1), "test", ryadky, stat)
        self.assertEqual(ryadky, [[0], [1]])
        self.assertEqual(stat, {"gotovo": 2, "dublikativ": 1, "chuzhykh": 1, "hto": {"P1": 2}})


if __name__ == "__main__":
    unittest.main(verbosity=2)
