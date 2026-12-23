"""Run the interactive Corollary session from the repository root."""

from pathlib import Path
import sys


def ordinary(native):
    """Route qualified turns first. Keep older skills available on deferral."""
    from dialogue import Chat
    from scripts.ordinary_native import CapacityError

    other = Chat()
    used = False
    print(other.welcome())
    while True:
        try:
            text = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if text.strip().lower() in {"quit", "exit"}:
            break
        try:
            try:
                reply = native.reply(text)
            except CapacityError:
                if used:
                    raise
                # A history of deferrals contains no native calculation.
                # Keep the historical session across unrelated turns.
                native = type(native)("cli")
                reply = native.reply(text)
        except ValueError as exc:
            print(exc)
            continue
        except RuntimeError:
            print("The native session is unavailable. Use reset or restart the chat.")
            continue
        if reply["kind"] == "reset":
            used = False
            other.reply(text)
            print(reply["text"])
        elif reply["kind"] == "defer" and not used:
            print(other.reply(text))
        else:
            # Never submit a speculative premise to a second state writer.
            used = True
            other.basis = ""
            print(reply["text"])


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "experiments"))
    if len(sys.argv) == 1:
        from scripts import ordinary_native
        if ordinary_native.available():
            ordinary(ordinary_native.Session("cli"))
            sys.exit(0)
    from scale_chat import main

    main()
