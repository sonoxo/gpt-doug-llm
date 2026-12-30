"""Sonoxo Toolbox. Local sales and fulfillment, no payment credentials."""
import argparse
import csv
import json
import os
import re
import sqlite3
import sys
import webbrowser
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

import revenue_swarm as swarm
import sonoxo_cashapp_billing as billing

OFFERS = {
    "report": ("Sonoxo", "Sales intelligence", "A private HTML report showing monthly sales and your strongest products from one sales CSV.", "sales orders products analytics revenue"),
    "automation": ("GPT-DOUG", "Workflow automation", "One local workflow, a repeatable launch command and a handoff session.", "manual automation workflow process repetitive"),
    "world": ("XUNIA", "Interactive world", "A custom Starfall browser walkthrough for a venue or event.", "venue map game virtual interactive tour"),
    "review": ("Glass Onion", "Security readiness", "A defensive review of supplied policies and a prioritized remediation checklist.", "security review compliance policy"),
    "studio": ("Sonoxo Studio", "Creator launch", "A release plan and branded landing page for a creator campaign.", "music creator launch campaign artist"),
}
STYLE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
<title>Sonoxo • Toolbox</title><style>
body{background:#08151c;color:#eff5ef;font:17px/1.6 system-ui;max-width:1040px;margin:auto;padding:5vw}
h1{font-size:clamp(40px,7vw,86px);letter-spacing:-.06em;line-height:1;margin:28px 0}
small{color:#91f2ca;font:13px monospace;letter-spacing:2px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}
article{background:#11252f;border:1px solid #29434c;border-radius:18px;padding:24px;overflow-wrap:anywhere}
p{color:#c0d2d9}a{display:inline-block;background:#91f2ca;color:#10242d;border-radius:50px;padding:10px 18px;text-decoration:none;font-weight:650}
meter{width:100%;height:24px}h2{line-height:1.15} @media print{*{color:black!important;background:white!important}}
</style><small>SONOXO　 /　 TOOLBOX</small>"""


def usd(cents):
    return f"${cents//100:,}.{cents%100:02}"


def store(email=""):
    if email and not re.fullmatch(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+[.][A-Za-z]{2,}", email):
        raise ValueError("Use a public sales email")
    page = STYLE + "<h1>What do you need built?</h1><p>Request a written scope and price before paying.</p><main>"
    for key, (brand, title, detail, _) in OFFERS.items():
        request = quote(f"Please quote {title}. My goal is ... My timeline is ...")
        link = (f'<a href="mailto:{email}?subject={quote(title)}&body={request}">Request quote ↗</a>'
                if email else "Preview • sales email unset")
        page += f"<article><small>{brand.upper()}</small><h2>{title}</h2><p>{detail}</p>{link}</article>"
    return page + "</main>"


def report(path, client):
    months, products = Counter(), Counter()
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != ["date", "product", "amount"]:
            raise ValueError("Expected date,product,amount")
        for i, row in enumerate(rows, 1):
            name = (row["product"] or "").strip()
            if i > 100000 or not 0 < len(name) <= 120 or None in row:
                raise ValueError("Check product names, columns and 100k row limit")
            month = date.fromisoformat(row["date"] or "").isoformat()[:7]
            value = row["amount"] or ""
            if not re.fullmatch(r"[0-9]{1,7}([.][0-9]{1,2})?", value):
                raise ValueError(f"Invalid sale on row {i+1}")
            cents = billing.amount_to_cents(value)
            months[month] += cents
            products[name] += cents
    if not months:
        raise ValueError("No sales rows")
    total = sum(months.values())
    page = STYLE + f"<h1>{escape(client)}</h1><p>Gross sales • {i:,} entries • USD</p><h2>{usd(total)}</h2><main>"
    for title, data in [("Monthly sales", sorted(months.items())), ("Top 10 products", products.most_common(10))]:
        page += f"<article><h2>{title}</h2>"
        for label, amount in data:
            page += f'<p>{escape(label)} · {usd(amount)}<meter max="{total}" value="{amount}"></meter></p>'
        page += "</article>"
    return page + "</main><p>Each bar shows share of gross sales. Excludes refunds, costs and taxes unless already reflected in supplied amounts.</p>"


def drafts(path, ranking):
    records = json.loads(path.read_text())
    if not isinstance(records, list) or not 1 <= len(records) <= 500:
        raise ValueError("Supply 1–500 authorized leads")
    def run(stage, prompt, p, prior):
        words = set(re.findall("[a-z]+", p.pain.lower()))
        scores = {k:len(words.intersection(v[3].split())) for k,v in OFFERS.items()}
        key = max(scores, key=lambda k:(scores[k], ranking.get(k,0)))
        qualified = bool(scores[key] and p.organization.strip())
        title = OFFERS[key][1]
        output = {
            "scout":p.pain, "qualify":"Review fit" if qualified else "Insufficient evidence",
            "match":key, "proposal":OFFERS[key][2],
            "outreach_draft":f"Hello {p.organization}, would a scoped quote for {title} help with {p.pain}?",
            "qa":"Review before sending",
        }[stage]
        if not qualified and stage not in ("scout","qualify"):
            output = "Hold for manual review"
        return {"output":output, "review_passed":qualified}
    config = swarm.SwarmConfig(requested_workers=2, hard_max_workers=2, persist=False)
    engine = swarm.RevenueSwarm(config, runner=run)
    return engine.run([swarm.Prospect.from_mapping(r) for r in records])["pipelines"]


def scorecard(db):
    # Use only this product line's manually reconciled invoices as feedback.
    totals = Counter()
    for row in db.execute("SELECT description,amount_cents FROM invoices WHERE status='paid' AND payment_tag=?", (billing.CASH_TAG,)):
        key = row["description"].partition(" | ")[0].removeprefix("Toolbox/")
        if key in OFFERS and row["description"].startswith("Toolbox/"):
            totals[key] += row["amount_cents"]
    return totals


def order(db, key, client, scope, amount, confirmed):
    if not confirmed or not scope.strip() or not re.fullmatch(r"[0-9]{1,7}([.][0-9]{1,2})?",amount):
        raise ValueError("Confirm agreed scope, recipient and USD price")
    return billing.issue(db, client, f"Toolbox/{key} | {scope.strip()}", amount)


def invoice_page(item):
    return STYLE + f"""<h1>Invoice {escape(item['invoice_id'])}</h1>
    <article><small>{escape(item['status'].upper())}</small><h2>{escape(item['client'])}</h2>
    <p>{escape(item['description'])}</p><h2>USD ${item['amount_usd']}</h2>
    <p>{escape(item['payment_instructions'])}</p>
    <a href="{billing.CASH_APP_URL}">Open Cash App ↗</a></article>"""


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("store").add_argument("--email",default=os.getenv("TOOLBOX_EMAIL",""))
    sub.add_parser("leads").add_argument("file",type=Path)
    new = sub.add_parser("invoice")
    new.add_argument("offer",choices=OFFERS)
    new.add_argument("client")
    new.add_argument("scope")
    new.add_argument("amount")
    new.add_argument("--agreed-and-tag-verified",action="store_true")
    pay = sub.add_parser("receipt")
    pay.add_argument("id")
    pay.add_argument("--confirmed-in-cashapp",action="store_true")
    deliver = sub.add_parser("deliver")
    deliver.add_argument("id")
    deliver.add_argument("file",type=Path)
    sub.add_parser("status")
    sub.add_parser("sample")
    a = parser.parse_args()
    home = Path.home()/".local/share/sonoxo-toolbox"
    home.mkdir(parents=True,exist_ok=True,mode=0o700)
    db = billing.connect(Path(os.environ.get("SONOXO_BILLING_DB",home/"billing.sqlite3")))
    def write(name, data):
        path = home/name
        tmp = home/(name+"."+os.urandom(8).hex())
        with tmp.open("x",encoding="utf-8") as f:
            f.write(data)
        tmp.replace(path)
        print(path)
        return path
    with db:
        if a.cmd in (None,"store"):
            email = getattr(a,"email",os.getenv("TOOLBOX_EMAIL",""))
            if not email and sys.stdin.isatty() and sys.stdout.isatty():
                email = input("Public sales email for quote requests (Enter for preview): ").strip()
            page = write("store.html",store(email))
            if not email:
                print("Preview only. Enable quote requests with store --email YOUR_PUBLIC_EMAIL")
            if sys.stdout.isatty():
                webbrowser.open(page.as_uri())
        elif a.cmd=="sample":
            sample = write("example.csv","date,product,amount\n2026-01-01,Workshop,150.00\n2026-02-05,Workshop,150.00\n2026-02-10,Guide,29.99\n")
            page = write("sample.html",report(sample,"Sample • fictional sales"))
            if sys.stdout.isatty():
                webbrowser.open(page.as_uri())
        elif a.cmd=="leads":
            write("drafts.json",json.dumps(drafts(a.file,scorecard(db)),indent=2))
        elif a.cmd=="invoice":
            item = order(db,a.offer,a.client,a.scope,a.amount,a.agreed_and_tag_verified)
            write(item["invoice_id"]+".html",invoice_page(item))
        elif a.cmd=="receipt":
            import getpass
            if not a.confirmed_in_cashapp:
                parser.error("Confirm the exact amount and invoice in Cash App first")
            if not re.fullmatch("SX-[A-F0-9]{12}",a.id):
                raise ValueError("Invalid invoice identifier")
            item = billing.invoice(db,a.id)
            print(item["client"],item["amount_usd"],item["description"])
            billing.verify_receipt(db,a.id,getpass.getpass("Verified transaction reference: "),True)
        elif a.cmd=="deliver":
            if not re.fullmatch("SX-[A-F0-9]{12}",a.id):
                raise ValueError("Invalid invoice identifier")
            item = billing.invoice(db,a.id)
            if item["status"]!="paid" or not item["description"].startswith("Toolbox/report | "):
                raise ValueError("Requires a reconciled report order")
            write(a.id+"-sales.html",report(a.file,item["client"]))
        print("Toolbox gross receipts • manually confirmed USD", dict((k,usd(v)) for k,v in scorecard(db).most_common()))
        print("All billing records by status",billing.report(db))
        if a.cmd is None:
            parser.print_help()
    db.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, csv.Error, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f"Stopped: {exc}")
