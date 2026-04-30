from app.data_sources.mock_sqlite import MockSQLiteSource


def test_get_all_accounts_returns_seeded_rows():
    ds = MockSQLiteSource()
    accounts = ds.get_all_accounts()
    assert len(accounts) >= 5
    assert all("Id" in a and "Name" in a for a in accounts)


def test_find_account_by_name_exact():
    ds = MockSQLiteSource()
    a = ds.find_account_by_name("Acme Corp")
    assert a is not None
    assert a["Name"] == "Acme Corp"


def test_find_account_by_name_partial():
    ds = MockSQLiteSource()
    a = ds.find_account_by_name("Acme")
    assert a is not None
    assert "Acme" in a["Name"]


def test_record_exists_for_known_id():
    ds = MockSQLiteSource()
    a = ds.get_all_accounts()[0]
    assert ds.record_exists(a["Id"]) is True


def test_record_exists_false_for_unknown_id():
    ds = MockSQLiteSource()
    assert ds.record_exists("001999999999999") is False
