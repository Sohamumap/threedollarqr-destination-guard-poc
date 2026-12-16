# Destination guard for dynamic QR codes

**An independent proof of concept for 3 Dollar QR, built by Soham Umap ([Narrator Systems](https://narrator.systems)).**

> I am not affiliated with 3 Dollar QR. I read your public site and launch post, worked out a problem I think you are likely to face as you grow, and built a small working answer to it. Everything here runs on made-up sample data. Nothing comes from your systems.

## What I understand you do

3 Dollar QR offers cheap dynamic QR codes whose destination can be changed after printing, with bulk creation and updates for businesses that print many codes.

## The problem I think you face

The feature that makes dynamic QR codes useful, changing the destination after printing, is also the risk. If an account is taken over, or a bulk CSV contains a mistake, every printed menu, flyer and payment sign can quietly point to a phishing page or a dead link, and customers trust the code because it is printed by the business. QR phishing ('quishing') is a growing attack for exactly this reason.

## What this proof of concept does

- Scores every destination change: not https, raw IP, punycode, URL shorteners, high-abuse TLDs, credential-style paths, a move to a new domain, and look-alike domains (character swaps such as rn for m, and edit distance).
- Allows low-risk changes, holds medium-risk ones for review (for example by email confirmation) and blocks high-risk ones.
- Validates bulk CSV updates line by line: missing or duplicate code ids, invalid URLs and risky destinations, with line numbers.
- Works before any printed code changes, so a mistake or attack never reaches a customer's phone.

## How it works

```mermaid
flowchart TD
    A[Destination change: single edit or bulk CSV] --> B[Parse and validate rows]
    B -->|bad row| R[Reject with line number]
    B --> C[Score new URL]
    C --> C1[https? raw IP? punycode?]
    C --> C2[Shortener? risky TLD? credential path?]
    C --> C3[Look-alike of trusted or current domain?]
    C1 & C2 & C3 --> D{Score}
    D -->|low| E[Apply change]
    D -->|medium| F[Hold: owner confirms by email]
    D -->|high| G[Block and alert owner]
```

## Architecture

```mermaid
flowchart LR
    UI[Dashboard edit / CSV upload] --> VB[guard.validate_bulk]
    VB --> SC[guard.score_change]
    TD[(Account's trusted domains)] --> SC
    SC --> DEC{allow / hold / block}
    DEC --> RED[Redirect service]
    DEC --> AL[Owner alert]
```

## Run it

Needs Python 3.10 or newer. No other packages are needed except `pytest` for the tests.

```bash
python3 demo.py          # runs the end-to-end demo on the sample data
python3 -m pytest -q     # runs the tests (7 passed)
```

## Demo output

```text
line 2  menu-01   allow            looks fine
line 3  menu-02   allow            looks fine
line 4  promo-07  hold_for_review  URL shortener hides the real destination; moves to a new domain
line 5  pay-01    block            high-abuse TLD; uses the brand 'cafebrava' on another domain; moves to a new domain; credential-style path
line 6  pay-02    block            look-alike of cafebrava.com; uses the brand 'cafebrava' on another domain; moves to a new domain
line 7  wifi-01   block            not https; raw IP address; moves to a new domain
line 8  menu-02   reject           duplicate code_id

2 applied, 5 held or rejected before any printed code changed
```

## What's in the repo

| File | What it does |
|---|---|
| `guard.py` | Risk scoring, look-alike detection and bulk CSV validation |
| `data/bulk.csv` | A made-up bulk update for a cafe with planted problems |
| `demo.py` | Validates the CSV and shows what would be applied, held or rejected |
| `tests/` | Tests for each signal and the bulk checks |

## What I inferred, and the limits

I inferred this from 3 Dollar QR's dynamic codes and bulk updates. I don't know what checks you already run on destination changes. The weights are simple defaults; a real version would add a URL reputation feed and learn from reviewed holds.

This is a starting point, sized to show the approach in an afternoon's read, not a finished product. In a real engagement I would build it against your actual stack, data and edge cases.

## Work with me

I'm Soham Umap, founder of [Narrator Systems](https://narrator.systems). I build practical AI agents and automation, and I'd be glad to take this further with your team, whether that means hardening this idea, building something adjacent, or a written review of where your product could improve.

- Website: [narrator.systems](https://narrator.systems)
- GitHub: [@Sohamumap](https://github.com/Sohamumap)
