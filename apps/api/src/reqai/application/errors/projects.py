class ProjectNotFound(Exception):
    """The project does not exist or is outside the actor's workspace."""


class ProjectConflict(Exception):
    """The project's revision is stale."""


class RequirementNotFound(Exception):
    """The requirement does not exist or is outside the actor's workspace."""


class VersionConflict(Exception):
    """The requirement's base version or revision is stale."""

