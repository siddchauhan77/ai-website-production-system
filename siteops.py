#!/usr/bin/env python3
"""Specification-driven static website production MVP."""

from __future__ import annotations

import argparse
import html
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


REQUIRED_SPEC = ("business_name", "audience", "primary_conversion", "service_area", "pages")
REQUIRED_PAGE = ("slug", "title", "description", "heading", "fact_keys", "cta")


class SpecError(ValueError):
    pass


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def validate(spec: dict, facts: dict) -> list[str]:
    errors: list[str] = []
    for field in REQUIRED_SPEC:
        if not spec.get(field):
            errors.append(f"Missing required field: {field}")
    pages = spec.get("pages", [])
    slugs: set[str] = set()
    for index, page in enumerate(pages):
        for field in REQUIRED_PAGE:
            if field not in page or page[field] in (None, "", []):
                errors.append(f"Page {index + 1} missing: {field}")
        slug = page.get("slug", "")
        if slug in slugs:
            errors.append(f"Duplicate slug: {slug}")
        slugs.add(slug)
        if slug and slug != "/" and (not slug.startswith("/") or slug.endswith("/")):
            errors.append(f"Slug must start with / and omit trailing /: {slug}")
        for fact_key in page.get("fact_keys", []):
            if fact_key not in facts:
                errors.append(f"Unsupported fact key on {slug or index + 1}: {fact_key}")
    if "/" not in slugs and pages:
        errors.append("Home page slug / is required")
    return errors


def plan(spec: dict, facts: dict) -> dict:
    errors = validate(spec, facts)
    if errors:
        raise SpecError("\n".join(errors))
    return {
        "business_name": spec["business_name"],
        "page_count": len(spec["pages"]),
        "primary_conversion": spec["primary_conversion"],
        "pages": [
            {
                "slug": page["slug"],
                "intent": page.get("intent", "brand or conversion"),
                "cta": page["cta"],
                "internal_links": [p["slug"] for p in spec["pages"] if p["slug"] != page["slug"]][:3],
                "provenance": [{"fact_key": key, "source": facts[key]["source"]} for key in page["fact_keys"]],
            }
            for page in spec["pages"]
        ],
        "events": ["lead_form_started", "lead_form_submitted", "lead_form_failed", "email_clicked"],
    }


def page_path(dist: Path, slug: str) -> Path:
    return dist / "index.html" if slug == "/" else dist / slug.lstrip("/") / "index.html"


def nav_link(slug: str, title: str) -> str:
    href = "./" if slug == "/" else f"/{slug.lstrip('/')}"
    return f'<a href="{html.escape(href)}">{html.escape(title)}</a>'


def render_page(spec: dict, page: dict, facts: dict) -> str:
    brand = html.escape(spec["business_name"])
    nav = "".join(nav_link(p["slug"], p["title"]) for p in spec["pages"])
    fact_cards = []
    for key in page["fact_keys"]:
        fact = facts[key]
        fact_cards.append(
            f'<article class="proof"><p>{html.escape(fact["text"])}</p>'
            f'<small>Verified project experience</small></article>'
        )
    facts_html = "".join(fact_cards)
    is_contact = page.get("page_type") == "contact"
    form = ""
    if is_contact:
        form = """
        <form id="lead-form" aria-labelledby="form-title">
          <h2 id="form-title">Request a quote</h2>
          <label for="name">Name</label><input id="name" name="name" required autocomplete="name">
          <label for="email">Email</label><input id="email" name="email" type="email" required autocomplete="email">
          <label for="service">Service</label><select id="service" name="service"><option>Event photography</option><option>Brand photography</option><option>Video</option></select>
          <label for="details">Project details</label><textarea id="details" name="details" required></textarea>
          <button type="submit">Request a quote</button><p id="form-status" role="status"></p>
        </form>"""
    visual = ""
    if page["slug"] in {"/", "/work"}:
        visual = """
        <section class="visual-grid" aria-label="Selected production formats">
          <article class="visual visual-stage"><span>Live events</span><strong>One frame.<br>Full energy.</strong><small>Photography</small></article>
          <article class="visual visual-travel"><span>Field stories</span><strong>Built to move.</strong><small>Travel and video</small></article>
          <article class="visual visual-brand"><span>Brand work</span><strong>Proof people remember.</strong><small>Campaign content</small></article>
        </section>"""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(page['title'])} | {brand}</title><meta name="description" content="{html.escape(page['description'])}">
<link rel="stylesheet" href="/assets/styles.css"><script defer src="/assets/app.js"></script></head>
<body data-page="{html.escape(page['slug'])}"><a class="skip" href="#main">Skip to content</a>
<header><a class="brand" href="/">{brand}</a><nav aria-label="Primary">{nav}</nav></header>
<main id="main"><section class="hero"><p class="eyebrow">{html.escape(page.get('eyebrow', spec['service_area']))}</p>
<h1>{html.escape(page['heading'])}</h1><p>{html.escape(page['description'])}</p>
<a class="cta" data-event="{html.escape(page['cta'])}" href="/contact">{html.escape(page.get('cta_label', 'Request a quote'))}</a></section>{visual}
<section class="proof-grid" aria-label="Verified experience">{facts_html}</section>{form}</main>
<footer><p>{brand}. Photography, video, and content production in Texas.</p><a href="mailto:entropystudioz@gmail.com">entropystudioz@gmail.com</a></footer></body></html>"""


CSS = """
:root{--ink:#101623;--paper:#f4efe5;--accent:#e24b2f;--line:#d8cfbf;--max:1180px;--night:#142037}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.62 Inter,ui-sans-serif,system-ui,-apple-system,sans-serif}a{color:inherit}.skip{position:absolute;left:-999px}.skip:focus{left:12px;top:12px;background:#fff;padding:8px;z-index:5}header,main,footer{max-width:var(--max);margin:auto;padding:24px}header{min-height:78px;display:flex;justify-content:space-between;gap:24px;align-items:center;border-bottom:1px solid var(--line)}.brand{font-weight:850;text-decoration:none;letter-spacing:-.03em}nav{display:flex;gap:21px;flex-wrap:wrap}nav a{text-decoration:none;font-size:13px;font-weight:650}nav a:hover{color:var(--accent)}.hero{padding:100px 0 72px;max-width:970px}.eyebrow{text-transform:uppercase;letter-spacing:.18em;font:800 11px/1.2 ui-monospace,SFMono-Regular,monospace;color:var(--accent)}h1{font:500 clamp(3.6rem,9.5vw,8.2rem)/.88 Georgia,serif;letter-spacing:-.065em;margin:.22em 0}.hero>p:not(.eyebrow){max-width:720px;color:#414958;font-size:18px}.cta,button{display:inline-block;background:var(--night);color:#fff;padding:14px 21px;border:0;border-radius:99px;text-decoration:none;font-weight:750}.visual-grid{display:grid;grid-template-columns:1.45fr .85fr;grid-template-rows:270px 270px;gap:16px;margin:8px 0 75px}.visual{position:relative;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;padding:27px;border-radius:24px;color:#fff;isolation:isolate}.visual:before,.visual:after{content:"";position:absolute;z-index:-1}.visual-stage{grid-row:span 2;background:radial-gradient(circle at 75% 22%,#f9b94d 0 4%,transparent 4.5%),linear-gradient(135deg,#171b2b,#6c2637 58%,#dc5b35)}.visual-stage:before{width:64%;height:72%;right:-8%;bottom:-22%;border:2px solid #ffd38c88;border-radius:50%;box-shadow:0 0 0 55px #f3a12c1c,0 0 0 110px #f3a12c12}.visual-travel{background:linear-gradient(155deg,#1a504c,#4c8c72 56%,#dfb76e)}.visual-travel:before{width:120%;height:52%;left:-10%;bottom:-20%;background:#f5e8c5;border-radius:50% 50% 0 0;transform:rotate(-6deg)}.visual-brand{background:linear-gradient(140deg,#332356,#7454a8)}.visual-brand:before{width:170px;height:170px;border:38px solid #f19b6a;right:-35px;top:-60px;border-radius:50%}.visual span,.visual small{font:750 10px/1 ui-monospace,SFMono-Regular,monospace;letter-spacing:.14em;text-transform:uppercase}.visual strong{max-width:550px;font:500 clamp(35px,5vw,69px)/.93 Georgia,serif;letter-spacing:-.045em}.visual:not(.visual-stage) strong{font-size:34px}.proof-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;margin:20px 0 90px}.proof{background:#fff8;border:1px solid var(--line);padding:25px;border-radius:18px}.proof p{margin:0 0 25px;font-size:17px}.proof small{color:#706b62;font:700 10px ui-monospace,SFMono-Regular,monospace;text-transform:uppercase;letter-spacing:.08em}form{max-width:700px;background:#fff;padding:32px;border:1px solid var(--line);border-radius:22px;margin-bottom:90px}form h2{font-size:31px;letter-spacing:-.035em}label{display:block;font-weight:750;margin-top:15px}input,textarea,select{width:100%;font:inherit;padding:13px;border:1px solid #817a70;border-radius:9px;background:#fff}input:focus,textarea:focus,select:focus{outline:3px solid #e24b2f24;border-color:var(--accent)}textarea{min-height:150px}button{margin-top:18px;cursor:pointer}#form-status{font-weight:650;color:#465248}footer{display:flex;justify-content:space-between;gap:20px;border-top:1px solid var(--line);color:#655f57;font-size:12px}footer a{font-weight:750}@media(max-width:760px){header{align-items:flex-start;flex-direction:column}header,main,footer{padding-inline:18px}.hero{padding-top:62px}.hero h1{font-size:56px}nav{gap:12px}.visual-grid{grid-template-columns:1fr;grid-template-rows:360px 230px 230px}.visual-stage{grid-row:auto}.visual strong{font-size:42px}.visual:not(.visual-stage) strong{font-size:30px}footer{display:block}}
"""

JS = """
const log=(name,properties={})=>{const event={name,properties,at:new Date().toISOString()};const events=JSON.parse(localStorage.getItem('siteops_events')||'[]');events.push(event);localStorage.setItem('siteops_events',JSON.stringify(events));console.info('[siteops]',event)};
document.querySelectorAll('[data-event]').forEach(el=>el.addEventListener('click',()=>log(el.dataset.event,{page:document.body.dataset.page,placement:'primary_cta'})));
const form=document.querySelector('#lead-form');if(form){let started=false;form.addEventListener('input',()=>{if(!started){started=true;log('lead_form_started',{page:document.body.dataset.page})}});form.addEventListener('submit',async e=>{e.preventDefault();const status=document.querySelector('#form-status');const payload=Object.fromEntries(new FormData(form));payload.idempotency_key=crypto.randomUUID();const local=['localhost','127.0.0.1'].includes(location.hostname);if(!local){const subject=encodeURIComponent(`${payload.service} inquiry from ${payload.name}`);const body=encodeURIComponent(`Name: ${payload.name}\nEmail: ${payload.email}\nService: ${payload.service}\n\n${payload.details}`);log('email_clicked',{page:document.body.dataset.page,service_interest:payload.service});status.textContent='Opening your email app with the project brief.';location.href=`mailto:entropystudioz@gmail.com?subject=${subject}&body=${body}`;return}try{const response=await fetch('/api/leads',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(payload)});if(!response.ok)throw new Error('delivery failed');log('lead_form_submitted',{page:document.body.dataset.page,service_interest:payload.service});status.textContent='Received. We will follow up shortly.';form.reset()}catch(error){log('lead_form_failed',{page:document.body.dataset.page,error_category:'delivery'});status.innerHTML='The local request was not stored. Email <a href="mailto:entropystudioz@gmail.com">entropystudioz@gmail.com</a>.'}})}
"""


def generate(project: Path, dist: Path) -> dict:
    spec = load_json(project / "project-spec.json")
    facts = load_json(project / "facts.json")
    site_plan = plan(spec, facts)
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "assets").mkdir(exist_ok=True)
    (dist / "assets" / "styles.css").write_text(CSS.strip() + "\n")
    (dist / "assets" / "app.js").write_text(JS.strip() + "\n")
    for page in spec["pages"]:
        path = page_path(dist, page["slug"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_page(spec, page, facts))
    (dist / "site-plan.json").write_text(json.dumps(site_plan, indent=2) + "\n")
    (dist / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    urls = "".join(f"<url><loc>{html.escape(spec.get('base_url','https://example.com') + p['slug'])}</loc></url>" for p in spec["pages"])
    (dist / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    return site_plan


def qa(dist: Path) -> dict:
    failures: list[dict] = []
    pages = list(dist.rglob("*.html"))
    for path in pages:
        text = path.read_text()
        checks = {
            "title": "<title>" in text,
            "description": 'name="description"' in text,
            "main": '<main id="main">' in text,
            "skip_link": 'class="skip"' in text,
            "lang": '<html lang="en">' in text,
        }
        for check, passed in checks.items():
            if not passed:
                failures.append({"file": str(path.relative_to(dist)), "check": check})
        for href in re.findall(r'href="(/[^"]*)"', text):
            if href.startswith("/assets") or href == "/":
                target = dist / ("index.html" if href == "/" else href.lstrip("/"))
            else:
                target = dist / href.lstrip("/") / "index.html"
            if not target.exists():
                failures.append({"file": str(path.relative_to(dist)), "check": "broken_link", "href": href})
    report = {"pages": len(pages), "failures": failures, "passed": not failures}
    (dist / "qa-report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Specification-driven website system")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "plan", "generate"):
        p = sub.add_parser(name)
        p.add_argument("project", type=Path)
        if name == "generate":
            p.add_argument("--dist", type=Path, default=Path("dist"))
    q = sub.add_parser("qa")
    q.add_argument("dist", type=Path)
    args = parser.parse_args()
    if args.command in {"validate", "plan"}:
        spec, facts = load_json(args.project / "project-spec.json"), load_json(args.project / "facts.json")
        errors = validate(spec, facts)
        if errors:
            print(json.dumps({"valid": False, "errors": errors}, indent=2))
            return 1
        print(json.dumps(plan(spec, facts) if args.command == "plan" else {"valid": True}, indent=2))
    elif args.command == "generate":
        print(json.dumps(generate(args.project, args.dist), indent=2))
    else:
        report = qa(args.dist)
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
