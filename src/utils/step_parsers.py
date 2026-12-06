"""Step parsers that the VS Code Cucumber extension can also read."""
import re

from pytest_bdd import parsers

_STRING = "{string}"


class cucumber_parse(parsers.re):
    """Match a Cucumber Expression whose {string} slots fill named arguments.

    The extension accepts a step whose pattern is a call to anything named
    *parse*, and reads its first argument as a Cucumber Expression. Named regex
    groups like (?P<email>...) are lost on it, and parsers.parse can't reuse
    {string} for two arguments, so this parser turns

        cucumber_parse('email {string} and password {string}', "email", "password")

    into the regex  email "(?P<email>.*)" and password "(?P<password>.*)".
    Quoted values may be empty ("").
    """

    def __init__(self, expression: str, *names: str) -> None:
        parts = expression.split(_STRING)
        if len(parts) - 1 != len(names):
            raise ValueError(
                f"{expression!r} has {len(parts) - 1} {_STRING} slot(s) "
                f"but {len(names)} name(s) were given: {names}"
            )
        pattern = re.escape(parts[0])
        for name, part in zip(names, parts[1:]):
            pattern += f'"(?P<{name}>.*)"' + re.escape(part)
        super().__init__(pattern)
