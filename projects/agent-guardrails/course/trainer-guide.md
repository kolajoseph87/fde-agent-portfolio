# Trainer guide

How to run this course for a team. Students learn on their own; you check progress and answer questions.

## Who it's for
IT and security staff with basic Python. No AI experience needed.

## Suggested schedule (5 weeks, about 2 hours a week)
| Week | Lessons | What students hand in |
| --- | --- | --- |
| 1 | 00, 01, 02 | Lab 02 passing, plus one trick that got past their input guard |
| 2 | 03, 04 | Labs 03 and 04 passing |
| 3 | 05, 06 | Labs 05 and 06 passing, plus one data type they would add to the output guard for your company |
| 4 | 07, 08 | Labs 07 and 08 passing, plus the tampering demo from Lesson 07 |
| 5 | 09 and the capstone | Lab 09 passing, plus the capstone tests |

## How students hand in work
1. Each student forks the repo on GitHub, so they have their own copy.
2. They work in their fork and push when a lab passes.
3. They send you the link. You run `python -m pytest labs/lab-0X-... -q` on their fork, or read the output of their GitHub Actions run.

## Check-in questions for each week
- What did this guardrail stop, and what can still get past it?
- Which other layer catches what this one misses?
- How would you explain this control to a customer's security team in one sentence?

## Common mistakes
| Lesson | Mistake | Hint to give |
| --- | --- | --- |
| 02 | Checking patterns before `normalize()` | "What does the zero-width test send?" |
| 02 | Error message says which pattern matched | "What does that tell an attacker?" |
| 03 | Removing the whole record instead of one field | "Can the agent still help with the ticket?" |
| 04 | `return str(e)` in the error branch | "What might an error message contain?" |
| 05 | Checking the requester after changing the status | "Order matters: check everything first." |
| 07 | Opening the file with `"w"` instead of `"a"` | "What happens to old entries?" |
| 08 | Using `time.time()` | "What if the clock changes?" |
| 09 | Calling the tool before the policy | "Who decides, the model or your code?" |

## Answers
- Lab answers: `src/agent_guardrails/` (and `labs/lab-09-put-it-together/solution/`).
- Quiz answers: at the end of each lesson.
- Any lesson's finished state: `git checkout agent-guardrails/lesson-0X`.
- Reset a student's lab to the start: `git checkout main -- labs/lab-0X-.../start`.

## Grading (pass or not yet)
| Area | Pass means |
| --- | --- |
| Labs | All 9 lab test sets pass |
| Understanding | Can name each layer, what it stops and what it misses |
| Capstone | New tool added with its own passing tests |
| Explaining | Gives the 5-minute demo from Lesson 09 clearly |
