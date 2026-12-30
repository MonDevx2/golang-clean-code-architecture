class DomainError(Exception):
    """Base for errors that are safe to show to an API client."""


class InvalidInputError(DomainError):
    pass


class EmailAlreadyUsedError(DomainError):
    def __init__(self) -> None:
        super().__init__("email has been used")


class AuthenticationError(DomainError):
    pass


class NotFoundError(DomainError):
    pass
