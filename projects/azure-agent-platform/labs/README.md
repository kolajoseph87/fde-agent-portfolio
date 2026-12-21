# Labs

Each lab folder has:
- `start/` - the file you work on. It has `TODO` markers where you write code.
- `test_lab.py` - tests that check your work.

Run one lab's tests:
```bash
python -m pytest labs/lab-02-names -q
```

Check the finished answers (this is what CI runs):
```bash
LAB_SOLUTION=1 python -m pytest labs -q
```

The answers live in `src/agent_platform/`. All lab data is made up (`examples/`).
