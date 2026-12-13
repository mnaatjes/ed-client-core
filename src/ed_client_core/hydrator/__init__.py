"""Public Subpackage Facade for ed_client_core.hydrator."""

from ._journal import hydrate_journal_event as hydrate_journal_event
from ._router import hydrate_frame as hydrate_frame
from ._status import hydrate_status as hydrate_status

__all__ = [
    "hydrate_frame",
    "hydrate_journal_event",
    "hydrate_status",
]
