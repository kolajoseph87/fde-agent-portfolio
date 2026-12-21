# Lesson 00: Start here

## Who this course is for
IT, cloud and security staff who know a little Azure and a little Python. You want to run AI agents in Azure safely, the way a Forward Deployed Engineer (FDE) would at a customer.

## What you will build
A **shared, private platform** in Azure where many AI agent apps can run:
- nothing on it can be reached from the internet
- each app has its own identity, its own secrets and only the roles it needs
- apps are off when idle, so the whole thing costs about 13 to 15 USD a month
- a checker **measures** all of this, so you can prove it, not just say it

You will also move a real app (the `secure-helpdesk-agent`) onto it, and prove the move made it safer.

## What you need
- A Mac (Terminal) or Windows with WSL (Ubuntu)
- Python 3.11 or newer, Git, and the Azure CLI. On a Mac: `brew install python@3.13 git azure-cli jq`
- For lessons 05, 07, 08, 09 and 10: a **personal** Azure subscription. Never a work one. The scripts only run in a subscription named `fde-agent-portfolio` (Lesson 02 shows why, and how to change it for your own name)
- Lessons 01 to 04 and all labs run on your own computer. No Azure needed

## Terminal rules (read these once, use them always)
1. In every new terminal, go to the project folder and run `source .venv/bin/activate` first. Without it, `python` may be "command not found" or the wrong Python runs.
2. Run tests as `python -m pytest`, never plain `pytest`.
3. If a downloaded file arrives as `name (1).ext`, rename it, so the scripts find the right name.
4. Copy command blocks exactly. They never contain `#` comments, because zsh on a Mac breaks on them when pasted.

## Setup, step by step

**Step 1.** Get the code.
```bash
git clone https://github.com/kolajoseph87/fde-agent-portfolio.git
cd fde-agent-portfolio/projects/azure-agent-platform
```

**Step 2.** Make a private Python space (a "virtual environment").

If your prompt starts with `(base)`, Anaconda is on and its Python may be too old. Turn it off first:
```bash
conda deactivate
conda config --set auto_activate_base false
```
Then make the virtual environment. On WSL/Ubuntu, use `python3` instead of `python3.13`.
```bash
python3.13 -m venv .venv
source .venv/bin/activate
python --version
pip install --upgrade pip
```
`python --version` must say 3.11 or higher. You now see `(.venv)` at the start of your prompt.

**Step 3.** Install the project and the test tool.
```bash
pip install -e . -r requirements-dev.txt
```

**Step 4.** Check that it works.
```bash
python -m pytest -q
```
Every test should pass.

**Step 5.** See the checker work on made-up data.
```bash
python -m agent_platform check examples/snapshot-platform
```
You should see `30 of 30 checks OK`.

## How every lesson works
| Step | What you do |
| --- | --- |
| 1. Learn | Read the idea in simple words |
| 2. Build | Fill in the code in the lab's `start` folder, or run a script |
| 3. Test | Run the lab's tests until they pass |
| 4. Attack | Try to break it like an attacker, or like a tired engineer |
| 5. Secure it | Why the control works, and where it is weak |
| 6. FDE angle | How to explain it to a customer |
| 7. Quick check | 3 questions. Answers at the end |

Each lab's tests fail at first. That is normal. Your job is to make them pass:
```bash
python -m pytest labs/lab-02-names -q
```
Stuck? The answers are in `src/agent_platform/`. You can also see the project as it was at the end of any lesson, and come back:
```bash
git checkout azure-agent-platform/lesson-03
git checkout main
```

## Course map
| Lesson | You learn | Lab | Azure? |
| --- | --- | --- | --- |
| [01](01-why-a-platform.md) | Why one shared platform | none | no |
| [02](02-names-and-guards.md) | Fixed names, and a guard for the right subscription | names | no |
| [03](03-private-network.md) | VNet, subnets, internal-only environment | network | no |
| [04](04-registry.md) | Container registry without passwords | registry | no |
| [05](05-key-vault.md) | Private Key Vault. Then build the platform | keyvault | yes |
| [06](06-least-privilege.md) | One identity per app, one role per secret | roles | no |
| [07](07-deploy-an-app.md) | Deploy an app on the platform | app | yes |
| [08](08-on-test-off.md) | Turn on, test, always turn off | on-test-off | yes |
| [09](09-measure.md) | Measure the platform with a snapshot | measure | yes |
| [10](10-before-and-after.md) | Prove it: before and after. Clean up | before-after | yes |

Time: about 1 hour per lesson, about 10 hours in total. Azure cost while you learn: a few dollars.
