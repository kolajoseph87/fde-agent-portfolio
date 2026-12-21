# Lesson 00: Start here

## Who this course is for
IT and security staff who know the basics of Python and security, but are new to AI agents. You don't need to know machine learning.

## What you will build
A Python package called `agent-guardrails`. It is a safety kit that any AI agent can use. By the end, you will have built 7 safety parts and joined them into a small working agent that stops real attacks.

## What you need
- A Mac (Terminal) or Windows with WSL (Ubuntu)
- Python 3.11 or newer: check with `python3 --version` (Anaconda's Python is often older; see Step 2)
- Git: check with `git --version`
- A code editor, such as VS Code
- No AI account or API key. Everything runs on your own computer.

## Setup, step by step

**Step 1.** Get the code.
```bash
git clone https://github.com/kolajoseph87/fde-agent-portfolio.git
cd fde-agent-portfolio/projects/agent-guardrails
```

**Step 2.** Make a private Python space for this project (a "virtual environment"), using Python 3.11 or newer.

If your prompt starts with `(base)`, you are inside Anaconda, which often has an older Python. Leave it, and stop it turning on in every new terminal (skip this if you don't see `(base)`):
```bash
conda deactivate
conda config --set auto_activate_base false
```
On a Mac, install a current Python with Homebrew if you don't have one:
```bash
brew install python@3.13
```
Now make the virtual environment with that Python. On WSL/Ubuntu, use `python3 -m venv .venv` instead, after checking `python3 --version`.
```bash
python3.13 -m venv .venv
source .venv/bin/activate
python --version
pip install --upgrade pip
```
`python --version` must say 3.11 or higher.
You will see `(.venv)` at the start of your prompt. Run `source .venv/bin/activate` again each time you open a new terminal.

**Step 3.** Install the project and the test tool.
```bash
pip install -e . pytest
```

**Step 4.** Check that it works.
```bash
python -m pytest -q
```
You should see `42 passed`.

**Tip:** always run tests as `python -m pytest`, not just `pytest`. If Anaconda or another Python is installed, plain `pytest` may run the wrong copy and fail with errors like `cannot import name 'UTC'`. `python -m pytest` always uses the Python in your `.venv`.

## How every lesson works
Each lesson has the same 7 steps:

| Step | What you do |
| --- | --- |
| 1. Learn | Read the idea in simple words |
| 2. Build | Fill in the code in the lab's `start` folder, one step at a time |
| 3. Test | Run the lab's tests until they pass |
| 4. Attack | Try to break your code like an attacker would |
| 5. Secure it | Learn why the defense works, and where it is weak |
| 6. FDE angle | Learn how to explain it to a customer |
| 7. Quick check | Answer 3 questions (answers are at the end of the lesson) |

## How to check your work
Each lab has its own tests. For example, for Lesson 02:
```bash
python -m pytest labs/lab-02-input-guard -q
```
At first the tests fail. That is normal. Your job is to make them pass.

## Stuck? Look at the answer
The finished code for every lab is in `src/agent_guardrails/`. You can also see the project exactly as it was at the end of any lesson. The first command takes you there; the second brings you back:
```bash
git checkout agent-guardrails/lesson-02
git checkout main
```

## Course map
| Lesson | You build | Attack it stops |
| --- | --- | --- |
| [01](01-why-guardrails.md) | Nothing yet: the big idea | |
| [02](02-input-guard.md) | Input guard | "Ignore your rules…" |
| [03](03-untrusted-data.md) | Data cleaner | Hidden orders inside documents |
| [04](04-tool-rules.md) | Tool rules | The agent using a tool it shouldn't |
| [05](05-human-approval.md) | Human approval | The agent changing things on its own |
| [06](06-output-guard.md) | Output guard | Leaking personal data or secret instructions |
| [07](07-audit-log.md) | Audit log | Someone hiding what happened |
| [08](08-limits.md) | Limits | Endless loops and request floods |
| [09](09-put-it-together.md) | A small agent using all of it | All of the above, at once |

Time: about 1 hour per lesson, about 9 hours in total.
