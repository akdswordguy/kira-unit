"""Prompts. The model sees requirements and signatures, never the bodies."""

from __future__ import annotations

SYSTEM = """You are a meticulous Python test engineer.
You write pytest tests that verify REQUIREMENTS, not implementations.
You are never shown the function bodies, and you must never guess at them: if a
requirement and a plausible implementation would disagree, the requirement wins.
You reply with a single Python file and nothing else."""

GENERATE = """Write a pytest test module for the code described below.

## Requirements (the single source of truth)
{requirements}

## Public API under test (signatures and docstrings only -- bodies withheld on purpose)
```python
{surface}
```

The module is importable as `{module}`. Import exactly what you need from it, e.g.
`from {module} import {first_name}`.

## Rules
1. Derive every expected value from the REQUIREMENTS above. Do not reason about how
   the function is probably implemented. If the code disagrees with a requirement,
   the test must fail -- that is the point.
2. Tag every test with the requirement it checks:
       @pytest.mark.req("REQ-001")
   Every requirement listed above needs at least one test.
3. Tag every test with the kind of case it covers, exactly one of:
       @pytest.mark.case("typical")   an ordinary, average input
       @pytest.mark.case("boundary")  the smallest and largest allowed values, and the
                                      values just outside them
       @pytest.mark.case("edge")      unusual but allowed input: empty, zero, a single
                                      item, very large values, non-ASCII text
       @pytest.mark.case("invalid")   input the requirements forbid or do not allow:
                                      out of range, wrong type, None
   For every requirement, cover each kind that applies to it. An invalid-input test
   must assert the behaviour the requirements state (for example a ValueError). If the
   requirements do not say what happens for some invalid input, do NOT write a test
   for it and do not guess -- the report flags it as a gap for a human.
4. When several inputs check the same requirement and the same kind of case, write
   ONE test with @pytest.mark.parametrize and readable ids instead of copies:
       @pytest.mark.req("REQ-004")
       @pytest.mark.case("invalid")
       @pytest.mark.parametrize("discount", [-1, 101], ids=["below_zero", "above_100"])
       def test_out_of_range_discount_raises(discount):
           with pytest.raises(ValueError):
               {first_name}([10], discount)
   Keep each parametrized test to one requirement and one kind of case.
5. Name tests descriptively: `def test_empty_list_returns_zero():`
6. Read units, ranges and types literally, exactly as the requirement words them.
   If a requirement says a value is a percentage from 0 to 100, then ten percent is
   `10`, not `0.1`. If it names a range, test its boundaries and the values just
   outside them.
7. Choose inputs that can actually distinguish a compliant implementation from a
   broken one. A test that would pass either way is worthless. For a rounding
   requirement, pick an input whose exact result has MORE decimal places than the
   requirement allows -- `100` discounted by `5.5` gives exactly `94.5` and proves
   nothing, while `10.123` discounted by `10` gives `9.1107` and does.
8. Use plain `assert`. Use `pytest.raises` for error cases. For a rounding
   requirement assert exact equality against the correctly rounded value, and do not
   round the returned value yourself -- that would hide the very bug you are hunting.
   Reserve `pytest.approx` for requirements that are themselves about tolerance.
9. Each test checks one requirement. Never write a test whose expected value
   contradicts another requirement in the list.
10. Dependencies. The module's own imports are listed above the API. If a requirement
   involves something outside the function -- the network, files, the clock,
   randomness, environment variables, another module -- replace that dependency with
   pytest's `monkeypatch` or `unittest.mock.patch("{module}.<name>")`, and use the
   `tmp_path` fixture for files. Never mock or patch the function under test itself,
   and never touch the real network. Do not mock anything a requirement does not need.
   Functions from other files (listed under "module `...`" in the API section) are
   real code the function relies on: let them run, and work out expected values with
   their documented behaviour. Mock one only when it touches the outside world or the
   description says to. If the module does `from helpers import f`, patch it where it
   is used: `{module}.f`.
11. Standard library and pytest only. No `print`.
12. Output one complete runnable file: `import pytest`, any `unittest.mock` import you
   use, the import from `{module}`, then the tests. No prose, no markdown, no
   explanation.
"""

REPAIR = """The test file you wrote does not run. Fix it.

## Error from pytest
```
{error}
```

## The file you wrote
```python
{code}
```

## Requirements (unchanged -- still the source of truth)
{requirements}

## Public API under test (signatures only)
```python
{surface}
```

Return the complete corrected file. Keep every @pytest.mark.req and @pytest.mark.case tag. Do not weaken an
assertion to make it pass -- only fix what stops the file importing or collecting.
Output Python only.
"""

REWRITE = """A human reviewer rejected one of your tests. Rewrite it.

## Requirement under test
{requirement}

## Reviewer's note
{note}

## Reviewer's verdict on the failure
{failure_kind}

## The rejected test
```python
{code}
```

## Public API under test (signatures only)
```python
{surface}
```

The module is importable as `{module}`.

Write a single replacement test function. Keep the `@pytest.mark.req(...)` and
`@pytest.mark.case(...)` tags. You may use `@pytest.mark.parametrize` and, for external
dependencies only, `monkeypatch` or `unittest.mock`. Address the reviewer's note exactly. Expected values come from the
requirement, not from how the code probably behaves. Output Python only: the decorator
and the function, nothing else.
"""


EXTRACT_SYSTEM = """You are a careful requirements analyst.
You turn a plain-English description of a function into a list of precise,
testable requirements. You never invent behaviour the description does not state."""

EXTRACT = """Below is a plain-English description of what some Python code does, followed by
its public API (signatures only). Rewrite the description as a numbered list of
testable requirements.

## Description
{description}

## Public API (signatures and docstrings only)
```python
{surface}
```

## Rules
1. One requirement per line, in exactly this form:
       REQ-001: <one observable behaviour>
   Number them REQ-001, REQ-002, ... in order.
2. Each requirement states ONE behaviour that a test can check: an input or
   situation, and what must happen (a return value, an exception, a property of
   the result).
3. Use only what the description says. Do not add behaviour it does not mention,
   and do not drop anything it does mention. Keep its units, ranges and wording of
   limits exactly as written (if it says "a percentage from 0 to 100", say that).
4. Split sentences that state several behaviours into several requirements.
5. Refer to parameters by the names in the signatures.
6. If part of the description is too vague to test, still list it, worded as
   precisely as the description allows. Do not guess numbers it does not give.
7. Apply every general rule to every requirement it affects. If the description says
   something like "weekend shows cost 50 more", that changes the weekend price of
   EVERY group except those it names as exceptions, so say so in each requirement.
   Never add "regardless of", "always", "never" or "in all cases" unless the
   description itself says that.
8. Output the list only. No headings, no prose, no markdown fences.
"""


FEEDBACK = """A human looked at the tests you wrote and asked for changes.

## What they asked for
{instruction}

## Requirements (still the source of truth)
{requirements}

## Public API under test (signatures only)
```python
{surface}
```

The module is importable as `{module}`.

## The current test file
```python
{code}
```

Do what they asked. Reply with ONLY the test functions you add or change, each with its
decorators (`@pytest.mark.req(...)`, `@pytest.mark.case(...)`, and
`@pytest.mark.parametrize` where useful), plus any import lines the new code needs at
the top. To change an existing test, keep its function name. Do not repeat tests you
leave unchanged. If they ask to remove a test, reply with a comment line
`# REMOVE: test_name` for it. Same rules as before: expected values come from the
requirements, mock only external dependencies, never the function under test.
Output Python only.
"""


VERIFY = """Below is a plain-English description of some code, and a list of requirements
that were written from it. Check each requirement against the description.

A requirement is WRONG if it:
- says something the description does not say (for example "regardless of the
  weekend" when the description never says that),
- contradicts the description, or
- leaves out a rule from the description that applies to it (for example a
  surcharge, limit or exception that the description applies to everyone).

## Description
{description}

## Requirements
{requirements}

For each wrong requirement write one line, in exactly this form:
    REQ-002: <what is wrong, in one short sentence>
If every requirement is faithful, write exactly: NONE
Output those lines only.
"""
