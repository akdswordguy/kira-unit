# KIRA.UNIT — local unit testing agent

Reads a Python file and a document that says, in plain English, what the code should
do. A **local** Ollama model turns the description into numbered requirements, writes
pytest tests **from those requirements**, runs them, maps each result back to a
requirement, and hands the lot to you in a review app before anything is exported.

Everything runs on this machine. No paid APIs, no API keys, no telemetry.

There is also a [web version](https://kiratest.serverpod.space/), which runs the same agent inside the browser: see
[cloud/README.md](cloud/README.md).

## Why the tests are written from the requirements

The model is never shown the function bodies. It sees only signatures and docstrings,
extracted with `ast`:

```python
def order_total(prices, discount=0):
    ...
```

That is the whole point. A model that reads the implementation writes tests that agree
with the implementation, bugs included, and every test passes while nothing is verified.
Withholding the body means the expected values can only come from the requirements, so
when the code and the requirements disagree, a test fails and you find out.

## Setup (Windows)

### 1. Install Ollama and pull the model

Download Ollama from <https://ollama.com/download/windows> and install it. Then, in
PowerShell:

```powershell
ollama pull qwen2.5-coder:7b
```

Ollama runs as a background service on `http://localhost:11434`. Check it:

```powershell
curl http://localhost:11434/api/tags
```

If nothing answers, start it with `ollama serve`.

### 2. Create the virtual environment and install dependencies

From the project folder:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell refuses to run the activation script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

## Running it

### The app (easiest)

```powershell
python -m agent ui
```

Opens <http://127.0.0.1:7860> in your browser, bound to this machine only, with Gradio
analytics switched off. One page, top to bottom:

1. **Your code.** Paste it, or upload a `.py` file. If it imports functions from other
   files, open *Does it use functions from other files?* and add those files, or give
   the folder they live in. Files next to your code are found automatically.
2. **What it should do.** Pick the function, then describe its inputs, its output, what
   it should do, and any special cases or errors, in plain English. You can also load a
   description file.
3. **Tests and results.** Press **Generate and run tests**. You get requirements met,
   failing and not covered at a glance, then three tabs: *Tests* (click one to see its
   code and pytest output; keep, edit or reject it), *Requirements* (with typical /
   boundary / edge / invalid coverage) and *Report* (export and download).
4. **Ask for changes.** Type what you want, for example "add a test for a discount of
   exactly 50" or "remove test_single_price". The model edits the tests and they are
   re-run straight away.

*Open a past run* at the top brings back an earlier run, with its code and description.

### Functions from other files

The model sees the signatures and docstrings of the functions your code imports from
other local files (never their bodies), and works out expected values from what they
are documented to do. It lets them run for real, and mocks one only if it touches the
outside world (network, files, clock, randomness) or your description says to. From the
command line, pass the folder with `--import-path`:

```powershell
python -m agent run app\checkout.py checkout.md --import-path lib
```

### From the command line

#### Generate and run tests

```powershell
python -m agent run examples\order.py examples\order_plain.md
```

`order_plain.md` is ordinary prose describing the function. The model first turns it
into numbered requirements, prints them, and saves them as
`.agent_work\order\requirements_extracted.md` and `reports\order\requirements_extracted.md`:

```
[2/5] Reading requirements from order_plain.md
      plain-English description; qwen2.5-coder:7b extracted 5 requirements:
        REQ-001: If `prices` is empty, `order_total` returns 0.
        REQ-002: The total is the sum of `prices`.
        ...
```

Read that list before trusting the results: every pass and fail is measured against
it. If the model got one wrong, edit `requirements_extracted.md` and pass it to `run`
instead of the prose. It is in requirement-line form, so it is used exactly as written.

The same run with a requirement-line document (`examples\order.md`) skips the
extraction step:

```powershell
python -m agent run examples\order.py examples\order.md
```

```
[1/5] Reading the public API of order.py (signatures only)
      exposed: order_total
[2/5] Reading requirements from order.md
      5 requirements: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005
[3/5] Asking qwen2.5-coder:7b for tests
      8 tests written in 1 attempt(s)
[4/5] Running pytest with coverage
[5/5] Mapping results to requirements

Requirement status
---------------------------------------------------------
  REQ-001      pass          test_empty_list_returns_zero
  REQ-002      pass          test_single_price, test_multiple_prices
  REQ-003      pass          test_discount_applied, test_discount_applied_with_two_prices
  REQ-004      pass          test_discount_below_zero_raises_value_error, ...
  REQ-005      pass          test_result_rounded_to_two_decimal_places
---------------------------------------------------------
  tests: 8 passed, 0 failed/error, 8 total
  coverage: 100.0%
```

#### Review the tests (optional)

`run` already writes `reports\<name>\report.md`. The review step is for when you want a
person to check each test before it goes into the final test file.

```powershell
python -m agent review
```

Opens the same app on the Review tab for the most recent run; use `--name order` to pick
another.

For each test you get its code, the requirement it claims to check, and its result:

- **keep** -- the test is good as written.
- **edit** -- change the code in the editor, then save. Your version is what gets
  exported and re-run.
- **reject** -- drop it, with a note saying why.

For each failing test, say *why* it failed:

- **code bug** -- the test is right, the code is wrong. This is a finding. The
  requirement stays marked `fail` in the report and the failure is written up under
  *Confirmed bugs*, even if you reject the test itself.
- **wrong test** -- the model misread the requirement.
- **unclear requirement** -- the requirement does not say enough to settle it. These
  are collected in the report so you can go and fix the document.

Buttons:

| Button | What it does |
|---|---|
| Save and next | Saves your verdict and any edit (changed code is always kept as an edit), then moves to the next unreviewed test |
| Rewrite with the model | Sends the test, the requirement and your note back to the model for a fresh attempt |
| Re-run tests | Re-runs everything still in play, with your edits, and remaps the requirements |
| Write final test file + report (Report tab) | Writes `tests_final.py` and `report.md` |

A rejection plus a specific note is what makes the rewrite work. "Wrong" gets you
another wrong test; *"10.123 with a 10 percent discount is 9.1107, which rounds to 9.11,
not 9.12"* gets you a correct one.

### Output

```
reports\<name>\tests_final.py   approved tests only, with their @pytest.mark.req tags
reports\<name>\report.md        per-requirement status, coverage, confirmed bugs,
                                unclear requirements, every decision you made
reports\<name>\conftest.py      registers the req marker and the import path
reports\<name>\requirements_extracted.md   only for plain-English docs: the list
                                the model extracted, in requirement-line form
```

The exported tests are self-contained -- the generated `conftest.py` puts the module
under test on `sys.path` and registers the marker, so they run from anywhere:

```powershell
pytest reports\order\tests_final.py
```

```
........                                                                 [100%]
8 passed in 0.04s
```

### Other commands

```powershell
python -m agent list                      # stored runs and how far review got
python -m agent run src\thing.py reqs.md --model deepseek-coder-v2:16b
python -m agent run src\thing.py notes.md --doc-format prose  # always extract from prose
python -m agent run src\thing.py reqs.md --host http://localhost:11434 --attempts 5
python -m agent review --name order --port 7870 --no-browser
```

The model is configurable with `--model`, or the `AGENT_MODEL` environment variable;
the host with `--host` or `OLLAMA_HOST`.

## The requirements document

Write it in plain English, the way you would explain the function to a colleague.
`examples\order_plain.md`:

```markdown
`order_total` works out how much a customer pays for an order.

It takes a list of item prices and adds them up. If the list is empty, the
order costs nothing, so it returns 0.

You can also give it a discount. The discount is a percentage between 0 and 100,
so 10 means ten percent off, and it is taken off the total. A discount below 0 or
above 100 makes no sense, and the function raises a ValueError for it.

The amount it returns is money, so it is always rounded to 2 decimal places.
```

Be concrete about anything a test has to check: values, ranges, units, errors. The
model is told not to invent behaviour the description does not mention, so anything
you leave out goes untested.

### Requirement lines (optional)

If you already have numbered requirements, use them directly. One per line, the ID is
`LETTERS-DIGITS`; markdown bullets and bold are tolerated.

```markdown
REQ-001: An empty list returns 0.
REQ-002: The total is the sum of all prices.
REQ-003: A discount is a percentage from 0 to 100 and is applied to the total.
REQ-004: A discount below 0 or above 100 raises ValueError.
REQ-005: The result is rounded to 2 decimal places.
```

A document with at least one such line is read as requirement lines; anything else
is treated as plain English. To force one or the other, pass
`--doc-format prose` or `--doc-format lines`.

Either way, write requirements so a violation is observable. "The result is rounded to 2 decimal places"
can be tested; "the function should be efficient" cannot, and will come back as an
unclear requirement.

## What kinds of case it tests

Every test is tagged with the requirement it checks and the kind of input it tries:

| Kind | Meaning | Example for `order_total` |
|---|---|---|
| typical | an ordinary, average input | `[10, 20]` totals 30 |
| boundary | the smallest and largest allowed values, and just outside them | discount 0 and 100 work; -1 and 101 do not |
| edge | unusual but allowed input | an empty list, a single item |
| invalid | input the requirements forbid | discount 150 raises `ValueError` |

The model is told to cover each kind that applies to each requirement. The report and
the Results tab show a requirement-by-kind table, and list the kinds with no test. A
missing *invalid* case usually means the description never says what should happen
with bad input; the model is told not to guess, so add that to the description if it
matters.

Several inputs of the same kind become one `@pytest.mark.parametrize` test with readable
ids. It shows as one test in the app, with a count like `1/2 cases`, and the failure
output names the case that failed.

**Mocking.** The model sees the module's `import` lines (never its function bodies), so
when a requirement involves the clock, randomness, files, the network, environment
variables or another module, it replaces that dependency with `monkeypatch` or
`unittest.mock.patch("<module>.<name>")`, and uses `tmp_path` for files. It never mocks
the function under test.

## Does it actually catch bugs?

`examples\order_buggy.py` is `order.py` with the rounding removed, which breaks REQ-005
and nothing else. Same requirements document, same prompt:

```powershell
python -m agent run examples\order_buggy.py examples\order.md
```

```
REQ-001      pass
REQ-002      pass
REQ-003      pass
REQ-004      pass
REQ-005      fail          test_result_rounded_to_two_decimal_places
```

```
assert order_total([10.123], 10) == 9.11
E       assert 9.1107 == 9.11
```

The same prompt against the correct `order.py` passes all five. The bug is caught, and
the correct code is not falsely accused.

## How it works

| Stage | Module | What happens |
|---|---|---|
| 1 | `signatures.py` | `ast` walk that keeps signatures and docstrings, drops bodies |
| 2 | `requirements_doc.py` | Plain English: the model extracts numbered requirements. `REQ-nnn: text` lines: parsed as written |
| 3 | `generator.py` | Prompts the model; if the file will not import, feeds the error back, up to 3 times |
| 4 | `runner.py` | Runs pytest + pytest-cov in a subprocess; a generated `conftest.py` records each test's outcome and `req` tags as JSONL |
| 5 | `state.py` | Maps results onto requirements: pass, fail, not covered |
| 6 | `review.py` | Gradio review app on 127.0.0.1 |
| 7 | `reporting.py` | Writes `tests_final.py` and `report.md` |

Working files for a run live in `.agent_work\<name>\`: the generated tests, the
conftest, `results.jsonl`, `coverage.json` and `state.json`. `state.json` is the run,
so review picks up exactly where you left it.

### Windows specifics

- Every `read_text` and `write_text` goes through `agent/io_utils.py`, which passes
  `encoding="utf-8"`. Windows defaults to cp1252, which mangles anything the model
  emits outside Latin-1.
- Subprocesses inherit `PYTHONIOENCODING=utf-8` and `PYTHONUTF8=1` from
  `config.utf8_env()`, and pytest output is decoded as UTF-8 with `errors="replace"`.
- Gradio binds to `127.0.0.1` with `share=False`. It is a local review tool and is
  never reachable from the network.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Cannot reach Ollama at http://localhost:11434` | Start it: `ollama serve` |
| `Model 'qwen2.5-coder:7b' is not pulled` | `ollama pull qwen2.5-coder:7b` |
| Test file still will not import after 3 attempts | Look at `.agent_work\<name>\generated_tests.py`; raise `--attempts`, or try a larger model |
| Extracted requirements are wrong or invented | Make the description more concrete, or edit `requirements_extracted.md` and run with that |
| Tests are shallow or miss requirements | Sharpen the requirement wording, or use a larger model |
| `OSError: Cannot find empty port` | `python -m agent review --port 7870` |
| Coverage shows `not measured` | The source file must be importable as a top-level module from its own directory |

## License

MIT. See [LICENSE](LICENSE).
