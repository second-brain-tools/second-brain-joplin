"""Typed errors raised by the Joplin client.

Each error carries a human-readable message that the MCP tool layer passes
straight into ``fastmcp.exceptions.ToolError`` so the AI client sees an
actionable explanation.
"""

from second_brain_core.errors import FilterError, SemanticUnavailableError

__all__ = [
    "JoplinAPIError",
    "JoplinAuthError",
    "JoplinConnectionError",
    "JoplinError",
    "JoplinNotDecryptedError",
    "JoplinNotFoundError",
    "JoplinUnavailableError",
    "NotebookFilterError",
    "NotebooksNotDecryptedError",
    "SemanticUnavailableError",
]


class JoplinError(Exception):
    """Base class for all Joplin client failures."""


class JoplinConnectionError(JoplinError):
    """Joplin's Web Clipper service could not be reached, or didn't answer.

    ``maybe_sent`` is False when the request provably never left (the connection
    was refused or never opened), and True when it may have reached Joplin and
    only the answer is missing. For a read the difference doesn't matter. For a
    write it is the difference between "nothing happened" and "can't tell".
    """

    def __init__(self, message: str, *, maybe_sent: bool = True) -> None:
        super().__init__(message)
        self.maybe_sent = maybe_sent


class JoplinUnavailableError(JoplinConnectionError):
    """Joplin accepts connections and doesn't answer: a request timed out.

    Also raised, without sending anything, for the requests that come while the
    client holds off after such a timeout (joplin_client.py), so each doesn't
    wait out the timeout again. The message is the same in both cases.
    """


class JoplinAuthError(JoplinError):
    """Joplin rejected the request — missing or invalid API token."""


NOT_FOUND_MESSAGE = "The requested Joplin resource was not found."


class JoplinNotFoundError(JoplinError):
    """The requested resource (e.g. a note ID) does not exist.

    Also raised for a note the notebook filter hides. Both cases carry the same
    message, so an answer never tells a caller that a hidden note exists.
    """

    def __init__(self, message: str = NOT_FOUND_MESSAGE) -> None:
        super().__init__(message)


NOT_DECRYPTED_MESSAGE = (
    "This note exists, but the server's Joplin hasn't decrypted it yet, so it can't be read "
    "or changed. It isn't empty. It will read normally once Joplin on the server's machine "
    "has the encryption password and has decrypted it."
)


class JoplinNotDecryptedError(JoplinError):
    """The note was synced in encrypted, and this Joplin hasn't decrypted it.

    Joplin's API gives such a note an empty title and text (or, when it already held
    the note, the old title), which would pass for a note somebody emptied.
    """

    def __init__(self, message: str = NOT_DECRYPTED_MESSAGE) -> None:
        super().__init__(message)


class JoplinAPIError(JoplinError):
    """Joplin returned an unexpected error response."""


NOTEBOOK_FILTER_MESSAGE = (
    "The server's notebook settings (SBJ_NOTEBOOKS, SBJ_EXCLUDE_NOTEBOOKS, "
    "SBJ_WRITE_NOTEBOOKS, SBJ_EDIT_NOTEBOOKS) don't match Joplin's notebooks, so this "
    "is refused until they are fixed. On the server's machine, `second-brain-joplin notebooks` "
    "shows what is wrong."
)


class NotebookFilterError(FilterError):
    """A notebook setting names something Joplin's notebooks don't match.

    The tools it governs refuse while this holds: a filter that can't be resolved
    must not fall back to showing everything, nor a write list to allowing every
    notebook. ``str()`` is the same fixed sentence every time and is safe to hand
    to a remote client. ``detail`` says which variable and entry is wrong; an
    entry can be the title of a notebook the operator wants hidden, so the detail
    is for the operator only (the log, the command line).

    Deliberately not a :class:`JoplinError`: it is a configuration problem, not a
    Joplin API failure.
    """

    MESSAGE = NOTEBOOK_FILTER_MESSAGE
    WHAT = "notebook filter"


class NotebooksNotDecryptedError(NotebookFilterError):
    """A notebook setting names a title, and some notebooks have no readable title yet.

    The setting may well be right: Joplin has synced notebooks it hasn't decrypted, and
    the one named may be among them. Refused all the same, since nobody can say, but
    the message doesn't send the operator looking for a mistake in the settings.
    """

    MESSAGE = (
        "The server's Joplin hasn't decrypted all its notebooks yet, so the server's notebook "
        "settings can't be matched to them, and this is refused until it has. Joplin on the "
        "server's machine may need its encryption password. Settings that name notebooks by "
        "id don't depend on this."
    )


# SemanticUnavailableError comes from second-brain-core, which builds the search
# engine: search by meaning can't run (the extra is missing, or the index can't be
# used). Deliberately not a JoplinError: it is a local problem, not a Joplin failure.
