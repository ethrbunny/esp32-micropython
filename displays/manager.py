
_display = None
_available = False


def init(board, i2c):
    global _display, _available

    cfg = board.get("display", {})

    if not cfg.get("enabled", False):
        print("No display configured")
        return False

    try:
        from displays import display

        _display = display
        _display.init(i2c)
        _available = True

        print("Display initialized")
        return True

    except Exception as e:
        print("Display initialization failed:", e)
        _available = False
        return False


def show_status(**kwargs):
    if not _available:
        return

    try:
        _display.show_status(**kwargs)
    except Exception as e:
        print("Display update failed:", e)


def clear():
    if _available:
        _display.clear()


def available():
    return _available
