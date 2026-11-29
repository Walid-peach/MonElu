"""Unit tests for `api.db.fetch_mart_rows` (#723): an absent mart degrades to None."""

from unittest.mock import MagicMock

import psycopg2.errors
import pytest

from api.db import fetch_mart_rows


def _statements(cur) -> list[str]:
    return [c.args[0] for c in cur.execute.call_args_list]


def test_rows_come_back_from_one_statement():
    cur = MagicMock()
    cur.fetchall.return_value = [{"deputy_id": "PA1"}]
    assert fetch_mart_rows(cur, "SELECT mart", {"x": 1}) == [{"deputy_id": "PA1"}]
    assert _statements(cur) == ["SELECT mart"]
    assert cur.execute.call_args.args[1] == {"x": 1}


def test_an_absent_mart_is_none_and_sends_nothing_else():
    cur = MagicMock()
    cur.execute.side_effect = psycopg2.errors.UndefinedTable()
    assert fetch_mart_rows(cur, "SELECT mart") is None
    assert _statements(cur) == ["SELECT mart"]


def test_any_other_error_propagates():
    cur = MagicMock()
    cur.execute.side_effect = psycopg2.errors.QueryCanceled()
    with pytest.raises(psycopg2.errors.QueryCanceled):
        fetch_mart_rows(cur, "SELECT mart")
