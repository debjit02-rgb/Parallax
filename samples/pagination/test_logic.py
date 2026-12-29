from logic import page
def test_case_0():
    assert page(*[[1, 2, 3], 1, 2]) == [1, 2]
def test_case_1():
    assert page(*[[], 1, 2]) == []
def test_case_2():
    assert page(*[[1], 5, 3]) == []
