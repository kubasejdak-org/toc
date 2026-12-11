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


class PromotionIncompleteError(StoreError):
    """Some promotion targets could not be saved. The capture is kept and the promotion can be retried."""

    def __init__(self, current_revision: str) -> None:
        super().__init__("Not everything could be saved; the capture is kept, retry the promotion")
        self.current_revision = current_revision


class PromotionMismatchError(StoreError):
    pass
