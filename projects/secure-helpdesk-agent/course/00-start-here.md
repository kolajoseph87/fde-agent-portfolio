# Lesson 00: Start here

## Who this course is for
IT and security staff who know some Python and have done the `agent-guardrails` course (or know what an input guard, tool policy and audit log are). You will build a real AI agent with those parts, and put it behind a safe API.

## What you will build
A service desk agent for **Ridgeway Health**, a made-up hospital. It reads a ticket, finds a fix in the knowledge base, checks the user's account, and proposes changes. A second person must approve every change.

By the end you have:
- the agent loop, with every guard in the right order
- an API with keys, roles, limits and safe errors
- 12 red-team attacks that all fail, and 10 eval cases that all pass
- a daily token budget per key, and the cost of every reply
- a small web page that cannot be hit by XSS
- a container that passes 6 ship checks, running privately in Azure

## What you need
- A Mac (Terminal) or Windows with WSL (Ubuntu)
- Python 3.12 or newer. On a Mac: `brew install python@3.13`
- No AI account. Everything runs with a mock model on your own computer.
- Azure only for Lesson 10 (optional): the shared platform in `../azure-agent-platform`

## Terminal rules (read them once, use them always)
1. In every new terminal, go to this folder and run `source .venv/bin/activate` first.
2. Run tests as `python -m pytest`, never plain `pytest`.
3. If a downloaded file arrives as `name (1).ext`, rename it.
4. Copy command blocks exactly. They never contain `#` comments, because zsh on a Mac breaks on them when pasted.

## Setup, step by step

**Step 1.** Get the code (skip if you already have the repo).
```bash
git clone https://github.com/kolajoseph87/fde-agent-portfolio.git
cd fde-agent-portfolio/projects/secure-helpdesk-agent
```

**Step 2.** Make a private Python space. On WSL/Ubuntu use `python3` instead of `python3.13`.
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
```

**Step 3.** Install the agent, its tools, and your `agent-guardrails` package (from the folder next to this one).
```bash
pip install -r requirements-dev.txt
```

**Step 4.** Check that it works.
```bash
python -m pytest -q
python -m app.evals
```
Every test should pass, and the evals should say `Pass rate: 100%`.

## How every lesson works
| Step | What you do |
| --- | --- |
| 1. Learn | Read the idea in simple words |
| 2. Build | Fill in the TODOs in the lab's `start` folder |
| 3. Test | Run the lab's tests until they pass |
| 4. Attack | Try to break it |
| 5. Secure it | Why the control works, and where it is weak |
| 6. FDE angle | How to explain it to a customer |
| 7. Quick check | 3 questions. Answers at the end |

The lab tests fail at first. That is normal:
```bash
python -m pytest labs/lab-02-tools -q
```
Stuck? The answers are in `app/` (and `ui/app.js` for lab 09). You can also see the code as it was at the end of any lesson, and come back:
```bash
git checkout secure-helpdesk-agent/lesson-04
git checkout main
```

## Course map
| Lesson | You build | It stops |
| --- | --- | --- |
| [01](01-the-job.md) | Nothing yet: the job and the design | |
| [02](02-tools.md) | Tools on a deny-by-default policy | The agent using a tool it should not |
| [03](03-the-plan.md) | A safe parser for the model's plan | Running whatever the model writes |
| [04](04-the-loop.md) | The agent loop | Attacks getting past a missing step |
| [05](05-the-api.md) | API keys and roles | Guessed keys, stolen settings |
| [06](06-red-team.md) | The red-team judge | Shipping a control that does not work |
| [07](07-evals.md) | Eval scoring | Shipping an agent that does not help |
| [08](08-cost.md) | A daily token budget | A loop or an attacker running up the bill |
| [09](09-web-page.md) | A safe web page | XSS, stolen keys |
| [10](10-ship-it.md) | Container ship checks, deploy | Leaky or unsafe images |

Time: about 1 hour per lesson.
