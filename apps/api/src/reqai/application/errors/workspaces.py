class WorkspaceNotFound(Exception):
    """The workspace is absent or is not visible to the current user."""


class WorkspaceForbidden(Exception):
    """The current workspace role cannot perform the operation."""


class MemberUnavailable(Exception):
    """The supplied account cannot be added to this workspace."""


class DuplicateMembership(Exception):
    """The user already belongs to this workspace."""


class MemberNotFound(Exception):
    """The target user is not a member of this workspace."""


class LastOwnerRequired(Exception):
    """A workspace must retain at least one OWNER."""
