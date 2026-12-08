from dataclasses import dataclass

from barber.application.dialog.screen import Screen
from barber.domain.booking import Channel


@dataclass(frozen=True, slots=True)
class ChannelProfile:
    """What a messenger can show: the dialog pages long lists to fit its keyboard."""

    channel: Channel
    contact_button: bool
    max_buttons: int = 24
    max_rows: int = 8
    max_width: int = 4
    max_label: int = 64

    def fits(self, screen: Screen) -> bool:
        buttons = screen.buttons
        return (
            len(buttons) <= self.max_buttons
            and len(screen.rows) <= self.max_rows
            and all(len(row) <= self.max_width for row in screen.rows)
            and all(len(b.label) <= self.max_label for b in buttons)
        )


TELEGRAM = ChannelProfile(Channel.TELEGRAM, contact_button=True)
MAX = ChannelProfile(Channel.MAX, contact_button=True)
# VK inline keyboards: at most 10 buttons in 6 rows, 5 per row, labels up to 40 characters.
VK = ChannelProfile(
    Channel.VK, contact_button=False, max_buttons=10, max_rows=6, max_width=5, max_label=40
)
