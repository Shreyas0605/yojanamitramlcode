"""
Test harness for the ymcore eligibility engine.

* A fresh, isolated SQLite database per test session (the real instance DB is never touched).
* The Flask app is imported once with that database.
* The LLM is replaced by a scripted fake (`FAKE_LLM`), so tests are deterministic and offline.
"""
import json
import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

_TMP = tempfile.mkdtemp(prefix="ym_tests_")
_DB = os.path.join(_TMP, "test.db").replace("\\", "/")
os.environ["DATABASE_URL"] = "sqlite:///" + _DB
os.environ["YM_WARM_INDEX"] = "0"
os.environ["YM_LLM_DISABLED"] = "0"
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("NVIDIA_API_KEY", None)
os.environ["YM_EXTRACTION_WORKERS"] = "1"
os.environ["YM_DISABLE_QUEUE"] = "1"   # no background extraction threads racing the scripted LLM


class FakeLLM:
    """Scripted LLM: handlers per purpose; records every call."""

    def __init__(self):
        self.handlers = {}
        self.calls = []
        self.fail = set()

    def __call__(self, system, prompt, purpose):
        self.calls.append((purpose, prompt))
        if purpose in self.fail:
            return "this is not json"
        h = self.handlers.get(purpose)
        if h is None:
            return json.dumps({"results": [], "verdicts": []})
        out = h(prompt)
        return out if isinstance(out, str) else json.dumps(out)

    def reset(self):
        self.handlers.clear()
        self.calls.clear()
        self.fail.clear()

    def count(self, purpose):
        return sum(1 for p, _ in self.calls if p == purpose)


FAKE_LLM = FakeLLM()


@pytest.fixture(scope="session")
def flask_app():
    os.chdir(ROOT)
    import app as pkg  # noqa: the package re-executes app.py with our DATABASE_URL
    from ymcore import llm
    llm.set_test_responder(FAKE_LLM)
    pkg.app.config["TESTING"] = True
    yield pkg.app
    llm.set_test_responder(None)


@pytest.fixture()
def ctx(flask_app):
    with flask_app.app_context():
        yield flask_app


@pytest.fixture(autouse=True)
def _reset_fake():
    FAKE_LLM.reset()
    yield
    FAKE_LLM.reset()


@pytest.fixture()
def fake_llm():
    return FAKE_LLM
