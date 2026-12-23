"""Supplementary prompt sensitivity check using the same greedy history runner."""
import json
import sys
from unittest.mock import patch

from experiments import history_reference as history


PROMPT = ("Follow the conversation. If the user gives information without asking a question, "
          "acknowledge it with just OK and wait. Do not calculate or give a number until asked. "
          "When asked a question, you may reason briefly. Finish with a line of the form "
          "'Final: X' where X is just the number without units. When the facts are insufficient, "
          "use 'Final: Unknown'.")


def run(schedule):
    with patch.dict(history.PROMPTS, {"wait": PROMPT}):
        return history.run(schedule, "wait")


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin.buffer))))
