import re

SOLUTION_FILE = "ui/app.js"
BANNED = ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "localStorage", "sessionStorage")


def test_never_parses_server_text_as_html(lab_file):
    js = lab_file.read_text()
    found = [b for b in BANNED if b in js]
    assert not found, f"remove: {found}"


def test_uses_text_content_for_answer_and_list_items(lab_file):
    js = lab_file.read_text()
    assert re.search(r"li\.textContent\s*=\s*text", js)
    assert re.search(r"answer\.textContent\s*=", js)


def test_key_only_goes_in_the_authorization_header(lab_file):
    js = lab_file.read_text()
    assert '"Bearer " + $("key").value' in js and 'credentials: "omit"' in js
