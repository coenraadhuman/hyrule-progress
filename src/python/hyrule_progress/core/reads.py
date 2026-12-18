"""Reading the game files once per build."""


class Reads:
    """What a build reads from the game files more than once (the text, the save flags, the placed actors), kept
    for as long as the game files are open: one build."""

    def memo(self, key, read):
        """read() the first time `key` is asked for; the same value after that."""
        kept = self.__dict__.setdefault('_kept', {})
        if key not in kept:
            kept[key] = read()
        return kept[key]
