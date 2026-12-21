# Lesson 09: A safe web page

**Goal:** a small page to try the agent, that an attacker cannot use to run code in your browser.
**Lab file:** `labs/lab-09-web/start/app.js` (it has an XSS bug: fix it)
**Time:** about 1 hour

## 1. Learn
The page (`ui/`) has three parts: a key box, a chat box, and an approvals list. It is plain HTML, CSS and a little JavaScript. No framework, nothing to download.

The danger is **XSS (cross-site scripting)**. The agent's answer comes from a model, and the model reads tickets that an attacker may have written. If the page puts that text into the page **as HTML**, any `<img src=x onerror=...>` inside it runs as code, and can steal the key.

Four rules, all checked by tests:
| Rule | How |
| --- | --- |
| Server text is never HTML | use `textContent`, never `innerHTML` |
| No code from strings | no `eval`, no `new Function` |
| The key is never stored | read it from the password box; no `localStorage` |
| The browser blocks the rest | a strict Content-Security-Policy: scripts only from this server, nothing inline |

The CSP is set in `app/api.py` (`UI_CSP`). Even if a bug slipped in, inline scripts would still be refused by the browser. That is defense in depth again.

## 2. Build
Open `labs/lab-09-web/start/app.js`. It has three TODOs:
1. `li.innerHTML = text;` should be `li.textContent = text;`
2. `answer.innerHTML = ...` should be `answer.textContent = ...`
3. delete the `localStorage` line

## 3. Test
```bash
python -m pytest labs/lab-09-web -q
python -m pytest tests/test_api.py -q
```

## 4. Attack
Run the agent, and copy the agent key to your clipboard:
```bash
bash scripts/dev-run.sh
```
In a second terminal, in this folder:
```bash
bash scripts/dev-key.sh agent
```
Open http://127.0.0.1:8000, paste the key, and press "Try an attack". The attack is blocked, and the page shows it as plain text.

Now look at the security headers the page gets:
```bash
curl -s -D - -o /dev/null localhost:8000/ | grep -i content-security
```

## 5. Secure it
- **Why it works:** `textContent` treats everything as letters, never as tags. The CSP stops inline scripts even if one appears.
- **The key:** it lives only in the password box. It is sent only in the `Authorization` header, with `credentials: "omit"`, so no cookies are ever involved.
- **Where it is weak:** in Azure the page is private too (no internet access), so it is a local demo tool. For real users, add Entra ID sign-in and serve the page through the customer's gateway.

## 6. FDE angle
Demos sell projects, and demos run in a browser. A page that is safe by design means you can hand the customer the link without a second security review.

## 7. Quick check
1. Why is model output a source of XSS?
2. What does the CSP add, if the code already uses `textContent`?
3. Why not keep the key in `localStorage` for convenience?

<details><summary>Answers</summary>

1. The model can repeat text from tickets or web pages that an attacker wrote, including HTML tags.
2. A second layer: the browser refuses inline scripts and scripts from other sites, even if a bug lets one in.
3. Any script that runs on the page (or a browser extension) can read `localStorage`, so the key would be easy to steal.
</details>
