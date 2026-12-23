import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["DATABASE_URL"] = "sqlite://"
import fitz, pytest
import config, db, services as sv

def pdf(text=""):
    d = fitz.open(); p = d.new_page()
    if text: p.insert_text((50, 50), text)
    return d.tobytes()
def test_extract():
    assert sv.extract("a.pdf", pdf("Hello"))[1] == [(1, "Hello")]
@pytest.mark.parametrize("name,data", [("a.txt", b"x"), ("a.pdf", b"x"), ("a.pdf", b"%PDFjunk"), ("a.pdf", pdf())])
def test_bad_files(name, data):
    with pytest.raises(ValueError): sv.extract(name, data)
def test_password_and_db():
    h = sv.hash_pw("secret123")
    assert sv.check_pw("secret123", h) and not sv.check_pw("no", h)
    assert db.add(db.User(username="t", password_hash=h)).id
def test_scoring():
    assert sv.is_correct({"options": ["A","B"], "answer": "A"}, "A")
def test_missing_key(monkeypatch):
    monkeypatch.setattr(config, "KEY", "")
    with pytest.raises(RuntimeError): sv.client()
