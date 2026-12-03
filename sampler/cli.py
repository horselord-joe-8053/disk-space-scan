"""Choose one sample or the period loop."""


def select_mode(argv: list[str]) -> str:
    if argv in ([], ["forever"]):
        return "forever"
    if argv == ["once"]:
        return "once"
    raise SystemExit(2)
