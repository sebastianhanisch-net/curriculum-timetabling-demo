"""Zustand der Lokalsuche: Belegungszähler je Curriculum, Lehrkraft, Kurs-Tag und Raum, dazu das Delta eines Zugs.

Ein Zug setzt Vorlesung l auf (Periode p, Raum r); sitzt dort schon Vorlesung l2, tauschen beide die Plätze. Das Delta
rechnet nur die betroffenen Zeilen neu (`lokal`); `voll` rechnet alles neu. Tests prüfen jedes Delta gegen den Prüfer."""

from ctt_pruefer import GEWICHTE, HART


class Zustand:
    def __init__(self, inst, per=None, raum=None, w=GEWICHTE):
        I = inst
        self.I = I
        self.w = w
        self.PD = I.PD
        self.per = list(per) if per is not None else [-1] * I.nl
        self.raum = list(raum) if raum is not None else [-1] * I.nl
        self.belegt = [[-1] * I.nr for _ in range(I.nper)]   # Vorlesung je (Periode, Raum), −1 = frei
        self.cq = [[0] * I.nper for _ in range(I.nq)]         # Vorlesungen je (Curriculum, Periode)
        self.ct = [[0] * I.nper for _ in range(I.nt)]         # je (Lehrkraft, Periode)
        self.ccd = [[0] * I.D for _ in range(I.nc)]           # je (Kurs, Tag)
        self.frei = [I.nr] * I.nper
        self.lc = I.vorl_kurs
        self.tch = I.lehrkraft
        self.cc = I.kurs_curr
        self.unav = I.gesperrt
        self.stud = [k["stud"] for k in I.kurse]
        self.mwd = [k["mwd"] for k in I.kurse]
        self.caps = I.raeume
        for l in range(I.nl):
            if self.per[l] >= 0:
                if self.belegt[self.per[l]][self.raum[l]] >= 0:
                    raise ValueError("Raum doppelt belegt: der Zustand hält höchstens eine Vorlesung je Raum und Periode")
                self._zaehle(l, 1)
        self.kosten = self.voll()

    def _zaehle(self, l, s):
        c = self.lc[l]
        p = self.per[l]
        for q in self.cc[c]:
            self.cq[q][p] += s
        self.ct[self.tch[c]][p] += s
        self.ccd[c][p // self.PD] += s
        if s > 0:
            self.belegt[p][self.raum[l]] = l
            self.frei[p] -= 1
        else:
            self.belegt[p][self.raum[l]] = -1
            self.frei[p] += 1

    def lokal(self, Ls, Cs, Ps):
        """Kostenanteil, der von den Vorlesungen Ls, Kursen Cs und Perioden Ps abhängt (vor und nach einem Zug gleich abgegrenzt)."""
        w = self.w
        PD = self.PD
        tot = 0
        qs = set()
        ts = set()
        for c in Cs:
            qs.update(self.cc[c])
            ts.add(self.tch[c])
        tage = {p // PD for p in Ps}
        for q in qs:
            row = self.cq[q]
            for p in Ps:
                n = row[p]
                if n > 1:
                    tot += HART * n * (n - 1) // 2
            for d in tage:
                b, e = d * PD, d * PD + PD
                for s in range(b, e):
                    n = row[s]
                    if n and (s == b or row[s - 1] == 0) and (s == e - 1 or row[s + 1] == 0):
                        tot += w["iso"] * n
        for t in ts:
            row = self.ct[t]
            for p in Ps:
                n = row[p]
                if n > 1:
                    tot += HART * n * (n - 1) // 2
            for d in tage:
                erst = letzt = -1
                k = 0
                for s in range(d * PD, d * PD + PD):
                    if row[s]:
                        if erst < 0:
                            erst = s
                        letzt = s
                        k += 1
                if k:
                    tot += w["gap"] * (letzt - erst + 1 - k)
        for l in Ls:
            p = self.per[l]
            if p < 0:
                continue
            c = self.lc[l]
            if self.unav[c][p]:
                tot += HART
            o = self.stud[c] - self.caps[self.raum[l]]
            if o > 0:
                tot += w["rc"] * o
        for c in Cs:
            k = sum(1 for x in self.ccd[c] if x)
            if self.mwd[c] > k:
                tot += w["mwd"] * (self.mwd[c] - k)
        return tot

    def voll(self):
        """Alle Kosten aus den Zählern neu (zweiter Rechenweg neben dem Paar-Prüfer)."""
        I, w, PD = self.I, self.w, self.PD
        tot = 0
        for q in range(I.nq):
            row = self.cq[q]
            tot += sum(HART * n * (n - 1) // 2 for n in row if n > 1)
            for d in range(I.D):
                b, e = d * PD, d * PD + PD
                for s in range(b, e):
                    n = row[s]
                    if n and (s == b or row[s - 1] == 0) and (s == e - 1 or row[s + 1] == 0):
                        tot += w["iso"] * n
        for t in range(I.nt):
            row = self.ct[t]
            tot += sum(HART * n * (n - 1) // 2 for n in row if n > 1)
            for d in range(I.D):
                occ = [s for s in range(d * PD, d * PD + PD) if row[s]]
                if occ:
                    tot += w["gap"] * (occ[-1] - occ[0] + 1 - len(occ))
        for l in range(I.nl):
            p = self.per[l]
            if p < 0:
                tot += HART
                continue
            c = self.lc[l]
            if self.unav[c][p]:
                tot += HART
            o = self.stud[c] - self.caps[self.raum[l]]
            if o > 0:
                tot += w["rc"] * o
        for c in range(I.nc):
            k = sum(1 for x in self.ccd[c] if x)
            if self.mwd[c] > k:
                tot += w["mwd"] * (self.mwd[c] - k)
        return tot

    def zug(self, l, p, r):
        """Vorlesung l nach (p, r); eine dort sitzende Vorlesung tauscht auf den alten Platz. Gibt das Delta zurück."""
        p0, r0 = self.per[l], self.raum[l]
        l2 = self.belegt[p][r]
        lc = self.lc
        if l2 >= 0:
            Ls, Cs = (l, l2), (lc[l], lc[l2])
        else:
            Ls, Cs = (l,), (lc[l],)
        Ps = (p0, p) if p0 != p else (p,)
        vorher = self.lokal(Ls, Cs, Ps)
        self._zaehle(l, -1)
        if l2 >= 0:
            self._zaehle(l2, -1)
            self.per[l2], self.raum[l2] = p0, r0
        self.per[l], self.raum[l] = p, r
        self._zaehle(l, 1)
        if l2 >= 0:
            self._zaehle(l2, 1)
        d = self.lokal(Ls, Cs, Ps) - vorher
        self.kosten += d
        return d

    def einfuegen(self, l, p, r):
        """Nicht eingeplante Vorlesung l auf freien Platz (p, r). Delta enthält −1000 für die nun gesetzte Vorlesung."""
        c = self.lc[l]
        vorher = self.lokal((), (c,), (p,))
        self.per[l], self.raum[l] = p, r
        self._zaehle(l, 1)
        d = self.lokal((l,), (c,), (p,)) - vorher - HART
        self.kosten += d
        return d

    def entfernen(self, l):
        """Umkehrung von `einfuegen`."""
        c = self.lc[l]
        p = self.per[l]
        vorher = self.lokal((l,), (c,), (p,))
        self._zaehle(l, -1)
        self.per[l], self.raum[l] = -1, -1
        d = self.lokal((), (c,), (p,)) - vorher + HART
        self.kosten += d
        return d
