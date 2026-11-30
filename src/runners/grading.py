"""Evaluate a Python function against the published behavior for one activity."""

from copy import deepcopy
import math


def difference(observed, expected, path="return"):
    if type(expected) is float and type(observed) in (float, int):
        equal = math.isclose(observed, expected, rel_tol=1e-9, abs_tol=1e-10)
    elif type(expected) is int and type(observed) in (float, int):
        equal = observed == expected
    elif type(observed) is not type(expected):
        equal = False
    elif isinstance(expected, dict):
        if observed.keys() != expected.keys():
            return path + ".keys()", list(observed), list(expected)
        for key, value in expected.items():
            mismatch = difference(observed[key], value, f"{path}[{key!r}]")
            if mismatch:
                return mismatch
        return None
    elif isinstance(expected, (list, tuple)):
        if len(observed) != len(expected):
            return f"len({path})", len(observed), len(expected)
        for index, (left, right) in enumerate(zip(observed, expected)):
            mismatch = difference(left, right, f"{path}[{index}]")
            if mismatch:
                return mismatch
        return None
    else:
        equal = observed == expected
    return None if equal else (path, observed, expected)


def grade(function, fixtures):
    rows = []
    for fixture in fixtures:
        expected = repr(fixture["expected"])
        try:
            observed = function(*deepcopy(fixture["args"]))
            mismatch = difference(observed, fixture["expected"])
            passed = mismatch is None
            observation = repr(observed)
            if mismatch and mismatch[0] != "return":
                path, actual_part, expected_part = mismatch
                observation = f"{path} = {actual_part!r}"
                expected = f"{path} = {expected_part!r}"
        except Exception as error:
            passed = False
            observation = f"{type(error).__name__}: {error}"
        rows.append({
            "name": fixture["label"], "input": repr(fixture["args"])[:280],
            "expected": expected[:280], "observed": observation[:280],
            "passed": passed, "action": "" if passed else fixture["action"],
        })
    return rows
