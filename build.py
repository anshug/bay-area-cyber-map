#!/usr/bin/env python3
"""Rebuild README.md, the web pages and conferences-2027.ics from the three CSV files.

Usage: python3 build.py "25 December 2026"   (the date shown as "Checked")
"""
import csv, html, os, re, sys
from datetime import date, timedelta

CHECKED = sys.argv[1] if len(sys.argv) > 1 else date.today().strftime("%d %B %Y").lstrip("0")
read = lambda f: list(csv.DictReader(open(f, encoding="utf-8")))
comms, officers, confs = read("communities.csv"), read("officers.csv"), read("conferences.csv")
E = html.escape
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
STATUS = ["Active", "Quiet", "Unconfirmed", "Dormant"]
ids = [c["id"] for c in comms]
assert len(ids) == len(set(ids)) and all(o["community_id"] in ids for o in officers)
assert all(c["status"] in STATUS for c in comms)
comms.sort(key=lambda c: STATUS.index(c["status"]))
team = {i: [o for o in officers if o["community_id"] == i] for i in ids}

def day(s):
    p = s.split("-")
    return (f"{MON[int(p[1])-1]} {int(p[2])}, {p[0]}" if len(p) == 3 else f"{MON[int(p[1])-1]} {p[0]}") if s else ""

def when(r):
    if not r["start"]: return r["when"]
    a, b = date.fromisoformat(r["start"]), date.fromisoformat(r["end"])
    s = f"{MON[a.month-1]} {a.day}" + ("" if a == b else f"-{b.day}" if a.month == b.month else f" - {MON[b.month-1]} {b.day}")
    return f"{s}, {a.year}" + (f" ({r['when']})" if r["when"] else "")

def activity(c, link):
    out = []
    if c["last_activity"]: out.append(f'{day(c["last_activity"])}: ' + link(c["last_event"], c["last_event_url"]))
    else: out.append("No dated event found")
    if c["next_event"]: out.append("Next: " + link(c["next_event"], c["next_event_url"]))
    return out

# README
ml = lambda t, u: f"[{t}]({u})" if u else t
mark = lambda o: "†" if o["linkedin_found_by"] == "search match" else ""
def person_md(o): return f'{ml(o["name"], o["linkedin"])}{mark(o)}, {o["title"]}'
def person_ht(o): return (f'<a href="{E(o["linkedin"])}">{E(o["name"])}</a>{mark(o)}' if o["linkedin"] else E(o["name"])) + f', {E(o["title"])}'
def links_md(c):
    """Website, LinkedIn and events links in one cell, each on its own line."""
    ls = [("Website", c["website"]), ("LinkedIn", c["linkedin"]), (c["events_label"], c["events_url"])]
    return "<br>".join(ml(t.replace(" ", "&nbsp;"), u) for t, u in ls if u) or "-"
def about_md(c):
    """Description, schedule and who can join, folded away so the table stays compact."""
    return (f'<details><summary>About</summary>{E(c["description"])}<br><b>Meets:</b> {E(c["meets"])}'
            f'<br><b>Who:</b> {E(c["who_can_join"])}</details>')
def people_md(c):
    t = team[c["id"]]
    if not t: return "None published"
    s = "<br>".join(map(person_md, t[:3]))
    if len(t) > 3: s += f"<details><summary>{len(t)-3} more</summary>" + "<br>".join(map(person_ht, t[3:])) + "</details>"
    return s
md = ""
for s in STATUS:
    rs = [c for c in comms if c["status"] == s]
    if not rs: continue
    md += f"### {s} ({len(rs)})\n\n| Community | Links | Officers | Last and next activity | Notes |\n|---|---|---|---|---|\n"
    for c in rs:
        md += "| " + " | ".join([f'**{c["name"]}**<br>{c["region"]}{about_md(c)}', links_md(c),
            people_md(c), "<br>".join(activity(c, ml)), c["notes"]]) + " |\n"
    md += "\n"
cmd = "| Conference | Dates | City | CFP | About |\n|---|---|---|---|---|\n"
for r in confs:
    cmd += f'| [**{r["name"]}**]({r["url"]}) | {when(r)} | {r["city"]} | {ml(r["cfp"], r["cfp_url"]) or "-"} | {r["about"]} |\n'

# Web page
hl = lambda t, u: f'<a href="{E(u)}">{E(t)}</a>' if u else E(t)
def people_page(c):
    t = team[c["id"]]
    if not t: return '<span class="none">None published</span>'
    li = lambda x: "<ul>" + "".join(f"<li>{person_ht(o)}</li>" for o in x) + "</ul>"
    s = li(t[:3])
    if len(t) > 3: s += f'<details><summary>{len(t)-3} more</summary>{li(t[3:])}</details>'
    return s
rows = ""
for c in comms:
    find = " ".join([c[k] for k in ("name", "type", "region", "description", "notes", "who_can_join")] + [o["name"] for o in team[c["id"]]]).lower()
    act = activity(c, hl)
    cell = lambda label, body, k="": f'<td data-l="{label}"{f" class={k}" if k else ""}>{body}</td>'
    none = '<span class="none">None found</span>'
    rows += (f'<tr id="{c["id"]}" data-s="{c["status"]}" data-t="{E(c["type"])}" data-q="{E(find)}">'
        f'<th scope="row"><span class="nm">{E(c["name"])}</span><span class="rg">{E(c["region"])}</span></th>'
        + cell("Status", f'<span class="st {c["status"].lower()}">{c["status"]}</span><p>{act[0]}</p>' + (f"<p>{act[1]}</p>" if len(act) > 1 else ""))
        + cell("Description", f'{E(c["description"])}<p class="mt">{E(c["meets"])}.</p><p class="mt">{E(c["who_can_join"])}.</p>')
        + cell("Website", hl("Website", c["website"]), "ln") + cell("LinkedIn", hl("LinkedIn", c["linkedin"]) if c["linkedin"] else none, "ln")
        + cell("Events", hl(c["events_label"], c["events_url"]) if c["events_url"] else none, "ln")
        + cell("Officers", people_page(c)) + cell("Notes", E(c["notes"])) + "</tr>\n")
crow = "".join(f'<li><span class="d">{when(r)}</span><div><a class="tn" href="{E(r["url"])}">{E(r["name"])}</a><p>{E(", ".join(x for x in (r["city"], r["venue"]) if x))}</p><p>{E(r["about"])}</p>'
    + (f'<p class="cfp">CFP: {hl(r["cfp"], r["cfp_url"])}</p>' if r["cfp"] else "") + "</div></li>\n" for r in confs)
opts = "".join(f'<option>{E(t)}</option>' for t in sorted({c["type"] for c in comms}))
n = {s: sum(c["status"] == s for c in comms) for s in STATUS}
sub = {"MD_COMMUNITIES": md.rstrip(), "MD_CONFERENCES": cmd.rstrip(), "ROWS": rows.rstrip(), "CONFERENCES": crow.rstrip(), "TYPES": opts, "CHECKED": CHECKED,
       "COUNT": len(comms), "ACTIVE": n["Active"], "QUIET": n["Quiet"], "UNCONFIRMED": n["Unconfirmed"], "DORMANT": n["Dormant"], "CONFS": len(confs)}
for src, out in (("templates/README.md", "README.md"), ("templates/home.html", "index.html"),
                 ("templates/communities.html", "communities/index.html"), ("templates/conferences.html", "conferences/index.html")):
    s = open(src, encoding="utf-8").read()
    for k, v in sub.items(): s = s.replace("{{" + k + "}}", str(v))
    assert "{{" not in s, "unfilled placeholder in " + src
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(s)

# Calendar
esc = lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
def fold(l):
    out = l[:74]; l = l[74:]
    while l: out += "\r\n " + l[:73]; l = l[73:]
    return out
ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//anshug//bay-area-cyber-map//EN", "CALSCALE:GREGORIAN", "X-WR-CALNAME:Bay Area Security Conferences 2027"]
for r in confs:
    if not r["start"]: continue
    slug = re.sub(r"[^a-z0-9]+", "-", r["name"].lower()).strip("-")
    ics += ["BEGIN:VEVENT", f"UID:{slug}-2027@bay-area-cyber-map", f"DTSTAMP:{date.today():%Y%m%d}T000000Z",
            f'DTSTART;VALUE=DATE:{date.fromisoformat(r["start"]):%Y%m%d}', f'DTEND;VALUE=DATE:{date.fromisoformat(r["end"])+timedelta(1):%Y%m%d}',
            "SUMMARY:" + esc(r["name"] + (f' ({r["when"]})' if r["when"] else "")), "LOCATION:" + esc(", ".join(x for x in (r["venue"], r["city"]) if x)), "URL:" + r["url"], "TRANSP:TRANSPARENT", "END:VEVENT"]
ics.append("END:VCALENDAR")
open("conferences-2027.ics", "w", encoding="utf-8", newline="").write("\r\n".join(map(fold, ics)) + "\r\n")
print(len(comms), "communities,", len(officers), "officer entries,", len(confs), "conferences;", n)
