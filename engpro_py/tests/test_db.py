from app.db import to_postgres


def test_placeholders():
    assert to_postgres("SELECT * FROM u WHERE id=? AND r=?", [1, "a"]) == ("SELECT * FROM u WHERE id=%s AND r=%s", [1, "a"])


def test_list_expansion():
    assert to_postgres("SELECT 1 WHERE id IN (?) AND x=?", [[1, 2, 3], 9]) == ("SELECT 1 WHERE id IN (%s,%s,%s) AND x=%s", [1, 2, 3, 9])


def test_percent_escaped():
    assert to_postgres("SELECT 1 WHERE name LIKE '%a%'", []) == ("SELECT 1 WHERE name LIKE '%%a%%'", [])
