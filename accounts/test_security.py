"""Account Security Center, Phase 1: email on the account.

Requirements: ``prd/account-security.md``; sequence: ``plans/account-security.md``.
"""

from http import HTTPStatus

import pytest
from django.db import IntegrityError, connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse

from accounts.models import User

SIGNUP_PASSWORD = "neural-implant-9000"


def signup(client, **overrides):
    data = {
        "username": "fresh-thinker",
        "email": "fresh@example.com",
        "password1": SIGNUP_PASSWORD,
        "password2": SIGNUP_PASSWORD,
        **overrides,
    }
    return client.post(reverse("accounts:signup"), data)


def main_content(response) -> str:
    """The page's ``<main>``, without the navbar's sign-out form."""
    page = response.content.decode()
    return page[page.index("<main") : page.index("</main>")]


# --- The model ---------------------------------------------------------------


def test_blank_email_is_stored_as_null(db):
    user = User.objects.create_user(username="no-email", password="x", email="")

    user.refresh_from_db()
    assert user.email is None
    assert user.pending_email is None
    assert not user.email_verified
    assert not user.email_claim_cleared


def test_many_unverified_accounts_may_claim_one_address(db):
    User.objects.create_user(username="first", email="shared@example.com")
    User.objects.create_user(username="second", email="SHARED@example.com")
    User.objects.create_user(
        username="third", email="shared@example.com", email_verified=True
    )

    assert User.objects.filter(email__iexact="shared@example.com").count() == 3


def test_database_rejects_two_verified_accounts_with_one_address(db):
    User.objects.create_user(
        username="first", email="jane@example.com", email_verified=True
    )

    with pytest.raises(IntegrityError):
        User.objects.create_user(
            username="second", email="Jane@Example.com", email_verified=True
        )


def test_database_rejects_a_verified_flag_without_an_email(db):
    with pytest.raises(IntegrityError):
        User.objects.create_user(username="ghost", email_verified=True)


def test_with_verified_email_ignores_case_and_unverified_claims(db):
    owner = User.objects.create_user(
        username="owner", email="jane@example.com", email_verified=True
    )
    User.objects.create_user(username="claimant", email="jane@example.com")

    assert list(User.objects.with_verified_email("JANE@example.com")) == [owner]
    assert not User.objects.with_verified_email("nobody@example.com").exists()


# --- Signup ------------------------------------------------------------------


def test_signup_stores_an_unverified_email(client, db):
    signup(client)

    user = User.objects.get(username="fresh-thinker")
    assert user.email == "fresh@example.com"
    assert not user.email_verified


def test_signup_without_an_email_shows_a_field_error(client, db):
    response = signup(client, email="")

    assert response.status_code == HTTPStatus.OK
    assert response.context["form"].errors["email"]
    assert not User.objects.filter(username="fresh-thinker").exists()


def test_signup_with_an_email_verified_elsewhere_is_refused(client, db):
    User.objects.create_user(
        username="owner", email="fresh@example.com", email_verified=True
    )

    response = signup(client, email="FRESH@example.com")

    assert response.status_code == HTTPStatus.OK
    assert response.context["form"].errors["email"] == [
        "This email address is already verified on another account. "
        "If it's yours, sign in instead."
    ]
    assert not User.objects.filter(username="fresh-thinker").exists()


def test_signup_with_an_email_only_claimed_by_unverified_accounts_succeeds(client, db):
    User.objects.create_user(username="squatter", email="fresh@example.com")

    response = signup(client)

    assert response.status_code == HTTPStatus.FOUND
    assert User.objects.filter(email="fresh@example.com").count() == 2


def test_signup_rejects_a_username_containing_at(client, db):
    response = signup(client, username="jane@example.com")

    assert response.status_code == HTTPStatus.OK
    assert response.context["form"].errors["username"]
    assert not User.objects.filter(username="jane@example.com").exists()


def test_existing_customer_still_signs_in_with_username(client, customer):
    response = client.post(
        reverse("accounts:login"),
        {"username": "customer", "password": "customer123"},
    )

    assert response.status_code == HTTPStatus.FOUND
    assert int(client.session["_auth_user_id"]) == customer.pk


# --- The admin ---------------------------------------------------------------


def admin_change_data(user, **overrides):
    """A complete POST for the admin's user change form."""
    data = {
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email or "",
        "pending_email": user.pending_email or "",
        "job_title": user.job_title or "",
        "is_active": "on",
        "date_joined_0": user.date_joined.strftime("%Y-%m-%d"),
        "date_joined_1": user.date_joined.strftime("%H:%M:%S"),
    }
    if user.email_verified:
        data["email_verified"] = "on"
    data.update(overrides)
    return {key: value for key, value in data.items() if value is not None}


def change_url(user):
    return reverse("admin:accounts_user_change", args=[user.pk])


def test_staff_can_fix_and_verify_a_customers_email(admin_client, customer):
    response = admin_client.post(
        change_url(customer),
        admin_change_data(
            customer,
            email="casey@example.com",
            email_verified="on",
            pending_email="casey.new@example.com",
        ),
    )

    assert response.status_code == HTTPStatus.FOUND
    customer.refresh_from_db()
    assert customer.email == "casey@example.com"
    assert customer.email_verified
    assert customer.pending_email == "casey.new@example.com"


def test_admin_refuses_to_verify_an_address_verified_elsewhere(admin_client, customer):
    User.objects.create_user(
        username="owner", email="casey@example.com", email_verified=True
    )

    response = admin_client.post(
        change_url(customer),
        admin_change_data(customer, email="Casey@Example.com", email_verified="on"),
    )

    assert response.status_code == HTTPStatus.OK
    assert "already verified on another account" in response.content.decode()
    customer.refresh_from_db()
    assert customer.email is None
    assert not customer.email_verified


def test_admin_rejects_a_username_containing_at(admin_client, customer):
    response = admin_client.post(
        change_url(customer), admin_change_data(customer, username="casey@home")
    )

    assert response.status_code == HTTPStatus.OK
    assert response.context["adminform"].form.errors["username"]
    customer.refresh_from_db()
    assert customer.username == "customer"


def test_admin_add_form_rejects_a_username_containing_at(admin_client, db):
    response = admin_client.post(
        reverse("admin:accounts_user_add"),
        {
            "username": "new@hire",
            "usable_password": "true",
            "password1": SIGNUP_PASSWORD,
            "password2": SIGNUP_PASSWORD,
        },
    )

    assert response.status_code == HTTPStatus.OK
    assert response.context["adminform"].form.errors["username"]
    assert not User.objects.filter(username="new@hire").exists()


# --- The Security Center -------------------------------------------------------


def test_security_center_requires_login(client, db):
    url = reverse("accounts:security")

    response = client.get(url)

    assert response.status_code == HTTPStatus.FOUND
    assert response["Location"] == f"{reverse('accounts:login')}?next={url}"


def test_security_center_with_no_email_reminds_to_add_one(client, customer):
    client.force_login(customer)

    content = main_content(client.get(reverse("accounts:security")))

    assert "No email address on file." in content
    assert "Please add an email address." in content
    assert "Please verify this address." not in content


def test_security_center_with_unverified_email_reminds_to_verify(client, customer):
    customer.email = "casey@example.com"
    customer.save()
    client.force_login(customer)

    content = main_content(client.get(reverse("accounts:security")))

    assert "casey@example.com" in content
    assert "Unverified" in content
    assert "Please verify this address." in content
    assert "Please add an email address." not in content


def test_security_center_with_verified_email_shows_no_reminder(client, customer):
    customer.email = "casey@example.com"
    customer.email_verified = True
    customer.save()
    client.force_login(customer)

    content = main_content(client.get(reverse("accounts:security")))

    assert "casey@example.com" in content
    assert "Verified" in content
    assert "Unverified" not in content
    assert "Please verify this address." not in content
    assert "Please add an email address." not in content


@pytest.mark.parametrize(
    ("email", "verified"),
    [(None, False), ("casey@example.com", False), ("casey@example.com", True)],
)
def test_security_center_has_no_controls_yet(client, customer, email, verified):
    # No dead UI: resend arrives in Phase 2, change-email in Phase 8.
    customer.email, customer.email_verified = email, verified
    customer.save()
    client.force_login(customer)

    content = main_content(client.get(reverse("accounts:security")))

    assert "<form" not in content
    assert "<button" not in content


def test_navbar_links_to_security_center_beside_addresses(client, customer):
    client.force_login(customer)

    page = client.get(reverse("products:catalog")).content.decode()

    addresses = page.index(f'href="{reverse("accounts:addresses")}"')
    security = page.index(f'href="{reverse("accounts:security")}"')
    assert 0 < security - addresses < 200


def test_navbar_hides_security_center_from_visitors(client, db):
    page = client.get(reverse("products:catalog")).content.decode()

    assert reverse("accounts:security") not in page


# --- The migration -----------------------------------------------------------

BEFORE = [("accounts", "0002_address")]
AFTER = [("accounts", "0003_email_verification_fields")]


@pytest.fixture
def migrate_to(transactional_db):
    """Migrate ``accounts`` to a target; returns that state's ``apps``.

    Teardown migrates forward again so the rest of the suite sees the
    current schema.
    """
    executor = MigrationExecutor(connection)

    def migrate(target):
        executor.loader.build_graph()
        executor.migrate(target)
        return executor.loader.project_state(target).apps

    yield migrate
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


def test_migration_keeps_emails_unverified_and_nulls_blanks(migrate_to):
    old_apps = migrate_to(BEFORE)
    OldUser = old_apps.get_model("accounts", "User")
    OldUser.objects.create(username="blank", email="")
    OldUser.objects.create(username="kept", email="Kept@Example.com")
    # Duplicates in different capitalization: competing unverified claims.
    OldUser.objects.create(username="dupe-a", email="dupe@example.com")
    OldUser.objects.create(username="dupe-b", email="DUPE@example.com")

    new_apps = migrate_to(AFTER)

    NewUser = new_apps.get_model("accounts", "User")
    emails = dict(NewUser.objects.values_list("username", "email"))
    assert emails == {
        "blank": None,
        "kept": "Kept@Example.com",
        "dupe-a": "dupe@example.com",
        "dupe-b": "DUPE@example.com",
    }
    assert not NewUser.objects.filter(email_verified=True).exists()
    assert not NewUser.objects.filter(email_claim_cleared=True).exists()
    assert not NewUser.objects.exclude(pending_email=None).exists()


def test_migration_stops_on_usernames_containing_at(migrate_to):
    old_apps = migrate_to(BEFORE)
    OldUser = old_apps.get_model("accounts", "User")
    OldUser.objects.create(username="zed@home", email="")
    OldUser.objects.create(username="amy@work", email="")
    OldUser.objects.create(username="fine", email="")

    with pytest.raises(RuntimeError) as stopped:
        migrate_to(AFTER)

    message = str(stopped.value)
    assert "amy@work, zed@home" in message
    assert "fine" not in message
    # Nothing changed: blanks are still blank, and the migration is unapplied.
    assert set(OldUser.objects.values_list("email", flat=True)) == {""}
    executor = MigrationExecutor(connection)
    assert AFTER[0] not in executor.loader.applied_migrations

    # Resolve by hand, as staff would, so teardown can migrate forward.
    OldUser.objects.filter(username__contains="@").delete()
