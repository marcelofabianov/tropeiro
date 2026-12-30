"""Talks to a program that takes orders by command line and answers in JSON."""

import json
import os
import subprocess
from collections.abc import Sequence

from tropeiro.infrastructure.terminals import PlaceError

_ANSWER_SECONDS = 15


def ask(command: Sequence[str], timeout: float = _ANSWER_SECONDS, without_env: Sequence[str] = ()) -> dict:
    env = {name: value for name, value in os.environ.items() if name not in without_env}
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            stdin=subprocess.DEVNULL,
            check=True,
        )
        answer = json.loads(result.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise PlaceError(str(error)) from error
    return answer if isinstance(answer, dict) else {}
