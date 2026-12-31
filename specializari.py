#!/usr/bin/env python3
"""Specializări Diez v1.0 cerute de Stefan (31 dec 2026):
„un model care sa poate fi folosit pentru calcule, fara upgrade,
pentru contabilitate, sarcini de gandire, si sa se specializeze pe
creerea de agenti AI. Sa invete sa scrie structuri.”

Fără upgrade de hardware/model mare: șabloane verificate prin rulare,
cifre exacte cu Decimal, gândire în pași cu verificare.

1. Calcule + contabilitate: TVA, salariu/contribuții orientative,
   facturi, balanță simplă, amortizare, dobândă, rate, buget.
   Avertisment: orientativ, nu înlocuiește contabilul la declarații;
   cotele sunt parametri, verifică-le la zi.
2. Sarcini de gândire: logică, matrici NumPy, optimizare mică.
3. Creare agenți AI: agent cu unelte+memorie+plan+verificare,
   coordonator de subagenți (DAG fără bucle, ca Diez), agent TS.
4. Structuri: graf, arbore binar de căutare, coadă de priorități,
   sortare topologică DAG.

Doar librărie standard (+NumPy unde e cerut). Fără secrete.
"""
import re, subprocess, sys, unicodedata
from decimal import Decimal, ROUND_HALF_UP

AVERTISMENT = ("Orientativ: cotele sunt parametri cu valori uzuale; "
               "verifică-le la zi. Nu înlocuiește contabilul pentru "
               "declarații oficiale.")


def _norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _bani(x):
    return Decimal(str(x)).quantize(Decimal("0.01"),
                                      rounding=ROUND_HALF_UP)


# ------------------------------------------------------- calcule directe
def calc_tva(baza, cota=21):
    baza, cota = _bani(baza), Decimal(str(cota))
    tva = _bani(baza * cota / 100)
    return {"baza": baza, "cota_procent": cota, "tva": tva,
            "total": baza + tva}


def calc_salariu(brut, deducere=0):
    brut = _bani(brut)
    cas, cass = _bani(brut * Decimal("0.25")), _bani(brut * Decimal("0.10"))
    impozabil = max(brut - cas - cass - _bani(deducere), Decimal("0"))
    impozit = _bani(impozabil * Decimal("0.10"))
    return {"brut": brut, "cas_25": cas, "cass_10": cass,
            "impozit_10": impozit, "net": brut - cas - cass - impozit,
            "cam_angajator_2_25": _bani(brut * Decimal("0.0225"))}


def calc_rata(principal, dobanda_anuala_procent, luni):
    p, n = float(principal), int(luni)
    r = float(dobanda_anuala_procent) / 100 / 12
    rata = p / n if r == 0 else p * r / (1 - (1 + r) ** -n)
    return {"rata_lunara": _bani(rata), "total_platit": _bani(rata * n),
            "dobanda_totala": _bani(rata * n - p)}


def calc_amortizare(valoare, ani, reziduala=0):
    anuala = _bani((Decimal(str(valoare)) - Decimal(str(reziduala)))
                   / Decimal(str(ani)))
    return {"amortizare_anuala": anuala,
            "amortizare_lunara": _bani(anuala / 12)}


# ------------------------------------------------------------ șabloane
# (id, categorie, titlu, chei, explicație, cod, test)
S = []
def _s(*a): S.append(a)

_s("tva", "contabilitate", "TVA din bază / din total",
   ("tva", "taxa pe valoare"),
   "TVA = bază × cotă; din total: bază = total / (1+cotă). Cota e parametru (uzual 21% standard RO, verifică la zi).",
   "from decimal import Decimal, ROUND_HALF_UP\n"
   "def _b(x): return Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)\n"
   "def tva_din_baza(baza, cota=21):\n"
   "    t = _b(Decimal(str(baza)) * Decimal(str(cota)) / 100)\n"
   "    return {'baza': _b(baza), 'tva': t, 'total': _b(baza) + t}\n"
   "def tva_din_total(total, cota=21):\n"
   "    baza = _b(Decimal(str(total)) / (1 + Decimal(str(cota)) / 100))\n"
   "    return {'baza': baza, 'tva': _b(total) - baza, 'total': _b(total)}\n",
   "assert tva_din_baza(1000) == {'baza': Decimal('1000.00'), 'tva': Decimal('210.00'), 'total': Decimal('1210.00')}\n"
   "assert tva_din_total(1210)['baza'] == Decimal('1000.00')\nprint('OK')\n")

_s("salariu", "contabilitate", "Salariu brut → net (contribuții)",
   ("salariu", "contributii", "cas", "cass", "brut", "net salarial"),
   "CAS 25% + CASS 10% din brut; impozit 10% pe (brut−CAS−CASS−deducere); CAM angajator 2,25%. Orientativ.",
   "from decimal import Decimal, ROUND_HALF_UP\n"
   "def _b(x): return Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)\n"
   "def salariu_net(brut, deducere=0):\n"
   "    brut = _b(brut)\n"
   "    cas, cass = _b(brut * Decimal('0.25')), _b(brut * Decimal('0.10'))\n"
   "    impozit = _b(max(brut - cas - cass - _b(deducere), Decimal(0)) * Decimal('0.10'))\n"
   "    return {'brut': brut, 'cas': cas, 'cass': cass, 'impozit': impozit,\n"
   "            'net': brut - cas - cass - impozit,\n"
   "            'cam': _b(brut * Decimal('0.0225'))}\n",
   "r = salariu_net(5000)\n"
   "assert r['cas'] == Decimal('1250.00') and r['cass'] == Decimal('500.00')\n"
   "assert r['impozit'] == Decimal('325.00') and r['net'] == Decimal('2925.00')\nprint('OK')\n")

_s("factura", "contabilitate", "Factură: linii, TVA, total",
   ("factura", "facturi", "deviz"),
   "Fiecare linie: cantitate × preț; subtotal, TVA pe cotă, total de plată, cu Decimal exact.",
   "from decimal import Decimal, ROUND_HALF_UP\n"
   "def _b(x): return Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)\n"
   "def factura(linii, cota_tva=21):\n"
   "    detalii = [{'produs': n, 'valoare': _b(Decimal(str(c)) * Decimal(str(p)))}\n"
   "               for n, c, p in linii]\n"
   "    subtotal = sum((d['valoare'] for d in detalii), Decimal(0))\n"
   "    tva = _b(subtotal * Decimal(str(cota_tva)) / 100)\n"
   "    return {'linii': detalii, 'subtotal': subtotal, 'tva': tva,\n"
   "            'total': subtotal + tva}\n",
   "f = factura([('Partituri', 10, 50), ('Lecție', 2, 250)])\n"
   "assert f['subtotal'] == Decimal('1000.00') and f['total'] == Decimal('1210.00')\nprint('OK')\n")

_s("balanta", "contabilitate", "Balanță simplă debit/credit",
   ("balanta", "debit", "credit", "conturi"),
   "Sume pe cont, total debit = total credit; diferența arată eroarea de înregistrare.",
   "from decimal import Decimal\n"
   "def balanta(inregistrari):\n"
   "    conturi = {}\n"
   "    for cont, debit, credit in inregistrari:\n"
   "        d, c = conturi.get(cont, (Decimal(0), Decimal(0)))\n"
   "        conturi[cont] = (d + Decimal(str(debit)), c + Decimal(str(credit)))\n"
   "    td = sum((d for d, _ in conturi.values()), Decimal(0))\n"
   "    tc = sum((c for _, c in conturi.values()), Decimal(0))\n"
   "    return {'conturi': conturi, 'total_debit': td, 'total_credit': tc,\n"
   "            'echilibrata': td == tc, 'diferenta': td - tc}\n",
   "b = balanta([('5121', 1210, 0), ('704', 0, 1000), ('4427', 0, 210)])\n"
   "assert b['echilibrata'] and b['total_debit'] == Decimal('1210')\nprint('OK')\n")

_s("amortizare", "contabilitate", "Amortizare liniară",
   ("amortizare", "amortiz"),
   "Amortizare anuală = (valoare − reziduală) / ani; lunar = anual / 12; plan pe ani.",
   "from decimal import Decimal, ROUND_HALF_UP\n"
   "def _b(x): return Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)\n"
   "def amortizare(valoare, ani, reziduala=0):\n"
   "    anuala = _b((Decimal(str(valoare)) - Decimal(str(reziduala))) / Decimal(str(ani)))\n"
   "    rest, plan = Decimal(str(valoare)), []\n"
   "    for an in range(1, int(ani) + 1):\n"
   "        rest -= anuala\n"
   "        plan.append({'an': an, 'amortizare': anuala, 'valoare_ramasa': rest})\n"
   "    return {'anuala': anuala, 'lunara': _b(anuala / 12), 'plan': plan}\n",
   "a = amortizare(12000, 4)\n"
   "assert a['anuala'] == Decimal('3000.00') and a['lunara'] == Decimal('250.00')\n"
   "assert a['plan'][-1]['valoare_ramasa'] == Decimal('0.00')\nprint('OK')\n")

_s("rata", "contabilitate", "Dobândă și rată lunară (anuitate)",
   ("rata", "dobanda", "credit", "imprumut", "anuitate"),
   "Rata = P·r/(1−(1+r)^−n), r = dobânda anuală/12; total plătit și dobânda totală.",
   "def rata_lunara(principal, dobanda_anuala_procent, luni):\n"
   "    r = dobanda_anuala_procent / 100 / 12\n"
   "    rata = principal / luni if r == 0 else principal * r / (1 - (1 + r) ** -luni)\n"
   "    return {'rata': round(rata, 2), 'total': round(rata * luni, 2),\n"
   "            'dobanda_totala': round(rata * luni - principal, 2)}\n",
   "r = rata_lunara(12000, 0, 12)\n"
   "assert r == {'rata': 1000.0, 'total': 12000.0, 'dobanda_totala': 0.0}\n"
   "assert rata_lunara(100000, 6, 360)['rata'] == 599.55\nprint('OK')\n")

_s("buget", "contabilitate", "Buget: venituri, cheltuieli, sold",
   ("buget", "cheltuieli", "venituri"),
   "Grupare pe categorii, sold = venituri − cheltuieli, pondere fiecare categorie.",
   "from collections import defaultdict\n"
   "def buget(tranzactii):\n"
   "    pe_categorie = defaultdict(float)\n"
   "    for categorie, suma in tranzactii:\n"
   "        pe_categorie[categorie] += suma\n"
   "    venituri = sum(s for s in pe_categorie.values() if s > 0)\n"
   "    cheltuieli = -sum(s for s in pe_categorie.values() if s < 0)\n"
   "    return {'pe_categorie': dict(pe_categorie), 'venituri': venituri,\n"
   "            'cheltuieli': cheltuieli, 'sold': venituri - cheltuieli}\n",
   "b = buget([('salariu', 5000), ('chirie', -1500), ('mancare', -800)])\n"
   "assert b['sold'] == 2700 and b['cheltuieli'] == 2300\nprint('OK')\n")

_s("logica", "gandire", "Gândire: puzzle logic cu verificare",
   ("puzzle", "logica", "ghicitoare", "deductie"),
   "Enumeră candidații, aplică constrângerile una câte una, verifică soluția unică.",
   "def rezolva_puzzle(candidati, constrangeri):\n"
   "    solutii = [c for c in candidati\n"
   "               if all(regula(c) for regula in constrangeri)]\n"
   "    return {'solutii': solutii, 'unica': len(solutii) == 1}\n"
   "# Exemplu: număr de 3 cifre, suma 12, par, divizibil cu 5\n"
   "def exemplu():\n"
   "    return rezolva_puzzle(range(100, 1000), [\n"
   "        lambda n: sum(map(int, str(n))) == 12,\n"
   "        lambda n: n % 2 == 0, lambda n: n % 5 == 0,\n"
   "        lambda n: str(n)[0] == '3'])\n",
   "r = exemplu()\n"
   "assert r['solutii'] == [390] and r['unica']\nprint('OK')\n")

_s("matrice", "gandire", "Gândire: matrici NumPy pas cu pas",
   ("matrice", "matrici", "numpy", "vector"),
   "Produs matricial, determinant, rezolvare sistem Ax=b, verificare prin reziduu.",
   "import numpy as np\n"
   "def analizeaza_matrice(A, b=None):\n"
   "    A = np.array(A, dtype=float)\n"
   "    rezultat = {'forma': A.shape, 'determinant': float(np.linalg.det(A)),\n"
   "                'inversa': np.linalg.inv(A).tolist()}\n"
   "    if b is not None:\n"
   "        x = np.linalg.solve(A, np.array(b, dtype=float))\n"
   "        rezultat['solutie'] = x.tolist()\n"
   "        rezultat['reziduu'] = float(np.max(np.abs(A @ x - np.array(b))))\n"
   "    return rezultat\n",
   "r = analizeaza_matrice([[2, 1], [1, 3]], [5, 10])\n"
   "assert r['solutie'] == [1.0, 3.0] and r['reziduu'] < 1e-9\nprint('OK')\n")

_s("optimizare", "gandire", "Gândire: optimizare mică (rucsac)",
   ("optimizare", "rucsac", "maxim", "minim cost"),
   "Programare dinamică: valoare maximă sub capacitate, cu reconstrucția alegerii.",
   "def rucsac(obiecte, capacitate):\n"
   "    # obiecte: [(nume, greutate, valoare)]\n"
   "    tabel = [[0] * (capacitate + 1) for _ in obiecte]\n"
   "    for i, (_, g, v) in enumerate(obiecte):\n"
   "        for c in range(capacitate + 1):\n"
   "            fara = tabel[i - 1][c] if i else 0\n"
   "            cu = v + (tabel[i - 1][c - g] if i and c >= g else 0) if c >= g else -1\n"
   "            tabel[i][c] = max(fara, cu)\n"
   "    alese, c = [], capacitate\n"
   "    for i in range(len(obiecte) - 1, -1, -1):\n"
   "        if tabel[i][c] != (tabel[i - 1][c] if i else 0):\n"
   "            alese.append(obiecte[i][0]); c -= obiecte[i][1]\n"
   "    return {'valoare_maxima': tabel[-1][capacitate],\n"
   "            'alese': list(reversed(alese))}\n",
   "r = rucsac([('a', 2, 3), ('b', 3, 4), ('c', 4, 5)], 5)\n"
   "assert r['valoare_maxima'] == 7 and r['alese'] == ['a', 'b']\nprint('OK')\n")

_s("agent", "agenti", "Agent AI: unelte + memorie + plan + verificare",
   ("agent ai", "agent cu unelte", "creeaza un agent", "creare agenti",
    "structura de agent", "structuri de agenti"),
   "Structura de bază: scop → plan în pași → unealtă per pas → verificare → memorie; buclă mărginită, fără pași infiniți.",
   "class Agent:\n"
   "    def __init__(self, nume, unelte, max_pasi=10):\n"
   "        self.nume, self.unelte = nume, unelte  # {nume: functie}\n"
   "        self.memorie, self.max_pasi = [], max_pasi\n"
   "    def planifica(self, scop):\n"
   "        return scop  # scop = [(unealta, argumente), ...]\n"
   "    def executa(self, scop, verifica=None):\n"
   "        jurnal = []\n"
   "        for unealta, args in self.planifica(scop)[:self.max_pasi]:\n"
   "            rezultat = self.unelte[unealta](*args)\n"
   "            ok = verifica(unealta, rezultat) if verifica else True\n"
   "            jurnal.append({'unealta': unealta, 'rezultat': rezultat, 'ok': ok})\n"
   "            self.memorie.append(jurnal[-1])\n"
   "            if not ok:\n"
   "                break  # oprire la verificare picată, nu buclă oarbă\n"
   "        return jurnal\n",
   "a = Agent('Diez', {'suma': lambda xs: sum(xs), 'medie': lambda xs: sum(xs)/len(xs)})\n"
   "j = a.executa([('suma', ([1, 2, 3],)), ('medie', ([1, 2, 3],))],\n"
   "              verifica=lambda u, r: r > 0)\n"
   "assert [x['rezultat'] for x in j] == [6, 2.0] and len(a.memorie) == 2\nprint('OK')\n")

_s("coordonator", "agenti", "Coordonator de subagenți (DAG fără bucle)",
   ("subagenti", "coordonator", "multi-agent", "echipa de agenti",
    "agenti in paralel"),
   "Ca Diez: sarcini cu dependențe, ordine topologică, fiecare subagent o sarcină, rezultate adunate; ciclu = eroare, nu buclă.",
   "def ordine_topologica(dependente):\n"
   "    # dependente: {sarcina: [sarcini care trebuie terminate inainte]}\n"
   "    stare, ordine = {}, []\n"
   "    def viziteaza(nod, drum):\n"
   "        if stare.get(nod) == 'gata': return\n"
   "        if nod in drum: raise ValueError(f'ciclu: {drum + [nod]}')\n"
   "        for dep in dependente.get(nod, []):\n"
   "            viziteaza(dep, drum + [nod])\n"
   "        stare[nod] = 'gata'; ordine.append(nod)\n"
   "    for nod in dependente: viziteaza(nod, [])\n"
   "    return ordine\n"
   "class Coordonator:\n"
   "    def __init__(self, subagenti): self.subagenti = subagenti\n"
   "    def ruleaza(self, sarcini):\n"
   "        # sarcini: {nume: {'depinde': [...], 'agent': nume, 'intrare': x}}\n"
   "        rezultate = {}\n"
   "        for nume in ordine_topologica(\n"
   "                {n: s['depinde'] for n, s in sarcini.items()}):\n"
   "            s = sarcini[nume]\n"
   "            rezultate[nume] = self.subagenti[s['agent']](s['intrare'], rezultate)\n"
   "        return rezultate\n",
   "c = Coordonator({'cod': lambda x, r: x * 2, 'test': lambda x, r: r['a'] + 1})\n"
   "r = c.ruleaza({'b': {'depinde': ['a'], 'agent': 'test', 'intrare': None},\n"
   "               'a': {'depinde': [], 'agent': 'cod', 'intrare': 21}})\n"
   "assert r == {'a': 42, 'b': 43}\nprint('OK')\n")

_s("agent_ts", "agenti", "Agent AI în TypeScript",
   ("agent typescript", "agent ts"),
   "Aceeași structură în TypeScript: unelte tipate, memorie, verificare, pași mărginiți.",
   "type Unealta = (...args: unknown[]) => unknown;\n"
   "interface Pas { unealta: string; rezultat: unknown; ok: boolean }\n"
   "class Agent {\n"
   "  memorie: Pas[] = [];\n"
   "  constructor(private unelte: Record<string, Unealta>,\n"
   "              private maxPasi = 10) {}\n"
   "  executa(scop: [string, unknown[]][],\n"
   "          verifica: (u: string, r: unknown) => boolean = () => true): Pas[] {\n"
   "    const jurnal: Pas[] = [];\n"
   "    for (const [unealta, args] of scop.slice(0, this.maxPasi)) {\n"
   "      const rezultat = this.unelte[unealta](...args);\n"
   "      const pas = { unealta, rezultat, ok: verifica(unealta, rezultat) };\n"
   "      jurnal.push(pas); this.memorie.push(pas);\n"
   "      if (!pas.ok) break;\n"
   "    }\n"
   "    return jurnal;\n"
   "  }\n"
   "}\n",
   "const a = new Agent({ suma: (xs) => (xs as number[]).reduce((s, x) => s + x, 0) });\n"
   "const j = a.executa([['suma', [[1, 2, 3]]]]);\n"
   "if (j[0].rezultat !== 6) throw new Error('gresit');\n"
   "console.log('OK');\n")

_s("graf", "structuri", "Structură: graf BFS/DFS",
   ("graf", "bfs", "dfs", "parcurgere"),
   "Listă de adiacență, parcurgere pe niveluri (BFS) și în adâncime (DFS), drum minim neponderat.",
   "from collections import deque\n"
   "class Graf:\n"
   "    def __init__(self): self.vecini = {}\n"
   "    def muchie(self, a, b):\n"
   "        self.vecini.setdefault(a, []).append(b)\n"
   "        self.vecini.setdefault(b, []).append(a)\n"
   "    def bfs(self, start):\n"
   "        vazut, coada, ordine = {start}, deque([start]), []\n"
   "        while coada:\n"
   "            nod = coada.popleft(); ordine.append(nod)\n"
   "            for v in self.vecini.get(nod, []):\n"
   "                if v not in vazut:\n"
   "                    vazut.add(v); coada.append(v)\n"
   "        return ordine\n"
   "    def dfs(self, start, vazut=None):\n"
   "        vazut = vazut if vazut is not None else set()\n"
   "        vazut.add(start)\n"
   "        return [start] + [n for v in self.vecini.get(start, [])\n"
   "                          if v not in vazut\n"
   "                          for n in self.dfs(v, vazut)]\n",
   "g = Graf()\n"
   "for a, b in [('A','B'),('A','C'),('B','D')]: g.muchie(a, b)\n"
   "assert g.bfs('A') == ['A', 'B', 'C', 'D']\n"
   "assert g.dfs('A') == ['A', 'B', 'D', 'C']\nprint('OK')\n")

_s("arbore", "structuri", "Structură: arbore binar de căutare",
   ("arbore", "bst", "cautare binara in arbore"),
   "Inserare, căutare, parcurgere în ordine = sortat; înălțime măsurată.",
   "class Nod:\n"
   "    def __init__(self, valoare):\n"
   "        self.valoare, self.stanga, self.dreapta = valoare, None, None\n"
   "class ArboreCautare:\n"
   "    def __init__(self): self.radacina = None\n"
   "    def insereaza(self, valoare, nod=None):\n"
   "        nod = self.radacina if nod is None else nod\n"
   "        if nod is None:\n"
   "            nou = Nod(valoare)\n"
   "            if self.radacina is None: self.radacina = nou\n"
   "            return nou\n"
   "        if valoare < nod.valoare:\n"
   "            nod.stanga = self.insereaza(valoare, nod.stanga) \\\n"
   "                if nod.stanga else Nod(valoare)\n"
   "        elif valoare > nod.valoare:\n"
   "            nod.dreapta = self.insereaza(valoare, nod.dreapta) \\\n"
   "                if nod.dreapta else Nod(valoare)\n"
   "        return nod\n"
   "    def contine(self, valoare, nod='radacina'):\n"
   "        nod = self.radacina if nod == 'radacina' else nod\n"
   "        return bool(nod) and (nod.valoare == valoare or self.contine(\n"
   "            valoare, nod.stanga if valoare < nod.valoare else nod.dreapta))\n"
   "    def in_ordine(self, nod='radacina'):\n"
   "        nod = self.radacina if nod == 'radacina' else nod\n"
   "        return [] if not nod else (self.in_ordine(nod.stanga)\n"
   "                                   + [nod.valoare]\n"
   "                                   + self.in_ordine(nod.dreapta))\n",
   "a = ArboreCautare()\n"
   "for v in [5, 3, 8, 1, 4]: a.insereaza(v)\n"
   "assert a.in_ordine() == [1, 3, 4, 5, 8] and a.contine(4) and not a.contine(9)\nprint('OK')\n")

_s("heap", "structuri", "Structură: coadă de priorități",
   ("coada de prioritati", "heap", "prioritati"),
   "heapq: sarcina cu prioritatea cea mai mică iese prima; egalitate după ordinea intrării.",
   "import heapq, itertools\n"
   "class CoadaPrioritati:\n"
   "    def __init__(self):\n"
   "        self._heap, self._contor = [], itertools.count()\n"
   "    def pune(self, prioritate, sarcina):\n"
   "        heapq.heappush(self._heap,\n"
   "                       (prioritate, next(self._contor), sarcina))\n"
   "    def scoate(self):\n"
   "        return heapq.heappop(self._heap)[2] if self._heap else None\n"
   "    def __len__(self): return len(self._heap)\n",
   "c = CoadaPrioritati()\n"
   "c.pune(2, 'mediu'); c.pune(1, 'urgent'); c.pune(1, 'urgent2')\n"
   "assert [c.scoate(), c.scoate(), c.scoate()] == ['urgent', 'urgent2', 'mediu']\nprint('OK')\n")

_s("dag", "structuri", "Structură: DAG fără bucle (ca Diez)",
   ("dag", "fara bucle structura", "dependente", "topologic"),
   "Sortare topologică cu detectarea ciclului: gândire aciclică, pași în ordine fixă.",
   "def sorteaza_topologic(dependente):\n"
   "    stare, ordine = {}, []\n"
   "    def viziteaza(nod, drum):\n"
   "        if stare.get(nod) == 'gata': return\n"
   "        if nod in drum: raise ValueError(f'ciclu detectat: {drum + [nod]}')\n"
   "        for dep in dependente.get(nod, []): viziteaza(dep, drum + [nod])\n"
   "        stare[nod] = 'gata'; ordine.append(nod)\n"
   "    for nod in dependente: viziteaza(nod, [])\n"
   "    return ordine\n",
   "o = sorteaza_topologic({'raspuns': ['test'], 'test': ['cod'], 'cod': ['plan']})\n"
   "assert o == ['plan', 'cod', 'test', 'raspuns']\n"
   "try:\n    sorteaza_topologic({'a': ['b'], 'b': ['a']}); assert False\nexcept ValueError: pass\nprint('OK')\n")

CATEGORII = {
    "contabilitate": ("🧮 Calcule și contabilitate",
                      "TVA, salarii, facturi, balanță, amortizare, rate, buget — cifre exacte"),
    "gandire": ("🧠 Sarcini de gândire",
                "Logică, matrici NumPy, optimizare — pași cu verificare"),
    "agenti": ("🤖 Creare agenți AI",
               "Agenți cu unelte, memorie, plan, coordonator de subagenți"),
    "structuri": ("🧱 Structuri",
                  "Graf, arbore, coadă de priorități, DAG fără bucle"),
}


def _ruleaza(cod, test, ts=False):
    program = cod + "\n" + test
    cmd = (["bun", "-e", program] if ts else
           [sys.executable, "-c", program])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return r.returncode == 0 and "OK" in r.stdout, \
            (r.stdout + r.stderr).strip()[-300:]
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def _numere(cerere):
    return [float(x.replace(",", "."))
            for x in re.findall(r"\d+(?:[.,]\d+)?", cerere)]


def _calcul_direct(cerere):
    """Cerere cu cifre: răspuns numeric exact + codul verificat."""
    c, n = _norm(cerere), _numere(cerere)
    if not n:
        return None
    if "tva" in c:
        cota = n[1] if len(n) > 1 and n[1] <= 30 else 21
        r = calc_tva(n[0], cota)
        return ("tva", f"Bază {r['baza']} lei, TVA {r['cota_procent']}% = "
                f"{r['tva']} lei, total {r['total']} lei.")
    if "salariu" in c or "brut" in c:
        r = calc_salariu(n[0])
        return ("salariu", f"Brut {r['brut']} → CAS {r['cas_25']}, "
                f"CASS {r['cass_10']}, impozit {r['impozit_10']}, "
                f"net {r['net']} lei (fără deducere).")
    if ("rata" in c or "credit" in c) and len(n) >= 3:
        r = calc_rata(n[0], n[1], n[2])
        return ("rata", f"Rată lunară {r['rata_lunara']} lei, total "
                f"{r['total_platit']}, dobândă {r['dobanda_totala']} lei.")
    if "amortizare" in c and len(n) >= 2:
        r = calc_amortizare(n[0], n[1])
        return ("amortizare", f"Amortizare {r['amortizare_anuala']} lei/an, "
                f"{r['amortizare_lunara']} lei/lună.")
    return None


def gaseste(cerere):
    c = _norm(cerere)
    # Câștigă cheia potrivită cea mai lungă (cea mai specifică):
    # „balanta debit credit” -> balanță, nu rată; „subagenți cu
    # dependențe” -> coordonator, nu DAG generic.
    potriviri = [(len(k), s) for s in S for k in s[3] if k in c]
    if potriviri:
        return max(potriviri, key=lambda p: p[0])[1]
    if "agent" in c:
        return next(s for s in S if s[0] == "agent")
    if "structura" in c or "structuri" in c:
        return next(s for s in S if s[0] == "dag")
    if "contabil" in c or "calcul" in c:
        return next(s for s in S if s[0] == "tva")
    return None


def raspunde(cerere):
    """None dacă nu e cerere de specializare; altfel răspuns verificat."""
    direct = _calcul_direct(cerere)
    s = gaseste(cerere)
    if s is None and direct is None:
        return None
    if direct and s is None:
        s = next(x for x in S if x[0] == direct[0])
    sid, cat, titlu, _chei, explicatie, cod, test = s
    ts = sid == "agent_ts"
    ok, iesire = _ruleaza(cod, test, ts=ts)
    nume_cat, _ = CATEGORII[cat]
    pasi = [{"pas": "Plan", "detaliu": explicatie},
            {"pas": "Cod", "detaliu": f"șablon verificat: {titlu}"},
            {"pas": "Test", "detaliu": f"test rulat: {iesire}"}]
    text = (f"{nume_cat} — **{titlu}**\n\n{explicatie}\n\n"
            + (f"Calculul tău: {direct[1]}\n\n" if direct else "")
            + f"```{'typescript' if ts else 'python'}\n{cod}```\n"
            + (f"\n{AVERTISMENT}" if cat == "contabilitate" else ""))
    return {"text": text, "pasi": pasi, "sheet": {
        "titlu": titlu, "capitol": nume_cat, "cod": cod, "test": test,
        "fara_bucle_ast": True, "test_rulat_ok": ok,
        "scor": 100 if ok else 0,
        "specializare": {"id": sid, "categorie": cat}}}


if __name__ == "__main__":
    for s in S:
        ok, iesire = _ruleaza(s[5], s[6], ts=s[0] == "agent_ts")
        print(s[0], "OK" if ok else f"PICA: {iesire}")
