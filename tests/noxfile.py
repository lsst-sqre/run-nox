"""Fixture project for the test of this action.

``.github/workflows/test.yaml`` copies this file to the workspace root and
runs the action there with ``nox-sessions: "hello posargs"`` and
``nox-posargs: "-k 'first and second' --literal=$HOME"``.
"""

import nox

# The words the action must pass to nox for that nox-posargs input: quoting
# groups words as in a shell, and nothing is expanded.
EXPECTED_POSARGS = ["-k", "first and second", "--literal=$HOME"]


@nox.session
def hello(session):
    """Run a command in a nox-managed virtual environment."""
    session.run("python", "-c", "print('hello from nox')")


@nox.session
def posargs(session):
    """Check the positional arguments that reached nox."""
    if list(session.posargs) != EXPECTED_POSARGS:
        session.error(
            "posargs are {!r}, expected {!r}".format(
                list(session.posargs), EXPECTED_POSARGS
            )
        )
