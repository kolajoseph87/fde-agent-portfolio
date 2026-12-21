# Lesson 10: Ship it

**Goal:** check the container is built safely, then run the agent privately in Azure.
**Lab file:** `labs/lab-10-ship/start/shipcheck.py` (you write `check_dockerignore()`)
**Time:** about 1 hour (Azure part optional)

## 1. Learn
The image is what actually runs. Six checks, in `app/shipcheck.py`:
| Rule | Check | Why |
| --- | --- | --- |
| SHIP-1 | runs as a numeric non-root user | a break-out starts with fewer rights |
| SHIP-2 | base images have a fixed tag or digest, never `latest` | the same build every time |
| SHIP-3 | no `ADD` from a URL | it downloads code with no checksum |
| SHIP-4 | no secret in `ENV` or `ARG` | they stay in the image layers forever |
| SHIP-5 | has a `HEALTHCHECK` | the platform can see when it is broken |
| SHIP-6 | `.dockerignore` starts with `*` | the build context is an allow-list |

SHIP-6 is about **what goes into the build**. The image is built from the `projects/` folder, so it can install your `agent-guardrails` package. That folder also holds virtual environments, test data and other projects. So `projects/.dockerignore` starts with `*` (send nothing), then lists only what the image needs. Deny by default, again.

## 2. Build
Open `labs/lab-10-ship/start/shipcheck.py` and write `check_dockerignore`: skip empty lines and comments, and pass only if the first real line is `*`.

## 3. Test
```bash
python -m pytest labs/lab-10-ship -q
python -m app.shipcheck Dockerfile ../.dockerignore
```
You should see 6 PASS lines.

## 4. Attack
Make the image unsafe in a copy, and watch the checks catch it:
```bash
sed 's/^USER 10001/USER root/' Dockerfile > /tmp/Dockerfile.bad
python -m app.shipcheck /tmp/Dockerfile.bad ../.dockerignore
```
SHIP-1 fails.

**Optional: run it in Azure.** If you built the shared platform, deploy and test from the platform folder:
```bash
cd ../azure-agent-platform
source .venv/bin/activate
bash apps/helpdesk-agent/deploy.sh
bash scripts/app-test.sh --app helpdesk-agent --key agent
bash scripts/platform-check.sh
```
Expect `5 of 5 checks passed` and `31 of 31 checks OK`.

## 5. Secure it
- **Why it works:** the checks run in CI on the real Dockerfile, so an unsafe change fails before it is built.
- **The whole chain:** safe code (lessons 02 to 09), a safe image (this lesson), a private platform (no internet access, own identity, own secrets).
- **Where it is weak:** these are 6 simple rules. Add an image scanner (for example Trivy, or Microsoft Defender for Containers) to find known holes in the packages inside the image, and pin the base image by digest.

## 6. FDE angle
At hand-over, give the customer three things: the red-team results, the eval pass rate, and the ship and platform check output. Together they answer "is it safe, does it work, and is it built right?" in one page.

**What comes next:**
- real model in live mode, with the evals run several times per case
- Entra ID sign-in instead of API keys
- the approvals in a database, so it can run more than one replica

## 7. Quick check
1. Why build from `projects/` and not from this folder?
2. What does an allow-list `.dockerignore` protect against?
3. Name two checks a simple rule list cannot replace.

<details><summary>Answers</summary>

1. The image needs the `agent-guardrails` package, which lives in the folder next to this one.
2. Secrets, test data, virtual environments and other projects ending up in the image by accident.
3. Scanning the packages in the image for known holes, and checking the base image's digest and signature.
</details>
