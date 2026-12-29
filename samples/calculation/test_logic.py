from logic import total
def test_case_0():
    assert total(*[50, 4, 10]) == 180
def test_case_1():
    assert total(*[10, 2, 0]) == 20
def test_case_2():
    assert total(*[100, 1, 20]) == 80
