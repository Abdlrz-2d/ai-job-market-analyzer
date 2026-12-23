"""Build a portable, offline HTML report."""
from html import escape

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Skill mentions | AI job market analyzer</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:4vw;max-width:1060px;background:#f3f5f9;
font:16px/1.55 system-ui;color:#152943}header{background:#102840;color:white;padding:30px;border-radius:18px}
small{letter-spacing:.14em;color:#75e9cd}h1{font-size:clamp(28px,5vw,50px);margin:10px 0}
section{background:white;border-radius:16px;padding:22px;margin:16px 0}
button{background:#dfe7f0;color:inherit;border:0;border-radius:9px;font:inherit;padding:9px 14px;
margin:12px 4px 0 0;cursor:pointer}button[aria-pressed=true]{background:#106457;color:white}
.row{display:grid;grid-template-columns: minmax(90px,1fr) 3fr 94px;gap:12px;align-items:center;
padding:8px 0;border-bottom:1px solid #edf1f6;font-variant-numeric:tabular-nums}
.track{background:#eef2f6;border-radius:4px}.bar{height:13px;background:#117d72;border-radius:4px}
b{text-align:right}h2{margin:0}footer{color:#48607b}label{display:block;margin-top:16px}
</style><body>"""


def render(report):
    groups = report["groups"]
    source = escape(report["source"])
    if source == "demo.csv":
        source += " · Synthetic example"
    parts = [HEAD, f"""<header><small>AI JOB MARKET ANALYZER</small>
    <h1>Which skills show up?</h1>{source}<br>
    {groups['All']['n']} unique jobs from {report['input_rows']} rows ·
    {report['duplicates']} duplicates · {report['invalid']} invalid</header><nav>"""]
    for i, (name, group) in enumerate(groups.items()):
        parts.append(f'<button aria-pressed="{str(i == 0).lower()}" onclick="show({i})">'
                     f'{escape(name)} ({group["n"]})</button>')
    parts.append("</nav>")
    if report["known"]:
        parts.append('<label><input type="checkbox" onchange="filterRows(this.checked)"> '
                     'Hide my skills: ' + escape(", ".join(report["known"])) + "</label>")
    for i, (name, group) in enumerate(groups.items()):
        hidden = "hidden" if i else ""
        parts.append(f'<section {hidden}><h2>{escape(name)}</h2>'
                     f'<p>Share of {group["n"]} postings mentioning each skill</p>')
        if not group["skills"]:
            parts.append("<p>No matching postings or recognized skills.</p>")
        for row in group["skills"]:
            known = "known" if row["known"] else ""
            pct = row["percent"]
            parts.append(f"""<div class="row {known}"><span>{escape(row['skill'])}</span>
            <div class="track"><div class="bar" style="width:{pct}%"></div></div>
            <b>{row['count']} · {pct}%</b></div>""")
        parts.append("</section>")
    parts.append("""<footer>Each posting counts once per skill. Groups can overlap.
    Mentions include optional skills. These results describe this sample only.</footer>
    <script>
    function show(index) {
      document.querySelectorAll('section').forEach((s,i) => s.hidden = i !== index);
      document.querySelectorAll('button').forEach((b,i) =>
        b.setAttribute('aria-pressed', String(i === index)));
    }
    function filterRows(hide) {
      document.querySelectorAll('.known').forEach(r => r.style.display = hide ? 'none' : '');
    }
    </script></body></html>""")
    return "".join(parts)
