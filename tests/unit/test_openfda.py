from app.services.openfda import _safe_list, _extract_first_result


def test_safe_list_with_none():
    assert _safe_list(None) == []


def test_safe_list_with_string():
    assert _safe_list("abc") == ["abc"]


def test_safe_list_with_list():
    assert _safe_list(["a", "b"]) == ["a", "b"]


def test_extract_first_result_success():
    payload = {"results": [{"id": 1}, {"id": 2}]}
    assert _extract_first_result(payload) == {"id": 1}


def test_extract_first_result_empty():
    payload = {"results": []}
    assert _extract_first_result(payload) is None