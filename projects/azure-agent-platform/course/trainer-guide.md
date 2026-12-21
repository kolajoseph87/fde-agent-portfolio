# Trainer guide

How to run this course for a team. Students learn on their own; you check progress and answer questions.

## Who it's for
IT, cloud and security staff with basic Azure and Python. No AI experience needed.

## Before you start
- Each student needs their **own** personal Azure subscription for lessons 05 and 07 to 10. Never a shared or work one. Ask them to add a budget alert (25 USD a month) first.
- They change `PORTFOLIO_SUBSCRIPTION` in `scripts/lib.sh` and `src/agent_platform/names.py` to their own subscription name (Lesson 02). The tests catch it if they change only one.
- Lessons 01 to 04, 06 and all labs need no Azure. A student without a subscription can still do all labs.

## Suggested schedule (5 weeks, about 2 hours a week)
| Week | Lessons | What students hand in |
| --- | --- | --- |
| 1 | 00, 01, 02 | Lab 02 passing, plus the fake-subscription attack output |
| 2 | 03, 04 | Labs 03 and 04 passing, plus one more network mistake and the rule that catches it |
| 3 | 05, 06 | Lab 05 and 06 passing, plus the "Public network access is disabled" error from their Mac |
| 4 | 07, 08 | Lab 07 and 08 passing, plus `5 of 5 checks passed` and the Ctrl+C test |
| 5 | 09, 10 | Labs 09 and 10 passing, plus their before-and-after compare output |

## How students hand in work
1. Each student forks the repo on GitHub.
2. They push when a lab passes. GitHub Actions runs the tests.
3. They send you the link. You run `python -m pytest labs/lab-0X-... -q` on their fork, or read their Actions run.
4. Azure outputs: they paste text output into the hand-in, never screenshots with IDs, keys or emails in them.

## Check-in questions for each week
- What does this control stop, and what can still get past it?
- If this setting is changed by hand, which rule catches it?
- How would you explain this to a customer's security team in one sentence?

## Common mistakes
| Lesson | Mistake | Hint to give |
| --- | --- | --- |
| 00 | Running plain `pytest`, or forgetting `source .venv/bin/activate` | "Which Python is running? Try `which python`." |
| 00 | Pasting command blocks with `#` notes added | "zsh on a Mac runs `#` as a command when pasted." |
| 02 | `match` instead of `fullmatch` | "Does `good-name;rm` pass?" |
| 03 | `if internal:` instead of `is True` | "What if the setting is missing?" |
| 04 | Basic registry marked as pass | "Is it really private? Where is the reason written?" |
| 05 | KV-4 checks only the default action | "Deny, but with an IP left in the list?" |
| 06 | Comparing IDs without `.lower()` | "Azure returns `resourceGroups` and `resourcegroups`." |
| 06 | ROLE-4 checks for `/secrets/` only | "Whose secrets? Try app `helpdesk`." |
| 07 | `minReplicas` missing treated as a failure | "What is the default?" |
| 08 | Calling `scale(0)` only after a passing test | "What if the test crashes?" |
| 09 | Using the app name in a path without checking it | "What does `../../x` do?" |
| 10 | Comparing by rule only, not `subject:rule` | "Two apps, same rule?" |

## Azure problems students hit
| Error | Fix |
| --- | --- |
| `the current subscription is '...'` | `az account set --subscription <their portfolio subscription>` |
| `TasksOperationsNotAllowed` on `az acr build` | Some free or trial subscriptions block registry builds. Build locally with Docker and push, or use a pay-as-you-go subscription |
| `RoleAssignmentExists` or "principal not found" | Wait one minute and run again. The scripts retry, and are safe to re-run |
| Self-test asks for a key | Use `--key agent` with `app-test.sh`, or `bash scripts/app-key.sh --app helpdesk-agent --key agent`. Run `deploy.sh` again to rotate all keys |
| `az containerapp exec` closes at once | The app has no running copy yet. `app-test.sh` waits for one; run it instead of `exec` directly |

## Answers
- Lab answers: `src/agent_platform/`.
- Quiz answers: at the end of each lesson.
- Any lesson's finished state: `git checkout azure-agent-platform/lesson-0X`.
- Reset a student's lab: `git checkout main -- labs/lab-0X-.../start`.

## Grading (pass or not yet)
| Area | Pass means |
| --- | --- |
| Labs | All 9 lab test sets pass |
| Azure | Platform built, helpdesk agent passes its self-test, check shows 31 of 31 (with ACR-3 as RISK) |
| Proof | Before-and-after compare with no new failures, and the old resource group deleted |
| Explaining | Can explain the network, the vault and the roles to a "customer" in 5 minutes |
