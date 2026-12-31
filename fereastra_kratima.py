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
import json, os, re, subprocess, sys, threading, time, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
from diez_cod import DiezCod  # noqa: E402
from diez_llm import DiezLLM, clasifica, config as config_llm  # noqa: E402
import actualizare  # noqa: E402
import conversatii  # noqa: E402
import memorie_activa  # noqa: E402
import tensori_memorie  # noqa: E402

CFG = config_llm()
PORT = int(os.environ.get("KRATIMA_PORT", str(CFG["port_fereastra"])))
LLM = DiezLLM(CFG)
LLAMA_URL = os.environ.get("KRATIMA_LLAMA_URL", "").rstrip("/")
CALE_MODEL = os.environ.get(
    "KRATIMA_MODEL_COD",
    os.path.join(os.path.dirname(AICI), "date-locale", "model-cod.json"))
DIEZ = DiezCod(CALE_MODEL if os.path.exists(CALE_MODEL) else None)
PROPUNERI = {}


def modele():
    m = [{"name": "diez-llm", "model": "diez-llm",
          "details": {"family": "qwen3+llama.cpp",
                      "parameter_size": CFG["model"]}},
         {"name": "diez-cod", "model": "diez-cod",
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


def _pasi_normalizati(pasi):
    """Pașii diez-cod sunt șiruri, ai diez-llm dicționare; un singur format."""
    return [p if isinstance(p, dict) else {"pas": "Pas", "detaliu": str(p)}
            for p in (pasi or [])]


def raspunde(model, mesaje):
    ultima = next((m["content"] for m in reversed(mesaje)
                   if m.get("role") == "user"), "")
    if model == "diez-aciclic":
        return {"text": raspuns_aciclic(ultima), "sheet": None, "pasi": []}
    if model == "qwen-local" and LLAMA_URL:
        return {"text": raspuns_qwen(mesaje), "sheet": None, "pasi": []}

    # Actualizare la fiecare cerere de scriere (Stefan): înainte verific
    # GitHub + memoria activă, după învăț din codul verificat prin test.
    # Codul nou nu se aplică singur (aprobare creator); datele învață
    # automat doar din exemple cu test trecut (scor verificat).
    scriere = model in ("diez-cod", "diez-llm") and clasifica(ultima) == "cod"
    activ = scriere and CFG.get("actualizare_la_fiecare_cerere", True)
    stare_act = exemplu = None
    if activ:
        stare_act = actualizare.verifica_rapid(
            online=CFG.get("online", True),
            cache_secunde=CFG.get("actualizare_cache_secunde", 60))
        exemplu = memorie_activa.cauta(ultima)

    if model == "diez-llm":
        r = LLM.raspunde(mesaje, diez_cod=DIEZ,
                         raspuns_aciclic=raspuns_aciclic)
    else:
        r = DIEZ.raspunde(ultima)
    r["pasi"] = _pasi_normalizati(r.get("pasi"))

    if activ:
        tensori_memorie.sincronizeaza()
        invatare = memorie_activa.inregistreaza(ultima, r.get("sheet"),
                                                model=model)
        # Cunoștință nouă verificată = tensorii KD64 cresc cu un rând.
        crestere = (tensori_memorie.creste(ultima, r["sheet"])
                    if invatare["invatat"] and r.get("sheet") else None)
        actualizare.jurnal(
            f"Cerere de scriere ({model}): {stare_act['stare']}; "
            f"{invatare['mesaj']}"
            + (f"; {crestere['mesaj']}" if crestere else ""))
        detaliu = stare_act["detaliu"] + "; " + invatare["mesaj"]
        if crestere:
            detaliu += "; " + crestere["mesaj"]
        if exemplu:
            detaliu += (f"; folosesc exemplul învățat „{exemplu['titlu']}” "
                        f"din memoria activă")
        r["pasi"] = [{"pas": "Actualizare", "detaliu": detaliu}] + r["pasi"]
        if r.get("sheet") is not None:
            r["sheet"] = dict(r["sheet"])
            r["sheet"]["actualizare"] = {
                "stare": stare_act["stare"], "detaliu": detaliu,
                "invatat": invatare["invatat"],
                "total_exemple": invatare["total"],
                "tensori": ({"inainte": crestere["inainte"],
                             "dupa": crestere["dupa"]}
                            if crestere else
                            {"inainte": tensori_memorie.total(),
                             "dupa": tensori_memorie.total()}),
                "exemplu_folosit": exemplu["titlu"] if exemplu else None}
        r["actualizare"] = {"stare": stare_act["stare"],
                            "invatat": invatare["invatat"],
                            "total_exemple": invatare["total"],
                            "tensori_total": tensori_memorie.total(),
                            "tensori_crestere": crestere}
    return r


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
body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#fff;display:flex;flex-direction:column;height:100vh;overflow:hidden}
/* Curcubeu animat lent în spate + glass morphism pe panouri (Stefan).
   Textul stă pe panouri întunecate translucide, deci rămâne lizibil. */
body::before{content:'';position:fixed;inset:-40%;z-index:-1;
 background:linear-gradient(120deg,#ff004c,#ff8a00,#ffee00,#00c853,#00b0ff,#7b2ff7,#f107a3,#ff004c);
 background-size:300% 300%;filter:blur(70px) saturate(1.25) brightness(.75);
 animation:curcubeu 36s ease-in-out infinite alternate}
@keyframes curcubeu{0%{background-position:0% 40%;transform:rotate(0deg) scale(1)}
 50%{background-position:60% 60%}100%{background-position:100% 30%;transform:rotate(8deg) scale(1.12)}}
body.fara-fundal::before{display:none}
header,footer,#bara,.msg,.sheet,.sugestii button{
 background:rgba(12,12,20,.55);backdrop-filter:blur(16px) saturate(1.4);
 -webkit-backdrop-filter:blur(16px) saturate(1.4);
 border:1px solid rgba(255,255,255,.18);box-shadow:0 8px 32px rgba(0,0,0,.35)}
header{padding:10px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-left:0;border-right:0;border-top:0}
select,button,input{background:rgba(30,30,42,.65);color:#fff;border:1px solid rgba(255,255,255,.25);border-radius:8px;padding:8px 10px}
button{cursor:pointer}button:hover{background:rgba(60,60,85,.75)}
#mijloc{flex:1;display:flex;min-height:0}
#bara{width:230px;flex:none;margin:12px 0 12px 12px;border-radius:14px;padding:10px;overflow:auto}
#bara h3{margin:2px 4px 10px;font-size:14px;color:#ddd}
.conv{display:flex;gap:4px;align-items:center;padding:7px 8px;border-radius:9px;cursor:pointer}
.conv:hover{background:rgba(255,255,255,.12)}.conv.activa{background:rgba(255,255,255,.2)}
.conv span{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}
.conv button{padding:2px 7px;font-size:12px}
@media(max-width:700px){#bara{display:none}#bara.deschisa{display:block;position:fixed;z-index:5;top:64px;bottom:70px;left:0}}
#chat{flex:1;overflow:auto;padding:14px;max-width:900px;width:100%;margin:auto;box-sizing:border-box}
.msg{margin:10px 0;padding:10px 12px;border-radius:14px;white-space:pre-wrap;word-break:break-word}
.user{background:rgba(25,55,95,.55);margin-left:15%}.assistant{margin-right:8%}
pre{background:rgba(0,0,0,.65);padding:10px;border-radius:8px;overflow:auto;position:relative}
.sheet{border-color:rgba(255,200,80,.45);background:rgba(50,38,8,.55);border-radius:12px;padding:10px;margin-top:8px;font-size:14px}
footer{padding:10px;display:flex;gap:8px;max-width:900px;width:100%;margin:0 auto 12px;box-sizing:border-box;border-radius:14px}
#text{flex:1}.mic{font-size:12px;color:#aaa}
.msg{animation:intra .35s ease both}
@keyframes intra{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.orb{width:26px;height:26px;border-radius:50%;flex:none;
 background:conic-gradient(from 0deg,#7b2ff7,#f107a3,#ff8a00,#00c2ff,#7b2ff7);
 animation:roteste 6s linear infinite;position:relative}
.orb::after{content:'';position:absolute;inset:5px;border-radius:50%;background:#1b1b1b}
.orb.gandeste{animation:roteste 1.1s linear infinite,pulseaza 1.1s ease-in-out infinite}
@keyframes roteste{to{transform:rotate(360deg)}}
@keyframes pulseaza{0%,100%{scale:1;filter:brightness(1)}50%{scale:1.18;filter:brightness(1.5)}}
.salut{text-align:center;margin:12vh 0 20px;animation:intra .6s ease both}
.salut h1{font-size:44px;margin:0;font-weight:600;
 background:linear-gradient(90deg,#7b2ff7,#f107a3,#ff8a00,#00c2ff,#7b2ff7);
 background-size:300% 100%;-webkit-background-clip:text;background-clip:text;
 color:transparent;animation:gradient 7s linear infinite}
@keyframes gradient{to{background-position:300% 0}}
.salut p{color:#aaa;margin:8px 0 22px}
.sugestii{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.sugestii button{border-radius:999px;padding:10px 16px;transition:transform .15s,background .15s}
.sugestii button:hover{transform:translateY(-2px);background:#333}
.gandire{display:flex;gap:12px;align-items:flex-start}
.pasi{font-size:13px;color:#888;line-height:1.9}
.pasi div{opacity:.25;transition:opacity .4s,color .4s}
.pasi div.aprins{opacity:1;color:#ddd}
.pasi div.aprins::before{content:'● ';color:#f107a3}
@media (prefers-reduced-motion:reduce){
 *,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body>
<header><div class="orb" id="orb" title="Diez"></div><strong>Kratima</strong>
<select id="model"></select>
<button id="nou">Conversație nouă</button>
<button id="propune">Propune commit GitHub</button>
<button id="online" title="Căutare pe internet pornit/oprit"></button>
<button id="actCerere" title="Actualizare + învățare la fiecare cerere de scriere"></button>
<button id="actualizari">Verifică actualizări</button>
<button id="fundal" title="Fundal curcubeu cu glass morphism pornit/oprit"></button>
<span class="mic" id="stare"></span><span class="mic" id="tensori"></span></header>
<div id="mijloc"><aside id="bara"><h3>Conversații (locale)</h3>
<div id="lista-conv"></div></aside>
<div id="chat"></div></div>
<footer><input id="text" placeholder="Scrie o sarcină… ex: scrie frecvente(xs) fără bucle" autofocus>
<button id="trimite">Trimite</button></footer>
<script>
const chat=document.getElementById('chat'),text=document.getElementById('text'),
model=document.getElementById('model'),stare=document.getElementById('stare');
let istoric=[],convId=null;
const listaConvEl=document.getElementById('lista-conv');
async function listaConv(){
 const d=await (await fetch('/api/conversatii')).json();
 listaConvEl.innerHTML='';
 d.conversatii.forEach(c=>{
  const div=document.createElement('div');
  div.className='conv'+(c.id===convId?' activa':'');
  div.innerHTML=`<span title="${esc(c.titlu)}">${esc(c.titlu)}</span>`;
  const reden=document.createElement('button');reden.textContent='✎';
  reden.title='Redenumește';
  reden.onclick=async e=>{e.stopPropagation();
   const t=prompt('Titlu conversație:',c.titlu);if(!t)return;
   await fetch('/api/conversatii/'+c.id,{method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({titlu:t})});listaConv();};
  const sterge=document.createElement('button');sterge.textContent='🗑';
  sterge.title='Șterge conversația';
  sterge.onclick=async e=>{e.stopPropagation();
   if(!confirm('Șterg conversația „'+c.titlu+'”?'))return;
   await fetch('/api/conversatii/'+c.id,{method:'DELETE'});
   if(c.id===convId){convId=null;istoric=[];chat.innerHTML='';salut();}
   listaConv();};
  div.append(reden,sterge);
  div.onclick=()=>deschideConv(c.id);
  listaConvEl.appendChild(div);});
 return d.conversatii;}
async function deschideConv(id){
 const c=await (await fetch('/api/conversatii/'+id)).json();
 convId=c.id;istoric=c.mesaje||[];chat.innerHTML='';
 istoric.forEach(m=>adauga(m.role,m.content));
 if(!istoric.length)salut();
 listaConv();}
async function salveazaConv(){
 if(!convId){
  const c=await (await fetch('/api/conversatii',{method:'POST',
   headers:{'Content-Type':'application/json'},
   body:JSON.stringify({mesaje:istoric})})).json();
  convId=c.id;}
 else await fetch('/api/conversatii/'+convId,{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({mesaje:istoric})});
 listaConv();}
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
   (sheet.actualizare?`<b>Actualizare:</b> ${esc(sheet.actualizare.detaliu)}<br>`:'')+
   `<button>Salvează codul local</button>`;
  s.querySelector('button').onclick=()=>fetch('/api/salveaza-cod',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify(sheet)})
   .then(r=>r.json()).then(d=>stare.textContent='Salvat: '+d.cale);
  div.appendChild(s);}
 chat.appendChild(div);chat.scrollTop=chat.scrollHeight;}
const orb=document.getElementById('orb');
function salut(){
 if(istoric.length||chat.children.length)return;
 const d=document.createElement('div');d.className='salut';
 d.innerHTML=`<h1>Hello, Stefan</h1><p>Diez gândește local, fără GPU. Cu ce începem?</p>
 <div class="sugestii">
 <button>Scrie o funcție care sortează lucrări după glas, fără bucle</button>
 <button>Scrie un sistem de calcul NumPy simplu, cu test</button>
 <button>Unde stă gorgonul pe oligon?</button>
 <button>Ce scor are Diez Aciclic?</button></div>`;
 d.querySelectorAll('button').forEach(b=>b.onclick=()=>{text.value=b.textContent;trimite()});
 chat.appendChild(d);}
salut();
listaConv().then(cs=>{if(cs.length)deschideConv(cs[0].id)});
async function trimite(){
 const q=text.value.trim();if(!q)return;text.value='';
 const salutEl=chat.querySelector('.salut');if(salutEl)salutEl.remove();
 adauga('user',q);istoric.push({role:'user',content:q});
 stare.textContent='Diez gândește…';orb.classList.add('gandeste');
 const gand=document.createElement('div');gand.className='msg assistant gandire';
 gand.innerHTML='<div class="orb gandeste"></div><div class="pasi">'+
  ['Actualizare','Înțelegere','Plan','Cod / răspuns','Test','Corectare','Răspuns']
  .map(p=>`<div>${p}</div>`).join('')+'</div>';
 chat.appendChild(gand);chat.scrollTop=chat.scrollHeight;
 const randuri=gand.querySelectorAll('.pasi div');let aprins=0;
 const timer=setInterval(()=>{if(aprins<randuri.length)
  randuri[aprins++].classList.add('aprins')},900);
 randuri[0].classList.add('aprins');aprins=1;
 let d;
 try{
  const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({model:model.value,messages:istoric,stream:false})});
  d=await r.json();
 }finally{clearInterval(timer);gand.remove();orb.classList.remove('gandeste')}
 const raspuns=(d.message&&d.message.content)||d.error||'Eroare necunoscută.';
 if(d.kratima_pasi&&d.kratima_pasi.length){
  const p=document.createElement('div');p.className='msg assistant';
  p.innerHTML='<div class="pasi">'+d.kratima_pasi.map(x=>
   `<div class="aprins"><b>${esc(x.pas)}:</b> ${esc(x.detaliu)}</div>`).join('')+'</div>';
  chat.appendChild(p);}
 const inainte=chat.children.length;
 adauga('assistant','',d.kratima_sheet);
 const tinta=chat.children[inainte];
 const redus=matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(redus||raspuns.length<40){tinta.remove();adauga('assistant',raspuns,d.kratima_sheet)}
 else{let i=0;const bucata=Math.max(4,Math.ceil(raspuns.length/60));
  await new Promise(gata=>{const t=setInterval(()=>{i+=bucata;
   tinta.textContent=raspuns.slice(0,i);chat.scrollTop=chat.scrollHeight;
   if(i>=raspuns.length){clearInterval(t);gata()}},24)});
  tinta.remove();adauga('assistant',raspuns,d.kratima_sheet);}
 istoric.push({role:'assistant',content:raspuns});
 await salveazaConv();
 if(d.kratima_actualizare&&d.kratima_actualizare.tensori_total!=null)
  document.getElementById('tensori').textContent=
   'tensori KD64: '+d.kratima_actualizare.tensori_total;
 stare.textContent='';}
document.getElementById('trimite').onclick=trimite;
text.addEventListener('keydown',e=>{if(e.key==='Enter')trimite()});
document.getElementById('nou').onclick=async()=>{
 const c=await (await fetch('/api/conversatii',{method:'POST',
  headers:{'Content-Type':'application/json'},body:'{}'})).json();
 convId=c.id;istoric=[];chat.innerHTML='';salut();listaConv();
 document.getElementById('bara').classList.toggle('deschisa');};
const btnFundal=document.getElementById('fundal');
function arataFundal(){
 const oprit=localStorage.getItem('kratima-fundal')==='oprit';
 document.body.classList.toggle('fara-fundal',oprit);
 btnFundal.textContent=oprit?'🌈 Fundal: oprit':'🌈 Fundal: pornit';}
btnFundal.onclick=()=>{
 const oprit=localStorage.getItem('kratima-fundal')==='oprit';
 localStorage.setItem('kratima-fundal',oprit?'pornit':'oprit');arataFundal();};
arataFundal();
document.getElementById('propune').onclick=async()=>{
 stare.textContent='Rulez testele…';
 const d=await (await fetch('/api/github/propune',{method:'POST'})).json();
 adauga('assistant',`Propunere commit ${d.id}\nTeste: ${d.teste}\nFișiere: ${d.fisiere.join(', ')}\nDiff:\n${d.diff}\nStare: ${d.stare}`);
 const b=document.createElement('button');b.textContent='Aprobă (creator) și dă commit';
 b.onclick=async()=>{const a=await (await fetch('/api/github/aproba',{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify({id:d.id})})).json();
  adauga('assistant',a.mesaj);b.remove();};
 chat.appendChild(b);stare.textContent='';};

const btnOnline=document.getElementById('online');
function arataOnline(on){btnOnline.textContent=on?'🌐 Online':'🔌 Offline';
 btnOnline.title=on?'Căutarea pe internet e pornită. Apasă pentru offline.':
 'Offline: nimic nu iese din calculator. Apasă pentru online.'}
const btnAct=document.getElementById('actCerere');
function arataAct(on,total){btnAct.textContent=
 (on?'↻ Actualizare/cerere: pornită':'↻ Actualizare/cerere: oprită')+
 (total!=null?` · memorie ${total}`:'');
 btnAct.title=on?'La fiecare cerere de scriere verific GitHub și învăț din codul verificat. Apasă pentru oprire.':
 'Actualizarea la fiecare cerere e oprită. Apasă pentru pornire.'}
fetch('/api/stare').then(r=>r.json()).then(d=>{arataOnline(d.online);
 arataAct(d.actualizare_la_fiecare_cerere,d.memorie_activa_total);
 if(d.tensori)document.getElementById('tensori').textContent=
  'tensori KD64: '+d.tensori.total+
  (d.tensori.ultima_crestere?
   ` (ultima creștere ${d.tensori.ultima_crestere.de_la} → ${d.tensori.ultima_crestere.la})`:'');});
btnAct.onclick=async()=>{const on=btnAct.textContent.includes('oprită');
 const d=await (await fetch('/api/actualizare-cerere',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({activ:on})})).json();
 arataAct(d.actualizare_la_fiecare_cerere,d.memorie_activa_total);
 stare.textContent=d.actualizare_la_fiecare_cerere?
  'Actualizare la fiecare cerere de scriere: pornită.':
  'Actualizare la fiecare cerere de scriere: oprită.'};
btnOnline.onclick=async()=>{const on=btnOnline.textContent.includes('Offline');
 const d=await (await fetch('/api/online',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({online:on})})).json();
 arataOnline(d.online);
 stare.textContent=d.online?'Online: pot căuta pe internet.':
  'Offline: răspund doar local.'};
document.getElementById('actualizari').onclick=async()=>{
 stare.textContent='Verific GitHub…';
 try{
  const d=await (await fetch('/api/actualizari/verifica',{method:'POST'})).json();
  if(!d.actualizare_disponibila){
   adauga('assistant',`Ești la zi. Versiune locală: ${(d.local.commit||'').slice(0,12)||'necunoscută'} · GitHub: ${d.ultim_commit.slice(0,12)} — ${d.mesaj}`);}
  else{
   adauga('assistant',`Actualizare disponibilă: ${d.ultim_commit.slice(0,12)} — ${d.mesaj}\n`+
    `Fișiere schimbate: ${(d.schimbate||[]).join(', ')||'—'}\n`+
    `Fișiere noi: ${(d.noi||[]).join(', ')||'—'}\n`+
    `Integritate: ${d.ok?'OK':'PICATĂ'}. Codul se aplică doar cu acordul tău; `+
    `backup automat + rollback dacă verificarea pică.`);
   if(d.ok){const b=document.createElement('button');
    b.textContent='Aprobă (creator) și actualizează';
    b.onclick=async()=>{const a=await (await fetch('/api/actualizari/aplica',
     {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({sha:d.ultim_commit})})).json();
     adauga('assistant',a.mesaj);b.remove();};
    chat.appendChild(b);chat.scrollTop=chat.scrollHeight;}}
 }catch(e){adauga('assistant','Verificarea a eșuat: '+e)}
 stare.textContent='';};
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
        elif self.path == "/api/stare":
            self._json({"online": CFG.get("online", True),
                        "model": CFG["model"],
                        "actualizare_la_fiecare_cerere":
                            CFG.get("actualizare_la_fiecare_cerere", True),
                        "memorie_activa_total": memorie_activa.total(),
                        "tensori": tensori_memorie.stare_publica(),
                        "versiune": actualizare.versiune_locala(),
                        "jurnal_actualizari": actualizare.jurnal_recent()})
        elif self.path == "/api/ps":
            self._json({"models": modele()})
        elif self.path == "/api/conversatii":
            self._json({"conversatii": conversatii.listeaza()})
        elif self.path.startswith("/api/conversatii/"):
            conv = conversatii.obtine(self.path.rsplit("/", 1)[1])
            self._json(conv or {"error": "conversație negăsită"},
                       200 if conv else 404)
        else:
            self._json({"error": "necunoscut"}, 404)

    def do_DELETE(self):
        if self.path.startswith("/api/conversatii/"):
            ok = conversatii.sterge(self.path.rsplit("/", 1)[1])
            return self._json({"ok": ok}, 200 if ok else 404)
        return self._json({"error": "necunoscut"}, 404)

    def do_POST(self):
        try:
            if self.path == "/api/conversatii":
                date = self._corp()
                return self._json(conversatii.creeaza(
                    date.get("titlu", ""), date.get("mesaje")))
            if self.path.startswith("/api/conversatii/"):
                date = self._corp()
                conv = conversatii.actualizeaza(
                    self.path.rsplit("/", 1)[1], titlu=date.get("titlu"),
                    mesaje=date.get("mesaje"))
                return self._json(conv or {"error": "conversație negăsită"},
                                  200 if conv else 404)
            if self.path in ("/api/online", "/api/actualizare-cerere"):
                date = self._corp()
                cheie = ("online" if self.path == "/api/online"
                         else "actualizare_la_fiecare_cerere")
                valoare = bool(date.get(
                    "online" if cheie == "online" else "activ", True))
                CFG[cheie] = valoare
                LLM.cfg[cheie] = valoare
                cale = os.path.join(AICI, "config.json")
                cfg = json.load(open(cale, encoding="utf-8")) \
                    if os.path.exists(cale) else {}
                cfg[cheie] = valoare
                json.dump(cfg, open(cale, "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                return self._json({cheie: valoare,
                                   "memorie_activa_total":
                                       memorie_activa.total()})
            if self.path == "/api/actualizari/verifica":
                import actualizare
                stare = actualizare.verifica()
                if stare["actualizare_disponibila"]:
                    preg = actualizare.pregateste(
                        actualizare.descarca_pachet(stare["ultim_commit"]))
                    stare.update(preg)
                return self._json(stare)
            if self.path == "/api/actualizari/aplica":
                import actualizare
                date = self._corp()
                return self._json(actualizare.aplica(date.get("sha", "")))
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
            model = date.get("model", "diez-llm")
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
                                   "kratima_sheet": r["sheet"], "kratima_pasi": r["pasi"],
                                   "kratima_actualizare": r.get("actualizare")})
            return self._json({"model": model, "created_at": acum, "done": True,
                               "message": {"role": "assistant",
                                           "content": r["text"]},
                               "kratima_sheet": r["sheet"],
                               "kratima_pasi": r["pasi"],
                               "kratima_actualizare": r.get("actualizare")})
        except Exception as e:
            return self._json({"error": repr(e)}, 500)


def _verificare_periodica():
    ore = CFG.get("verifica_actualizari_ore", 24)
    while ore:
        time.sleep(ore * 3600)
        if CFG.get("online", True):
            try:
                import actualizare
                actualizare.verifica()
            except Exception:
                pass


if __name__ == "__main__":
    threading.Thread(target=_verificare_periodica, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Fereastra Kratima: http://127.0.0.1:{PORT}  "
          f"(API Ollama: /api/chat, /api/tags; OpenAI: /v1/chat/completions)")
    print("Modele:", ", ".join(m["name"] for m in modele()),
          "| model cod antrenat:", os.path.exists(CALE_MODEL))
    if "--fara-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()
