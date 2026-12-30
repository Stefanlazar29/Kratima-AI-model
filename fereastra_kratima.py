#!/usr/bin/env python3
"""Fereastra Kratima — chat local cu modelul, ca o fereastră Ollama.

Pornire:  python3 fereastra_kratima.py        (Windows: PORNESTE-KRATIMA.bat)
Apoi deschide http://127.0.0.1:11435 în browser.

API compatibil Ollama (pentru alte unelte):
  GET  /api/tags            lista modelelor
  POST /api/chat            {model, messages:[{role,content}], stream}
  POST /api/generate        {model, prompt, stream}
  GET  /v1/models           compatibil OpenAI
  POST /v1/chat/completions compatibil OpenAI

Modele: diez-cod (scrie cod/sarcini, clasificator+regăsire+șabloane verificate),
diez-aciclic (poziționare fără bucle, rezultate măsurate). Opțional, dacă
variabila KRATIMA_LLAMA_URL e setată (ex. http://127.0.0.1:8080/v1 pentru
llama.cpp sau http://127.0.0.1:11434/v1 pentru Ollama real), apare modelul
qwen-local care transmite cererea acolo. Nu e cerut pentru funcționare.

GitHub: butonul „Propune commit” rulează testele, arată fișierele și diff-ul,
iar commitul/push-ul local (git) se face DOAR după apăsarea „Aprobă (creator)”
de către Stefan. Fără git configurat, pregătește pachetul și spune cinstit.
Doar librărie standard Python; nimic de instalat.
"""
import json, os, re, subprocess, sys, time, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
from diez_cod import DiezCod  # noqa: E402

PORT = int(os.environ.get("KRATIMA_PORT", "11435"))
LLAMA_URL = os.environ.get("KRATIMA_LLAMA_URL", "").rstrip("/")
CALE_MODEL = os.environ.get(
    "KRATIMA_MODEL_COD",
    os.path.join(os.path.dirname(AICI), "date-locale", "model-cod.json"))
DIEZ = DiezCod(CALE_MODEL if os.path.exists(CALE_MODEL) else None)
PROPUNERI = {}


def modele():
    m = [{"name": "diez-cod", "model": "diez-cod",
          "details": {"family": "kratima", "parameter_size": "sabloane+TF-IDF"}},
         {"name": "diez-aciclic", "model": "diez-aciclic",
          "details": {"family": "kratima", "parameter_size": "97345"}}]
    if LLAMA_URL:
        m.append({"name": "qwen-local", "model": "qwen-local",
                  "details": {"family": "llama.cpp/ollama extern"}})
    return m


def raspuns_aciclic(cerere):
    cale = os.path.join(AICI, "rezultate.json")
    linii = ["Diez Aciclic — model de gândire fără bucle (DAG feed-forward) "
             "pentru poziționarea părților în grupul compus, pe tensori "
             "KD64 de exact 64 de octeți."]
    if os.path.exists(cale):
        r = json.load(open(cale, encoding="utf-8"))
        best = max(r["rezultate"], key=lambda x: x["acuratete_nonbaza"])
        linii.append(
            f"Măsurat pe test neatins ({r['test']} exemple): cel mai bun pe "
            f"non-bază e {best['model']} — {best['acuratete_toate']*100:.2f}% "
            f"toate părțile, {best['acuratete_nonbaza']*100:.2f}% non-bază, "
            f"top-3 {best['top3_toate']*100:.2f}%. Baseline anterior: "
            f"{r['baseline_anterior']['acuratete_toate']*100:.2f}% — cinstit, "
            f"nu e încă bătut pe toate părțile.")
    linii.append("Pași de gândire în ordine fixă: codare → poartă rol → semn "
                 "→ context → fuziune tanh 96 → decizie. Pentru cod, alege "
                 "modelul diez-cod.")
    return "\n\n".join(linii)


def raspuns_qwen(mesaje):
    corp = json.dumps({"model": os.environ.get("KRATIMA_LLAMA_MODEL", "qwen"),
                       "messages": mesaje, "stream": False}).encode()
    cerere = urllib.request.Request(
        LLAMA_URL + "/chat/completions", data=corp,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(cerere, timeout=300) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"]


def raspunde(model, mesaje):
    ultima = next((m["content"] for m in reversed(mesaje)
                   if m.get("role") == "user"), "")
    if model == "diez-aciclic":
        return {"text": raspuns_aciclic(ultima), "sheet": None, "pasi": []}
    if model == "qwen-local" and LLAMA_URL:
        return {"text": raspuns_qwen(mesaje), "sheet": None, "pasi": []}
    return DIEZ.raspunde(ultima)


def propune_commit():
    """Teste + fișiere + diff; fără commit. Aprobarea e separată."""
    teste = subprocess.run([sys.executable, "-c",
                            "from diez_cod import TOATE_SARCINILE;"
                            "from sistem_cod_local import fara_bucle, ruleaza_sarcina;"
                            "ok=sum(1 for *_,c,t in [(0,0,0,s[3],s[4]) for s in TOATE_SARCINILE]"
                            " if fara_bucle(c) and ruleaza_sarcina(c,t));"
                            "print(f'{ok}/{len(TOATE_SARCINILE)} sabloane OK')"],
                           capture_output=True, text=True, cwd=AICI, timeout=120)
    fisiere = sorted(f for f in os.listdir(AICI)
                     if os.path.isfile(os.path.join(AICI, f)))
    diff = ""
    git = subprocess.run(["git", "-C", AICI, "status", "--porcelain"],
                         capture_output=True, text=True, timeout=30)
    if git.returncode == 0:
        d = subprocess.run(["git", "-C", AICI, "diff", "--stat"],
                           capture_output=True, text=True, timeout=30)
        diff = (git.stdout + d.stdout).strip()
    pid = f"propunere-{int(time.time())}"
    PROPUNERI[pid] = {"id": pid, "teste": teste.stdout.strip() or teste.stderr.strip(),
                      "fisiere": fisiere, "diff": diff or "(fără repo git local; "
                      "pachet pregătit pentru push prin Muse/GitHub)",
                      "stare": "asteapta_acordul_creatorului"}
    return PROPUNERI[pid]


def aproba_commit(pid):
    p = PROPUNERI.get(pid)
    if not p:
        return {"ok": False, "mesaj": "Propunere necunoscută."}
    if p["stare"] != "asteapta_acordul_creatorului":
        return {"ok": False, "mesaj": f"Stare deja: {p['stare']}"}
    git = subprocess.run(["git", "-C", AICI, "rev-parse", "--is-inside-work-tree"],
                         capture_output=True, text=True, timeout=30)
    if git.returncode != 0:
        p["stare"] = "aprobat_fara_git_local"
        return {"ok": True, "mesaj": "Aprobat de creator. Aici nu e repo git "
                "local, deci commitul se dă prin Muse (snapshot-push) sau "
                "după clonarea repo-ului Kratima-model în acest folder."}
    pasi = [["git", "-C", AICI, "add", "-A"],
            ["git", "-C", AICI, "commit", "-m",
             "Kratima: fereastra tip Ollama + Diez Cod antrenat"],
            ["git", "-C", AICI, "push"]]
    iesiri = []
    for comanda in pasi:
        r = subprocess.run(comanda, capture_output=True, text=True, timeout=180)
        iesiri.append((r.stdout + r.stderr).strip())
        if r.returncode != 0:
            p["stare"] = "esuat"
            return {"ok": False, "mesaj": "\n".join(iesiri)}
    p["stare"] = "commit_si_push_ok"
    return {"ok": True, "mesaj": "\n".join(iesiri)}


PAGINA = r"""<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kratima — fereastră model</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#eee;display:flex;flex-direction:column;height:100vh}
header{padding:10px 14px;background:#1b1b1b;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
select,button,input{background:#262626;color:#eee;border:1px solid #444;border-radius:8px;padding:8px 10px}
button{cursor:pointer}button:hover{background:#333}
#chat{flex:1;overflow:auto;padding:14px;max-width:900px;width:100%;margin:auto;box-sizing:border-box}
.msg{margin:10px 0;padding:10px 12px;border-radius:12px;white-space:pre-wrap;word-break:break-word}
.user{background:#243447;margin-left:15%}.assistant{background:#1e1e1e;margin-right:8%}
pre{background:#000;padding:10px;border-radius:8px;overflow:auto;position:relative}
.sheet{border:1px solid #8a6d1d;background:#221d0d;border-radius:10px;padding:10px;margin-top:8px;font-size:14px}
footer{padding:10px;background:#1b1b1b;display:flex;gap:8px;max-width:900px;width:100%;margin:auto;box-sizing:border-box}
#text{flex:1}.mic{font-size:12px;color:#aaa}
</style></head><body>
<header><strong>Kratima</strong>
<select id="model"></select>
<button id="nou">Conversație nouă</button>
<button id="propune">Propune commit GitHub</button>
<span class="mic" id="stare"></span></header>
<div id="chat"></div>
<footer><input id="text" placeholder="Scrie o sarcină… ex: scrie frecvente(xs) fără bucle" autofocus>
<button id="trimite">Trimite</button></footer>
<script>
const chat=document.getElementById('chat'),text=document.getElementById('text'),
model=document.getElementById('model'),stare=document.getElementById('stare');
let istoric=JSON.parse(localStorage.getItem('kratima-istoric')||'[]');
fetch('/api/tags').then(r=>r.json()).then(d=>{model.innerHTML=
 d.models.map(m=>`<option>${m.name}</option>`).join('')});
function esc(s){return s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function adauga(rol,continut,sheet){
 const div=document.createElement('div');div.className='msg '+rol;
 div.innerHTML=esc(continut).replace(/```(?:python)?\n([\s\S]*?)```/g,
  (m,c)=>`<pre>${c}</pre><button onclick="navigator.clipboard.writeText(this.previousSibling.textContent)">Copiază codul</button>`);
 if(sheet){const s=document.createElement('div');s.className='sheet';
  s.innerHTML=`<b>Sheet:</b> ${esc(sheet.titlu)} · ${esc(sheet.capitol)}<br>`+
   `fără bucle AST: ${sheet.fara_bucle_ast} · test rulat: ${sheet.test_rulat_ok} · scor ${sheet.scor}%<br>`+
   `<button>Salvează codul local</button>`;
  s.querySelector('button').onclick=()=>fetch('/api/salveaza-cod',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify(sheet)})
   .then(r=>r.json()).then(d=>stare.textContent='Salvat: '+d.cale);
  div.appendChild(s);}
 chat.appendChild(div);chat.scrollTop=chat.scrollHeight;}
istoric.forEach(m=>adauga(m.role,m.content));
async function trimite(){
 const q=text.value.trim();if(!q)return;text.value='';
 adauga('user',q);istoric.push({role:'user',content:q});
 stare.textContent='Diez gândește…';
 const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({model:model.value,messages:istoric,stream:false})});
 const d=await r.json();const raspuns=d.message.content;
 adauga('assistant',raspuns,d.kratima_sheet);
 istoric.push({role:'assistant',content:raspuns});
 localStorage.setItem('kratima-istoric',JSON.stringify(istoric.slice(-50)));
 stare.textContent='';}
document.getElementById('trimite').onclick=trimite;
text.addEventListener('keydown',e=>{if(e.key==='Enter')trimite()});
document.getElementById('nou').onclick=()=>{istoric=[];chat.innerHTML='';
 localStorage.removeItem('kratima-istoric')};
document.getElementById('propune').onclick=async()=>{
 stare.textContent='Rulez testele…';
 const d=await (await fetch('/api/github/propune',{method:'POST'})).json();
 adauga('assistant',`Propunere commit ${d.id}\nTeste: ${d.teste}\nFișiere: ${d.fisiere.join(', ')}\nDiff:\n${d.diff}\nStare: ${d.stare}`);
 const b=document.createElement('button');b.textContent='Aprobă (creator) și dă commit';
 b.onclick=async()=>{const a=await (await fetch('/api/github/aproba',{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify({id:d.id})})).json();
  adauga('assistant',a.mesaj);b.remove();};
 chat.appendChild(b);stare.textContent='';};
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obiect, cod=200):
        corp = json.dumps(obiect, ensure_ascii=False).encode()
        self.send_response(cod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corp)))
        self.end_headers(); self.wfile.write(corp)

    def _corp(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            corp = PAGINA.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corp)))
            self.end_headers(); self.wfile.write(corp)
        elif self.path == "/api/tags":
            self._json({"models": modele()})
        elif self.path == "/v1/models":
            self._json({"object": "list", "data": [
                {"id": m["name"], "object": "model"} for m in modele()]})
        elif self.path == "/api/ps":
            self._json({"models": modele()})
        else:
            self._json({"error": "necunoscut"}, 404)

    def do_POST(self):
        try:
            if self.path == "/api/github/propune":
                return self._json(propune_commit())
            date = self._corp()
            if self.path == "/api/github/aproba":
                return self._json(aproba_commit(date.get("id", "")))
            if self.path == "/api/salveaza-cod":
                folder = os.path.join(os.path.dirname(AICI), "sarcini-locale")
                os.makedirs(folder, exist_ok=True)
                nume = "generat-" + re.sub(r"[^a-z0-9]+", "-",
                                           date.get("titlu", "cod").lower()) + ".py"
                cale = os.path.join(folder, nume)
                open(cale, "w", encoding="utf-8").write(
                    date.get("cod", "") + "\n\n# Test: " + date.get("test", "") + "\n")
                return self._json({"ok": True, "cale": cale})
            model = date.get("model", "diez-cod")
            if self.path == "/api/generate":
                mesaje = [{"role": "user", "content": date.get("prompt", "")}]
            else:
                mesaje = date.get("messages", [])
            r = raspunde(model, mesaje)
            acum = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            if self.path == "/v1/chat/completions":
                if date.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    for bucata in re.findall(r".{1,60}", r["text"], re.S):
                        ev = {"choices": [{"delta": {"content": bucata}}]}
                        self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
                    self.wfile.write(b"data: [DONE]\n\n"); return
                return self._json({"id": "kratima", "object": "chat.completion",
                                   "model": model, "choices": [{
                                       "message": {"role": "assistant",
                                                   "content": r["text"]},
                                       "finish_reason": "stop"}]})
            if date.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.end_headers()
                for bucata in re.findall(r".{1,60}", r["text"], re.S):
                    linie = {"model": model, "created_at": acum, "done": False,
                             "message": {"role": "assistant", "content": bucata}}
                    self.wfile.write((json.dumps(linie, ensure_ascii=False) + "\n").encode())
                    self.wfile.flush(); time.sleep(0.01)
                final = {"model": model, "created_at": acum, "done": True,
                         "message": {"role": "assistant", "content": ""},
                         "kratima_sheet": r["sheet"]}
                self.wfile.write((json.dumps(final, ensure_ascii=False) + "\n").encode())
                return
            if self.path == "/api/generate":
                return self._json({"model": model, "created_at": acum,
                                   "response": r["text"], "done": True,
                                   "kratima_sheet": r["sheet"]})
            return self._json({"model": model, "created_at": acum, "done": True,
                               "message": {"role": "assistant",
                                           "content": r["text"]},
                               "kratima_sheet": r["sheet"],
                               "kratima_pasi": r["pasi"]})
        except Exception as e:
            return self._json({"error": repr(e)}, 500)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Fereastra Kratima: http://127.0.0.1:{PORT}  "
          f"(API Ollama: /api/chat, /api/tags; OpenAI: /v1/chat/completions)")
    print("Modele:", ", ".join(m["name"] for m in modele()),
          "| model cod antrenat:", os.path.exists(CALE_MODEL))
    if "--fara-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()
