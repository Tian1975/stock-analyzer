import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import alerts  # noqa: E402


class Response:
    def __init__(self, data=None):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


@pytest.fixture
def patched(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "x")
    monkeypatch.setenv("GITHUB_REPOSITORY", "u/r")
    closed = []
    monkeypatch.setattr(alerts.requests, "patch",
                        lambda url, **kw: closed.append((url.rsplit("/", 1)[-1], kw["json"])) or Response())
    return closed


def test_tanca_els_anteriors_i_no_el_nou(monkeypatch, patched):
    seen = {}

    def get(url, **kw):
        seen.update(kw["params"])
        return Response([{"number": 148}, {"number": 147}, {"number": 140, "pull_request": {}}])

    monkeypatch.setattr(alerts.requests, "get", get)
    alerts.close_previous_issues("https://github.com/u/r/issues/148")
    assert patched == [("147", {"state": "closed"})]
    assert seen["labels"] == "alerta-automatica" and seen["creator"] == "github-actions[bot]"


def test_un_error_de_github_no_atura_el_job(monkeypatch, patched):
    def get(url, **kw):
        raise requests.ConnectionError("sense xarxa")

    monkeypatch.setattr(alerts.requests, "get", get)
    alerts.close_previous_issues("https://github.com/u/r/issues/148")
    assert patched == []
