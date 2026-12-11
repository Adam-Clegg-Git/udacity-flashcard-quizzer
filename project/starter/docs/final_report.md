# AI-Assisted Development Project Report

**Student Name:** ac  
**Project Title:** Flashcard Quizzer  
**Date:** 2026-12-11

## Executive Summary

Flashcard Quizzer is a command-line app that quizzes you on flashcards from a
JSON file. It asks cards in order, shuffled, adaptively, or only the ones you missed
before. It remembers your results between sessions.

It was built with Claude Code, one step at a time. i gave it the project brief and a
rules file, and had it work through nine step prompts that it drafted from them. For each
one it wrote the tests and code, then reviewed them and fixed what it found. Claude Code
also drafted this report.

The useful part of the project was not the code that worked first time, but the
faults that passing tests had missed.

## Project Overview

### Problem Statement

New developers have a lot of terms to memorise. Reading a list is passive, and
it spends as long on terms you know as on terms you don't.

### Solution Approach

- **Key decision:** the quiz logic never prints or reads. The screen code is
  separate, so the logic can be tested without a keyboard.
- **Architecture:** six small modules joined by main.py. The README has
  diagrams.
- **Technology:** Python 3.10+ with no runtime dependencies. pytest, black,
  isort, flake8 and mypy check the code.

### Final Features

- [x] Loads both JSON formats, with a clear message for a bad file
- [x] Sequential, random and adaptive modes
- [x] Summary with total questions, accuracy and missed terms
- [x] Green and red feedback, turned off when not on a terminal
- [x] Additional: progress saved between sessions, with a --stats report
- [x] Additional: adaptive mode learns from earlier sessions
- [x] Additional: review mode, with only the cards missed before
- [x] Additional: --allow-typos accepts a small spelling mistake
- [x] Additional: --export saves results as CSV
- [x] Additional: decks checked for harmful hidden characters

## AI Collaboration Experience

### AI Tools Used

- [x] Claude (Claude Code, Opus 5.5)

### Collaboration Workflow

1. **Prompts:** i gave Claude Code the brief and a rules file from my earlier
   projects. It wrote a prompt for each step, all in prompts.md.
2. **Tasks:** AI wrote the prompts, tests, code and documents.
3. **Validation:** tests were written first and seen to fail. Then the code was
   checked with the linters, the review checklist and attempts to break it.
4. **Refining:** each crash got a failing test before its fix.

### Most Valuable AI Interactions

The [AI edit log](ai_edit_log.md) has all 12.

#### Example 1: The deck loader

**Context:** A bad deck must never show a traceback.  
**AI Prompt:** Load both formats and raise one clear error for seven listed
failures.  
**AI Response:** Code that passed all 37 tests first time.  
**Your Changes:** Damaged files still caused three tracebacks, and hidden control
codes in a card reached the terminal. All were fixed.  
**Outcome:** 61 passing tests, and the loader has 100% coverage.

#### Example 2: The quiz engine

**Context:** Three modes that share one job.  
**AI Prompt:** Use Strategy and a Factory. Adaptive mode must always end.  
**AI Response:** Code that passed all 50 new tests first time.  
**Your Changes:** None to the logic. It was accepted after checking that it
cannot loop forever and does not change the caller's deck.  
**Outcome:** The prompt had already settled the hard question, so there was
nothing to guess.

#### Example 3: Spelling mistakes

**Context:** One wrong letter should not fail a long answer.  
**AI Prompt:** Accept one typo, but first find wrong answers the rule would accept.  
**AI Response:** The simple rule accepted 15 of 20 wrong answers, such as asymmetric
key for symmetric key.  
**Your Changes:** That rule was rejected. Short answers, numbers and first letters
must be exact, and it is off by default because the brief asks for a match.  
**Outcome:** The bad rule was never written.

### Challenges with AI Collaboration

- **It handles what the prompt lists.** The loader covered exactly the
  failures it was given. Its tests came from the same list, so they could not
  show what was missing.
- **Its tests need reviewing too.** Two files held invisible characters that nobody
  could have checked, so they were rejected and rewritten.
- **It is strong on structure.** The patterns, types and module layout needed
  almost no changes. The weak spot was the world outside the code: odd files,
  odd consoles and closed pipes.

## Software Engineering Practices

### Code Quality Measures

- [x] black and isort formatting
- [x] flake8 and mypy with no errors
- [x] Type hints on every function
- [x] A docstring on every function and class in the application
- [x] Errors shown as one line, with exit code 1

### Testing Strategy

The project was test-driven. 286 tests give 98% coverage. Unit tests cover each
module, and integration tests run the real program from start to finish. To test
the tests, the code was broken in 381 small ways. They caught 375, and the other 6
are harmless, such as the spacing of the saved file.

### Design Patterns Used

- i chose the **Strategy pattern** for the quiz modes because they are different
  ways of doing one job, choosing the next card. Review mode proved it, since the quiz
  session did not change. The trade off is four classes where a few if statements
  would have worked.
- i chose the **Factory pattern** so only one place turns a mode name into an
  object. The --mode choices come from it too, so they cannot disagree. The trade
  off is one more step to follow when reading the code.

### Code Structure and Organization

| Module | Responsibility |
|---|---|
| main.py | Flags and exit codes |
| models.py | The Flashcard type |
| file_handler.py | Loading and checking decks |
| quiz_engine.py | Modes, scoring, statistics |
| history.py | Saved progress |
| exporter.py | Results as CSV |
| ui.py | Screen and keyboard |

## Technical Challenges and Solutions

### Challenge 1: An adaptive quiz that always ends

**Problem:** If missed cards keep coming back, a user who never gets one right
is stuck.  
**Solution:** A missed card returns after two others, or sooner near the end, and
is asked three times at most.  
**AI Involvement:** The limit was in the prompt, and AI wrote the code.  
**Lessons Learned:** Decide the hard rule before asking for code.

### Challenge 2: Faults the tests could not see

**Problem:** All 200 tests passed, but the real program crashed on five unusual
consoles, such as one that cannot show accented letters.  
**Solution:** Replace what cannot be shown, and handle input or output that is closed.  
**AI Involvement:** AI wrote the faults, then found them by trying to break the program.  
**Lessons Learned:** Tests that replace the screen cannot find faults in the screen.

## Code Quality Analysis

### Metrics

- Lines of code: 976 application, 1,872 tests
- Test coverage: 98%
- Functions and classes: 73 and 16
- Linting: 0 errors

### Self-Assessment

- **Readability:** 4. Short functions and plain names, but quiz_engine.py is long.
- **Maintainability:** 5. A new mode needs one class and one line in the engine.
- **Test Quality:** 4. Strong, but only run on Linux.
- **Documentation:** 4. Complete, but the diagrams are plain text.

## Learning Outcomes

### Technical Skills Developed

The Strategy and Factory patterns, argparse, and mutation testing, which means
breaking the code on purpose to see if the tests notice.

### AI Collaboration Skills

A prompt should say what must never happen as well as what should, i would rely on
AI for structure and first drafts, and check its claims with a tool rather than by
reading its summary.

### Software Engineering Insights

Coverage shows that a line ran, however it does not show that a test would notice
the line being wrong.

## Reflection

### What Worked Well

Writing the tests first worked well, the reasoning being that a test seen to
fail is a test that can fail, and trying to break the real program found faults
that every passing test had missed.

### What Could Be Improved

Next time i would list the hostile inputs in the first prompt instead of finding
them afterwards, and break the code on purpose after every step instead of at the end.

### Future Enhancements

Spaced repetition as a fifth mode, and tests on Windows.

## Conclusion

AI made the first version quick, however the trade off is that quick code with
passing tests looks finished before it is, so the practice to keep is to assume
there is a fault, go looking for it, and write the test before the fix.

## Appendices

### Appendix A: AI Interaction Log

[ai_edit_log.md](ai_edit_log.md), especially entries 1, 5 and 8, and
[prompts.md](prompts.md).

### Appendix B: Code Statistics

[coverage_report.txt](coverage_report.txt) and
[quality_report.txt](quality_report.txt).

### Appendix C: Additional Resources

[design_patterns.md](design_patterns.md) and the
[review checklist](../ai_guidance/code_review_checklist.md).
