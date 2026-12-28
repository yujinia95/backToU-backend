class ItemNotFoundError(Exception):
    """Raised when an item with the given item_id does not exist."""

class EmptyUpdateError(Exception):
    """Raised when an update request contains no fields to update."""


class UserNotFoundError(Exception):
    """Raised when the user_id referenced by an item does not exist."""

class InvalidUpdateError(Exception):
    """Raised when a NOT NULL field is explicitly set to null in a PATCH request."""
    
class NotItemOwnerError(Exception):
    """Raised when the user is not the owner of the item."""


class PhotoNotFoundError(Exception):
    """Raised when an item has no photo."""


class InvalidPhotoError(Exception):
    """Raised when uploaded data is not an acceptable image."""


class PhotoTooLargeError(Exception):
    """Raised when an uploaded photo exceeds the size limit."""


class ReturnedItemLockedError(Exception):
    """Raised when a user tries to change or delete an item that was already returned."""
