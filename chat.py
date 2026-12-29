"""Run the interactive Corollary session from the repository root."""

from pathlib import Path
import sys


def ordinary(native):
    """Route qualified turns first. Keep older skills available on deferral."""
    from dialogue import Chat

    other = Chat()
    print(other.welcome())
    while True:
        try:
            text = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if text.strip().lower() in {"quit", "exit"}:
            break
        try:
            # A deferral may still retain evidence. As over HTTP, only an
            # explicit reset may discard the preceding conversation.
            reply = native.reply(text)
        except ValueError as exc:
            print(exc)
            continue
        except RuntimeError:
            print("The native session is unavailable. Use reset or restart the chat.")
            continue
        if native.prompt == "legacy":
            other.problems.opening = native.opening
            print(other.reply(text))
        else:
            if native.prompt == "reset":
                other.reply(text)
            else:
                if "expression" in reply["evidence"]:
                    # The historical reader is a frozen experiment. Bridge
                    # turn lifetime and recall without running it on the math.
                    other.identity.reply("")
                    other.rates.interrupt()
                    other.scale.interrupt()
                    other.problems.interrupt()
                    other.recent = (other.recent + [(text.strip(), reply["text"])])[-4:]
                if "scaling" in reply["evidence"]:
                    # Edits such as "make that triple" are still Python's.
                    other.reply(text)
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
