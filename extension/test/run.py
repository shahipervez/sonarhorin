import json, pathlib, sys
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).parent
STUB = """window.chrome={runtime:{sendMessage:(m,cb)=>{(window.__sent=window.__sent||[]).push(m);cb&&cb(null)},lastError:null,
  onMessage:{addListener(){}},getURL:(p)=>p,getManifest:()=>({version:'t'})}};"""
packet = {"application_id": 7, "job": "Junior Engineer", "company": "Portal Co", "apply_url": "x",
  "fields": {"full_name": "Rafi Ahmed Khan", "first_name": "Rafi", "last_name": "Ahmed Khan", "email": "rafi@example.com",
   "phone": "01711000000", "linkedin": "https://linkedin.com/in/rafi", "github": "https://github.com/rafi", "website": "",
   "university": "IUBAT", "major": "CSE", "graduation_year": "2026", "cgpa": "3.52", "cover_letter": "Dear Hiring Team,", "headline": ""},
  "cv": {"name": "Rafi_CV.pdf", "type": "application/pdf", "b64": "JVBERi0xLjQgdGVzdA=="}}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page()
    pg.goto((here / "forms.html").as_uri())
    pg.evaluate("""() => { const el=document.getElementById('react'); el.__events=[]; el.addEventListener('input',e=>el.__events.push(e.target.value)); }""")
    pg.add_script_tag(content=STUB)
    pg.add_script_tag(path=str(here.parent / "match.js"))
    pg.add_script_tag(path=str(here.parent / "fill.js"))
    pg.evaluate("p => { __sonarhorinTest.setPacket(p); window.__r = __sonarhorinTest.fillHere(); }", packet)
    got = pg.evaluate("""() => {
      const v = (s) => document.querySelector(s).value;
      return {r: window.__r,
        gh: [v('#first_name'), v('#last_name'), v('#email'), v('#phone'), v('#q1'), v('#q2'), v('#q3'), v('#q4')],
        resume: document.getElementById('resume').files.length, cover: document.getElementById('cover').files.length,
        resumeName: document.getElementById('resume').files[0]?.name,
        lever: [...document.querySelectorAll('#lever input:not([type=file]), #lever textarea')].map(e=>e.name+'='+e.value),
        leverFile: document.querySelector('#lever input[type=file]').files.length,
        bd: [...document.querySelectorAll('#bd input')].map(e=>e.name+'='+e.value),
        react: document.getElementById('react').__events};
    }""")
    print(json.dumps(got, indent=1))
    b.close()
