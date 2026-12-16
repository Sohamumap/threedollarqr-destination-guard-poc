from guard import score_change, validate_bulk, edit_distance, skeleton
T = {"acme.com"}

def test_same_domain_allowed():
    assert score_change("https://acme.com/a", "https://acme.com/b", T)["action"] == "allow"

def test_lookalike_blocked():
    r = score_change("https://acme.com/a", "https://acrne.com/login", T)
    assert r["action"] == "block" and any("look-alike" in x for x in r["reasons"])

def test_raw_ip_and_http():
    assert score_change("https://acme.com", "http://10.0.0.1/x", T)["action"] == "block"

def test_shortener_held():
    assert score_change("https://acme.com", "https://bit.ly/abc", T)["action"] == "hold_for_review"

def test_helpers():
    assert edit_distance("acme", "acne") == 1 and skeleton("g00gle.com") == "google.com"

def test_bulk_duplicates_and_invalid():
    res = validate_bulk("code_id,old_url,new_url\na,https://acme.com,https://acme.com/x\na,https://acme.com,https://acme.com/y\nb,https://acme.com,notaurl\n", T)
    assert [r["action"] for r in res] == ["allow", "reject", "reject"]

def test_brand_on_other_domain_blocked():
    r = score_change("https://acme.com/pay", "https://acme-pay.xyz/login", T)
    assert r["action"] == "block" and any("brand" in x for x in r["reasons"])
