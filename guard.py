"""Destination guard for dynamic QR codes: scores the risk of every destination change and
validates bulk CSV uploads, so a hijacked account can't quietly point printed codes at a
phishing page."""
import csv, io, ipaddress, re
from urllib.parse import urlparse

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "cutt.ly", "rb.gy"}
RISKY_TLDS = {"zip", "mov", "top", "xyz", "click", "country", "gq", "tk"}
CONFUSABLE = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s"})


def registrable(host):
    parts = host.lower().strip(".").split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def skeleton(domain):
    return domain.lower().replace("rn", "m").translate(CONFUSABLE)


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def score_change(old_url, new_url, trusted_domains):
    reasons, score = [], 0
    u = urlparse(new_url)
    host = (u.hostname or "").lower()
    if u.scheme != "https":
        score += 20; reasons.append("not https")
    try:
        ipaddress.ip_address(host); score += 40; reasons.append("raw IP address")
    except ValueError:
        pass
    if host.startswith("xn--") or ".xn--" in host:
        score += 30; reasons.append("punycode domain")
    if host in SHORTENERS:
        score += 30; reasons.append("URL shortener hides the real destination")
    if host.rsplit(".", 1)[-1] in RISKY_TLDS:
        score += 15; reasons.append("high-abuse TLD")
    new_reg = registrable(host)
    old_reg = registrable(urlparse(old_url).hostname or "")
    for t in trusted_domains | {old_reg}:
        if new_reg != t and (skeleton(new_reg) == skeleton(t) or edit_distance(new_reg, t) <= 2):
            score += 50; reasons.append(f"look-alike of {t}"); break
    for t in trusted_domains | {old_reg}:
        brand = t.split(".")[0]
        if len(brand) >= 4 and brand in new_reg and new_reg != t:
            score += 30; reasons.append(f"uses the brand '{brand}' on another domain"); break
    if new_reg != old_reg and new_reg not in trusted_domains:
        score += 15; reasons.append("moves to a new domain")
    if re.search(r"login|verify|wallet|password|account-update", new_url, re.I):
        score += 15; reasons.append("credential-style path")
    action = "block" if score >= 60 else "hold_for_review" if score >= 30 else "allow"
    return {"score": score, "action": action, "reasons": reasons}


def validate_bulk(csv_text, trusted_domains):
    rows, out = list(csv.DictReader(io.StringIO(csv_text))), []
    seen = set()
    for i, r in enumerate(rows, start=2):
        problems = []
        if not r.get("code_id"):
            problems.append("missing code_id")
        elif r["code_id"] in seen:
            problems.append("duplicate code_id")
        seen.add(r.get("code_id"))
        if not urlparse(r.get("new_url", "")).hostname:
            problems.append("invalid URL")
            out.append({"line": i, "code_id": r.get("code_id"), "action": "reject", "reasons": problems}); continue
        res = score_change(r.get("old_url", ""), r["new_url"], trusted_domains)
        action = "reject" if problems else res["action"]
        out.append({"line": i, "code_id": r["code_id"], "action": action, "reasons": problems + res["reasons"]})
    return out
