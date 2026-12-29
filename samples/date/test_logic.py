from logic import leap
def test_case_0():
    assert leap(*[1900]) == False
def test_case_1():
    assert leap(*[2004]) == True
def test_case_2():
    assert leap(*[2011]) == False
