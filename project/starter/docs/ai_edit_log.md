# AI Edit Log

## How i worked with AI

i used Claude Code (Claude Opus 5.5) in the terminal. i gave it the project brief
and a rules file from my earlier projects, which says to write each test first and
see it fail. i had it build the project one step at a time, from nine step prompts that
it drafted, which are in [`prompts.md`](prompts.md). For each step it wrote the tests,
then the code, then reviewed both and tried to break them. Claude Code drafted this log
from what happened.

The starter code had no logic, so all the code here is AI-generated and all of it
is tested.

Entries name their git commits, so each change can be checked with
`git show <commit>`.

| # | Interaction | Decision |
|---|---|---|
| 1 | Deck loader | **Modified:** three crashes and two other faults |
| 2 | Quiz engine | **Accepted** the code, **rejected** how some tests were written |
| 3 | Saved progress | **Accepted**, and one line was removed later |
| 4 | Command line | **Modified:** a test that mypy rejected |
| 5 | Trying to break the program | **Modified:** five faults |
| 6 | A deck of server acronyms | **Accepted** after review |
| 7 | Review mode | **Modified:** handles an empty quiz |
| 8 | Spelling mistakes | **Rejected** the simple rule |
| 9 | Exporting results | **Accepted** after review |
| 10 | Refactoring | **Accepted** after review |
| 11 | Testing the tests | **Modified:** three gaps, two checks removed |
| 12 | Checklist review | **Accepted**, with one limit noted |
| 13 | Final review | **Modified:** three faults, two ideas left out |

---

## 2026-12-11 - 1. Deck loader

**Context:** The app must load two JSON formats and never show a traceback.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 1 in [`prompts.md`](prompts.md), in short: "Raise one
exception type, `FlashcardLoadError`, with a message a user can act on, for: a missing
file, a directory, an unreadable file, malformed JSON (give the line and column), the
wrong top-level type, an empty deck, and a card that is not an object or whose `front`
or `back` is missing, not text, or blank".

**AI Response:** A loader split into small functions. It passed all 37 tests first
time (`aec90d0` tests, `e3ffc8e` code).

**Changes Made:** Feeding it damaged and hostile files found these (`069532b` tests,
`49761cc` fix):

| Deck file | Before | Now |
|---|---|---|
| Not text | `UnicodeDecodeError` traceback | One clear line |
| 200,000 brackets inside each other | `RecursionError` traceback | One clear line |
| A 5,000-digit number | `ValueError` traceback | One clear line |
| Saved by a Windows editor that marks the start | Refused | Accepted |
| Hidden characters that control the terminal or disguise text | Accepted | Refused |

**Reasoning:** The first three break the brief's "not a stack trace" rule. The hidden
characters are refused, the reasoning being that a deck from someone else could clear
the screen. However the trade off is that a deck using them harmlessly is refused too,
so a test checks that right-to-left languages still load.

**Outcome:** 61 tests pass on Python 3.10 and 3.14.

**Lessons Learned:** The prompt listed the failures to handle, and the code handled
exactly those. The tests came from the same list, so they could not show what it had
left out.

**Better prompt:** Add "and for any other file, however damaged: never a traceback.
First list the ways a file could be bad that this prompt does not mention."

---

## 2026-12-11 - 2. Quiz engine

**Context:** The core of the project: three modes using the Strategy pattern.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 2 in [`prompts.md`](prompts.md). The key part is "Adaptive
starts with the cards missed most in earlier sessions, then brings a card back a few
cards after it is missed, until it is answered correctly or has been asked three times,
so a session always ends. [...] No `print` or `input` in this file."

**AI Response:** A `QuizMode` base class, three modes, a factory and a `QuizSession`
(`9af1c5b` tests, `24dbdc5` code). All 111 tests passed first time.

**Changes Made:** None to the code. Two test files were **rejected** as written: one
held invisible characters, and the other held letters that look the same but are not, so
nobody could have reviewed them. Both now use visible codes such as `\u202e`
(`ec185c5`).

**Reasoning:** The code was accepted, the reasoning being that each review question had
a good answer. However the trade off is three classes where a few if statements would
have worked.

- *Can it loop forever?* No. A test gets every answer wrong, and each card is asked
  three times.
- *Does it change the caller's deck?* No. A test checks this for every mode.
- *Is the pattern forced?* No. The modes are different ways of doing one job.

**Outcome:** 111 tests pass.

**Lessons Learned:** The prompt settled when adaptive mode stops, which was the hard
question. That left nothing to guess.

---

## 2026-12-11 - 3. Saved progress

**Context:** Adaptive mode should know which cards were missed last time.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 3 in [`prompts.md`](prompts.md). The key parts are "`save(path)`
must never leave a half-written file behind" and "Two decks must not mix, even if they
hold the same card."

**AI Response:** A `ProgressHistory` class that writes a new file and then renames it
over the old one (`73a1856` tests, `a7620d3` code).

**Changes Made:** None at this step. One line that had no effect was removed in entry 11.

**Reasoning:** The rename was kept, the reasoning being that a crash part-way through
leaves the old file untouched. Two tests make the save fail, at different points, to
prove it. However the trade off is more code than writing the file directly.

**Outcome:** 144 tests pass.

**Lessons Learned:** "Never leave a half-written file" is a useful thing to ask for,
because it can be tested.

---

## 2026-12-11 - 4. Command line

**Context:** Flags, screen output and tests of whole sessions.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 4 in [`prompts.md`](prompts.md). The key part is 'Typing
"exit", Ctrl+C or Ctrl+D ends the quiz and still shows the summary. Any bad file prints
one line to stderr and exits with code 1, never a traceback.'

**AI Response:** `ui.py` and `main.py` (`7e97151` tests, `139db11` code). All 200 tests
passed first time.

**Changes Made:** mypy rejected a helper in the integration tests, which mixed text and
paths in one list. It was corrected before the code was committed.

**Reasoning:** The helper was changed rather than the check turned off, the reasoning
being that the brief asks for type safety. However the trade off is slightly longer code
in a test.

**Outcome:** 200 tests pass, and mypy passes in strict mode.

**Lessons Learned:** Tests need the linters as much as the code does.

---

## 2026-12-11 - 5. Trying to break the program

**Context:** All 200 tests passed. Would the real program survive an unusual console?

**AI Tool Used:** Claude Code

**Prompt/Request:** From the brief: the app "should crash gracefully with a helpful
error message, not a stack trace". Claude Code ran the program and tried to make it
show one.

**AI Response:** Ctrl+C and "exit" worked. Five other cases did not.

**Changes Made** (`3d41ae3` tests, `023a013` fix):

| Case | Before | Now |
|---|---|---|
| A letter the console cannot show | `UnicodeEncodeError` traceback | Shown as a question mark |
| Typing something that is not text | `UnicodeDecodeError` traceback | A wrong answer |
| The input is closed | `RuntimeError` traceback | The quiz ends |
| The output is closed | `AttributeError` traceback | The quiz runs unseen |
| The output goes to a full disk | Python's own error, exit code 120 | One line, exit code 1 |

**Reasoning:** Letters are replaced, the reasoning being that some Windows consoles
cannot show every letter. However the trade off is that the user sees a question mark.

**Outcome:** 206 tests pass.

**Lessons Learned:** Tests that replace the keyboard and screen cannot find faults in
the keyboard and screen. Some tests must run the real program.

**Better prompt:** Step 4 said "any bad file [...] never a traceback". It should have
said that nothing the user, the file or the console does may cause one.

---

## 2026-12-11 - 6. A deck of server acronyms

**Context:** The brief is about learning server acronyms, and the sample decks have few.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 5 in [`prompts.md`](prompts.md). The key part is "Leave out any
acronym with more than one accepted meaning or spelling, because the app would mark a
right answer wrong."

**AI Response:** 15 cards (`fe2e6eb` tests, `4841673` deck).

**Changes Made:** None.

**Reasoning:** It was accepted after checking each card, the reasoning being that no
linter checks facts. A test also checks that each answer spells out its letters. However
the trade off is that useful acronyms with two meanings, such as RAID, are not there.

**Outcome:** 210 tests pass.

**Lessons Learned:** Tests can check that a deck loads, but not that its answers are
true. A person has to check those.

---

## 2026-12-11 - 7. Review mode

**Context:** A quiz of only the cards missed before. It also tests the claim that a new
mode is one class and one line.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 6 in [`prompts.md`](prompts.md). The key parts are "say if
anything else has to change" and "Decide what happens when there is nothing to review: it
must not look like an error or show an empty summary."

**AI Response:** A `ReviewMode` class and one line in the factory (`f6d62f5` tests,
`95180fa` code).

**Changes Made:** Two things outside the class were needed, because this is the first
mode that can have no cards: a count of the cards left, and a message for when there are
none.

**Reasoning:** The message was chosen over asking the whole deck, the reasoning being
that a user who picks review should not get something else. However the trade off is that
`main.py` now checks for an empty quiz.

**Outcome:** 224 tests pass. The claim held for the quiz logic: `QuizSession` did not
change.

**Lessons Learned:** A pattern makes a change small, not free. Adding a fourth mode was
the only real test of it.

---

## 2026-12-11 - 8. Spelling mistakes

**Context:** One wrong letter in a long answer should not count as not knowing it.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 7 in [`prompts.md`](prompts.md). The key part is "Before writing
code, find wrong answers that the rule would accept by accident, and tighten it."

**AI Response:** The simple rule, one letter wrong, was tried on 19 pairs of different
answers. It accepted 14, including:

| Right answer | Wrong answer it accepted | What stops it now |
|---|---|---|
| def | de | Answers under eight characters must be exact |
| symmetric key | asymmetric key | Every word must start with the right letter |
| port 443 | port 4443 | Numbers must be exact |

**Changes Made:**

- **Rejected the simple rule** and added the three limits (`7fc713b` tests, `e76db57`
  code).
- **Rejected it as the default.** The brief compares the answer to the back of the card,
  so it needs `--allow-typos`.

**Reasoning:** The app shows the exact answer when it accepts a typo, the reasoning being
that some wrong answers still get through, such as compliment for complement. However the
trade off is a longer message.

**Outcome:** 255 tests pass.

**Lessons Learned:** Looking for what a rule gets wrong before writing it takes a few
minutes and changes the rule.

---

## 2026-12-11 - 9. Exporting results

**Context:** Results as a spreadsheet, such as for a team lead.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 8 in [`prompts.md`](prompts.md). The key parts are that a card
starting with `=` "must not run as a formula", "Never overwrite a file that already
exists", and "Check the path before the quiz starts".

**AI Response:** A new module and an `--export` flag (`2ab3e19` tests, `73f64e2` code).

**Changes Made:** None. Running it with awkward paths, such as a folder, a link to
itself and a 300-letter name, gave one clear line each time.

**Reasoning:** The check uses `lstat()`, the reasoning being that `exists()` hides some
errors and which ones depends on the Python version. The same file for `--export` and
`--history` is refused too, because saving progress would create the file first. However
the trade off is more rules for mistakes that few people will make.

**Outcome:** 279 tests pass on Python 3.10 and 3.14.

**Lessons Learned:** A danger named in the prompt can be turned straight into a test.

---

## 2026-12-11 - 10. Refactoring the progress report

**Context:** `progress_report` in `ui.py` did four jobs.

**AI Tool Used:** Claude Code

**Prompt/Request:** Step 9 in [`prompts.md`](prompts.md): "Split it into smaller
functions without changing any test or any output."

**AI Response:** Two new methods, one for the totals and one for the hardest cards
(`660ac7d`).

**Changes Made:** None. It was accepted as written.

**Reasoning:** It was safe to accept, the reasoning being that the tests compare the
whole screen and none of them changed. However the trade off is following two more methods
when reading it.

**Outcome:** The same 279 tests pass.

**Lessons Learned:** Tests that pin exact output are what make a refactor quick.

---

## 2026-12-11 - 11. Testing the tests

**Context:** Coverage was high. Would the tests notice a bug?

**AI Tool Used:** Claude Code

**Prompt/Request:** From my rules file: "delete or weaken each guard on purpose and
confirm a test fails".

**AI Response:** A script that broke a copy of the code in 384 small ways, one at a time.
The tests noticed 369.

**Changes Made:**

- **Added tests** for three gaps (`79c4c8f`): a short exact answer with `--allow-typos`,
  an answer with two letters missing, and an export path that runs through a file.
- **Removed two checks** that nothing depended on (`9307cd9`). Deleting them changed no
  result, because a later line already did the job.

**Reasoning:** The six breaks that still go unnoticed were accepted, the reasoning being
that none changes how the quiz works. They are things like the spacing of the saved file.
However the trade off is trusting that judgement instead of a test.

**Outcome:** 286 tests pass, and 375 of 381 breaks are noticed.

**Lessons Learned:** An unnoticed break can mean a missing test or a line that is not
needed. Both are worth finding.

---

## 2026-12-11 - 12. Checklist review

**Context:** The rubric asks for all AI code to be reviewed with the checklist.

**AI Tool Used:** Claude Code

**Prompt/Request:** From the rubric: "Review all AI-generated code using the provided
checklist".

**AI Response:** It went through
[`code_review_checklist.md`](../ai_guidance/code_review_checklist.md):

| Checklist section | Result |
|---|---|
| Correctness | Faults found and fixed in entries 1 and 5 |
| Code quality | Every function has a docstring and type hints. black, isort, flake8 and mypy pass. |
| Security | Hidden characters refused, cards cannot run as formulas, no file is overwritten. `bandit` gives one low-severity note, that `random` is not for secrets. It only shuffles cards. |
| Performance | Each card is handled at most three times. Nothing to change. |
| Error handling | No bare `except`. A bad file gives one line and exit code 1. |
| Integration | Standard library only, so no invented packages |
| Tests | 286 tests, 98% coverage, checked in entry 11 |
| Maintainability | Quiz logic has no input or output, so the screen can change separately |

**Changes Made:** None.

**Reasoning:** One limit was accepted: if the output fails part-way through a quiz, that
quiz's progress is not saved. The reasoning being that the user can no longer see the
questions. However the trade off is losing a few answers.

**Outcome:** The checklist is complete.

**Lessons Learned:** Most of the checklist had been covered by then, because each step
was reviewed before the next one started.

---

## 2026-12-11 - 13. Final review

**Context:** i read through `quiz_engine.py`, with Claude Code explaining each part,
and tried adaptive mode for myself.

**AI Tool Used:** Claude Code

**Prompt/Request:** "look for issues and improve now as final prompt, then audit once
more rubrick is satisfied" (see [`prompts.md`](prompts.md)).

**AI Response:** Three faults, and two ideas that were left out.

**Changes Made:**

| Fault | Before | Now |
|---|---|---|
| A deck listing a card twice | Asked it four times, and mixed its saved progress | Refused when loading (`e69ea2a` tests, `954fb85` fix) |
| The output breaks while the summary is printed | The quiz's progress was lost, the limit from entry 12 | Progress is saved before the summary (same commits) |
| That fix moved the export before the summary too | A failed export hid the summary | The summary is shown, then the error (`aa7c9c8` test, `17fa289` fix) |

**Reasoning:** Two ideas were left out. All four modes have the same `next_card`, and
it was kept in each, the reasoning being that the brief asks for an abstract `QuizMode`
and this is the method a spaced repetition mode would change. "Secure Shell." with a
full stop is still wrong by default, because `--allow-typos` already accepts it. However
the trade off is four copies of one short method.

**Outcome:** 291 tests pass on Python 3.10 and 3.14, with 99% coverage. 392 of 398 small
breaks are noticed, and the 6 left are the same harmless ones as in entry 11.

**Lessons Learned:** The third fault came from fixing the second. Every fix needs the
same tests as new code.

---

## Summary statistics

- **Total AI interactions logged:** 13
- **Lines of AI-generated code used:** 1,000 application, 1,917 test
- **Lines changed after the first version of each module:** 230 added, 25 removed
- **Most helpful interaction:** 5, because it found faults that all the passing tests
  had missed
- **Most challenging interaction:** 8, because the simple rule was the wrong one
- **Biggest lesson:** passing tests show the code does what the prompt said, not that the
  prompt said enough
