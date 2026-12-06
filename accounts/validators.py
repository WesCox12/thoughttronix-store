from django.contrib.auth.validators import UnicodeUsernameValidator


class UsernameValidator(UnicodeUsernameValidator):
    """Django's username rule minus ``@``.

    An identifier containing ``@`` is always treated as an email address
    at sign-in, so a username must never contain one.
    """

    regex = r"^[\w.+-]+\Z"
    message = (
        "Enter a valid username. This value may contain only letters, "
        "numbers, and ./+/-/_ characters."
    )
