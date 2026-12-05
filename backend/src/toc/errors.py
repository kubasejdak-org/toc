"""Domain errors. Messages must never contain user content."""


class StoreError(Exception):
    pass


class NotFoundError(StoreError):
    pass


class InvalidFileError(StoreError):
    """A stored file cannot be used. It is reported and left untouched."""


class StaleRevisionError(StoreError):
    def __init__(self, current_revision: str) -> None:
        super().__init__("The object changed since it was read")
        self.current_revision = current_revision
