class ConversationNotFoundError(Exception):
    """Raised when no conversation exists with the given id."""


class NotConversationMemberError(Exception):
    """Raised when the user is neither the founder nor the claimant of the conversation."""


class CannotContactOwnItemError(Exception):
    """Raised when a user tries to start a conversation about their own item."""

class ItemReturnedError(Exception):
    """Raised when a user tries to create a conversation for already returned item"""
    
class MessageTooLongError(Exception):
    """Raised when the typed message is too long"""
