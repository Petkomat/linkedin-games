"""What the guest check found for one game. Needs no browser, so the Watcher
(team/watcher.py) can read it without Playwright."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

SENT_AWAY = "sent away from the game's page"
NOT_READ = "the page is the game's, but its board didn't read or solve"


@dataclass(frozen=True)
class Verdict:
    url: str  # the game's page, as the check opened it
    final_url: str  # where the page was when the check ended
    solved: bool  # today's board read and solved

    @property
    def reason(self) -> str | None:
        """Why the check failed, None if it didn't: SENT_AWAY if the page
        ended up anywhere but the game's page or below it, as when LinkedIn
        sends a guest to the games hub, else NOT_READ."""
        if self.solved:
            return None
        return NOT_READ if _on_page(self.final_url, self.url) else SENT_AWAY


def _on_page(url: str, page: str) -> bool:
    """`url` is `page` or a page below it, whatever its query or fragment."""
    there, home = urlsplit(url), urlsplit(page)
    base = home.path.rstrip("/")
    return there.netloc == home.netloc and (there.path.rstrip("/") == base or there.path.startswith(base + "/"))
