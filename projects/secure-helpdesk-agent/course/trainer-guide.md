# Trainer guide

How to run this course for a team. Students learn on their own; you check progress and answer questions.

## Who it's for
IT and security staff with basic Python, ideally after the `agent-guardrails` course. No AI account needed. Azure only for the optional part of Lesson 10.

## Suggested schedule (5 weeks, about 2 hours a week)
| Week | Lessons | What students hand in |
| --- | --- | --- |
| 1 | 00, 01, 02 | Lab 02 passing, plus their own tool table for a process at their work (no real data) |
| 2 | 03, 04 | Labs 03 and 04 passing, plus one plan that got past their parser and why it was still safe |
| 3 | 05, 06 | Labs 05 and 06 passing, plus one new attack that passes the input guard but is stopped later |
| 4 | 07, 08 | Labs 07 and 08 passing, plus two new eval cases |
| 5 | 09, 10 | Labs 09 and 10 passing, plus the ship check output (and the Azure self-test if they have it) |

## How students hand in work
1. Each student forks `fde-agent-portfolio` on GitHub.
2. They work in `projects/secure-helpdesk-agent` and push when a lab passes. GitHub Actions runs the tests.
3. They send you the link. You run `python -m pytest labs/lab-0X-... -q` on their fork, or read their Actions run.
4. Never screenshots with keys, tokens or real data in them.

## Check-in questions for each week
- If the model is fooled, what is the worst it can do now?
- Which check would catch this if the one you built failed?
- How would you explain this to a customer's security team in one sentence?

## Common mistakes
| Lesson | Mistake | Hint to give |
| --- | --- | --- |
| 00 | Running plain `pytest`, or forgetting `source .venv/bin/activate` | "Which Python is running? Try `which python`." |
| 02 | Returning the real dict instead of a copy | "What happens if the caller edits the result?" |
| 02 | `delete_ticket` left out instead of `forbidden` | "Where would an attempt show up?" |
| 03 | Returning `FALLBACK` itself | "What if someone changes the returned dict?" |
| 03 | A greedy regex to find the JSON | "Try two objects in one reply." |
| 04 | Writing `request` to the log before the input guard | "What is now in your audit log?" |
| 04 | Returning early without the output guard | "Which way out skips it?" |
| 05 | `break` after the first matching hash | "Does every key take the same time?" |
| 06 | Unknown expectation passes | "Deny by default, even in tests." |
| 07 | Exact-case matching of answer words | "Should 'VPN' and 'vpn' differ?" |
| 08 | Forgetting `_roll()` | "What happens at midnight?" |
| 09 | Escaping by hand instead of `textContent` | "Why write your own escaping at all?" |
| 10 | Checking for `*` anywhere instead of first | "What if a later line re-includes everything?" |

## Answers
- Lab answers: `app/` and `ui/app.js`.
- Quiz answers: at the end of each lesson.
- Any lesson's finished state: `git checkout secure-helpdesk-agent/lesson-0X`.
- Reset a student's lab: `git checkout main -- labs/lab-0X-.../start`.

## Grading (pass or not yet)
| Area | Pass means |
| --- | --- |
| Labs | All 9 lab test sets pass |
| Red team | Their own attack added, and it is stopped |
| Evals | Pass rate at least 90%, with their own cases added |
| Explaining | Can walk a "customer" through the 8 checks of the loop in 5 minutes |
