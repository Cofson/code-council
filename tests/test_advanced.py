from code_council.advanced import findings, sarif, added_lines

def test_mapping():
    patch = "@@ -10,2 +10,3 @@\n context\n-old\n+new\n+extra"
    assert added_lines(patch) == {11, 12}
    f = {"location":"line 4","issue":"example","severity":"high"}
    report = {"reviews":[{"findings":[f,f,{**f,"location":"line 3"}]}]}
    items = findings(report,"src/a.py",patch)
    assert len(items) == 1
    assert items[0]["line"] == 11
    assert sarif(items)["runs"][0]["results"][0]["level"] == "error"
