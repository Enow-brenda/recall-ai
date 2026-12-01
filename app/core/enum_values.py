import enum


def enumValues(enumClass: type[enum.Enum]) -> list[str]:
    """Store an enum column by its value ("oauth"), not its name ("OAUTH")."""
    return [member.value for member in enumClass]
