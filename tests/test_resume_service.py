from src.resume_service import onboard_resume


def test_complete_resume_enters_searchable_account_state() -> None:
    account = onboard_resume(
        "tenant-42",
        "Name: Jo Rivera\nEmail: jo@example.com\nSkills: Python, video editing",
    )

    assert account.state == "ready_for_search"
    assert account.fields.skills == ("Python", "video editing")


def test_missing_email_stays_in_review() -> None:
    account = onboard_resume("tenant-43", "Name: Jo Rivera\nSkills: Python")

    assert account.state == "pending_review"

