"""Reconstruieste datele originale din partile urcate in repo.
Ruleaza: python decodeaza.py  (in folderul date-stefan)
Verifica sha256 din inventar.json pentru fiecare fisier."""
import base64, hashlib, json, os
aici = os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(os.path.join(aici, 'inventar.json'), encoding='utf-8'))
for e in inv:
    if 'parti' not in e:
        continue
    brut = b''.join(open(os.path.join(aici, p), 'rb').read() for p in e['parti'])
    date = base64.decodebytes(brut) if e['tip'] == 'binar-base64' else brut
    tinta = os.path.join(aici, 'reconstruit', e['fisier'])
    os.makedirs(os.path.dirname(tinta), exist_ok=True)
    open(tinta, 'wb').write(date)
    ok = hashlib.sha256(date).hexdigest() == e['sha256']
    print(e['fisier'], len(date), 'sha256 OK' if ok else 'SHA256 DIFERIT!')
