def test_insert_user_returns_id(db):
    assert db.insert_user(42, "Alex", "+12025550123", "en") == 1


def test_get_user_id(db):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")

    assert db.get_user_id(42) == (user_id,)
    assert db.get_user_id(404) is None


def test_get_user_contact(db):
    db.insert_user(42, "Alex", "+12025550123", "en")

    assert db.get_user_contact(42) == ("Alex", "+12025550123")
    assert db.get_user_contact(404) is None


def test_insert_and_get_issue(db):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")
    db.insert_issue(user_id, "ABC-1")

    assert db.get_issue("ABC-1") == (42, "new", "en")
    assert db.get_issue("ABC-404") is None


def test_get_issues_hides_completed_by_default(db):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")
    db.insert_issue(user_id, "ABC-1")
    db.insert_issue(user_id, "ABC-2")
    db.update_issue_status("ABC-2", "done")

    assert [issue[0] for issue in db.get_issues(42)] == ["ABC-1"]
    assert {issue[0] for issue in db.get_issues(42, completed=True)} == {"ABC-1", "ABC-2"}
    assert db.get_issues(404) == []


def test_update_issue_status(db):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")
    db.insert_issue(user_id, "ABC-1")

    db.update_issue_status("ABC-1", "in_progress")

    assert db.get_issue("ABC-1") == (42, "in_progress", "en")
