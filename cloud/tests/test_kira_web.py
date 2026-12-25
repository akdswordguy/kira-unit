"""The browser runtime, checked under ordinary Python.

    pytest cloud/tests
"""

import json
import sys
from pathlib import Path

import pytest

CLOUD = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(CLOUD.parent), str(CLOUD / "web_runtime"), str(CLOUD)]

import build_web  # noqa: E402
import kira_web  # noqa: E402

SAMPLES = {s["id"]: s for s in json.loads(
    (CLOUD / "kira_unit_server/web/app/samples.json").read_text(encoding="utf-8"))}


def call(op, replies=(), **args):
    return json.loads(kira_web.call(json.dumps({"op": op, "args": args, "replies": list(replies)})))


def run_sample(sample_id, **form):
    s = SAMPLES[sample_id]
    return call("run", s["replies"], form={**s["form"], **form}, model="prepared", host="-",
                attempts=3)


def statuses(result):
    return {r["id"]: r["status"] for r in result["view"]["requirements"]}


def test_page_is_asked_for_each_model_reply_in_turn():
    s = SAMPLES["late_fee"]
    args = dict(form=s["form"], model="m", host="h", attempts=3)
    assert "Rewrite the description" in call("run", [], **args)["need"]["user"]
    assert "Check each requirement" in call("run", s["replies"][:1], **args)["need"]["user"]
    prompt = call("run", s["replies"][:2], **args)["need"]["user"]
    assert "Write a pytest test module" in prompt
    assert "days_late * 5" not in prompt  # the model never sees the function body


@pytest.mark.parametrize("sample_id, failing", [
    ("late_fee", ["REQ-002"]), ("order_total", ["REQ-005"]), ("shipping_cost", [])])
def test_samples_find_exactly_the_planted_bug(sample_id, failing):
    result = run_sample(sample_id)
    found = statuses(result)
    assert [r for r, s in found.items() if s == "fail"] == failing
    assert "not covered" not in found.values()
    assert result["view"]["coverage"] > 80


def test_fixing_the_code_clears_the_failure():
    code = SAMPLES["late_fee"]["form"]["code"].replace("days_late * 5", "(days_late - 3) * 5")
    assert set(statuses(run_sample("late_fee", code=code)).values()) == {"pass"}


def test_broken_test_file_goes_back_to_the_model():
    s = SAMPLES["late_fee"]
    broken = s["replies"][:2] + ["def test_x(:\n"]
    args = dict(form=s["form"], model="m", host="h", attempts=3)
    assert "does not run. Fix it" in call("run", broken, **args)["need"]["user"]
    fixed = call("run", broken + s["replies"][2:], **args)
    assert statuses(fixed)["REQ-002"] == "fail"


def test_reviewer_verdicts_reach_the_report_and_the_export():
    state = run_sample("late_fee")["state"]
    names = [t["name"] for t in state["tests"]]
    bug = names.index("test_first_charged_day_costs_five")
    code = state["tests"][bug]["code"]
    out = call("decide", state=state, index=bug, decision="keep", code=code, kind="code bug",
               note="Charges the free days too.")
    assert "Charges the free days too." in out["files"]["report"]
    assert "def test_first_charged_day_costs_five" in out["files"]["tests"]
    assert "def test_two_days_late_is_free" not in out["files"]["tests"]


def test_edited_test_is_run_again():
    state = run_sample("shipping_cost")["state"]
    code = state["tests"][0]["code"].replace("== 50", "== 51")
    out = call("decide", state=state, index=0, decision="keep", code=code, kind="", note="")
    assert out["state"]["tests"][0]["decision"] == "edit"
    assert statuses(out)["REQ-001"] == "fail"


def test_requested_change_adds_a_test():
    state = run_sample("shipping_cost")["state"]
    args = dict(state=state, text="test exactly 3 kg", model="m", host="h")
    assert "test exactly 3 kg" in call("change", **args)["need"]["user"]
    reply = ('@pytest.mark.req("REQ-002")\n@pytest.mark.case("typical")\n'
             "def test_three_kg():\n    assert shipping_cost(3) == 80\n")
    out = call("change", [reply], **args)
    assert out["view"]["tests"][-1]["name"] == "test_three_kg"
    assert out["view"]["tests"][-1]["outcome"] == "passed"


def test_edited_requirement_list_is_used_as_written():
    s = SAMPLES["shipping_cost"]
    out = call("run", s["replies"][2:], form=s["form"], model="m", host="h", attempts=3,
               requirements="REQ-001: Up to 1 kg costs 50.")
    assert out["view"]["counts"]["total"] == 1


def test_helper_files_can_be_imported():
    form = dict(code="from rates import RATE\n\ndef price(n):\n    return n * RATE\n",
                filename="price.py", func="price", behaviour="Multiplies n by 7.",
                helpers=[{"name": "rates.py", "text": "RATE = 7\n"}])
    tests = ('import pytest\nfrom price import price\n\n@pytest.mark.req("REQ-001")\n'
             '@pytest.mark.case("typical")\ndef test_price():\n    assert price(2) == 14\n')
    out = call("run", ["REQ-001: price returns n times 7.", "NONE", tests], form=form,
               model="m", host="h", attempts=1)
    assert statuses(out) == {"REQ-001": "pass"}


def test_code_that_does_not_parse_is_reported():
    assert "does not parse" in run_sample("late_fee", code="def f(:")["error"]


def test_packed_copy_is_up_to_date():
    assert build_web.OUT.read_bytes() == build_web.build()
