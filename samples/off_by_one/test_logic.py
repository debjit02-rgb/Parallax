from logic import contains
def test_case_0():
    assert contains(*[4, 4]) == False
def test_case_1():
    assert contains(*[2, 4]) == True
def test_case_2():
    assert contains(*[5, 4]) == False
