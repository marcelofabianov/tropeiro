"""Where an agent opens."""

from enum import StrEnum


class Place(StrEnum):
    """Except for the automatic one, the value is also the name of the program."""

    AUTOMATIC = "automatic"  # the first terminal found
    TILIX = "tilix"
    GHOSTTY = "ghostty"
    PTYXIS = "ptyxis"
    HERDR = "herdr"
    ORCA = "orca-ide"  # "orca" is the screen reader of GNOME

    @property
    def may_be_slow(self) -> bool:
        """It may have to start before it takes the agent."""
        return self in (Place.HERDR, Place.ORCA)
