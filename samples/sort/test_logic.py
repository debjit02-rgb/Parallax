from logic import rank
def test_case_0():
    assert rank(*[[2, 9, 1]]) == [9, 2, 1]
def test_case_1():
    assert rank(*[[]]) == []
def test_case_2():
    assert rank(*[[1]]) == [1]
