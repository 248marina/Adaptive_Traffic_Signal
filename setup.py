import pathlib

from setuptools import setup


CWD = pathlib.Path(__file__).absolute().parent

# Every file this build reads is read as UTF-8 on purpose. open() and Path.read_text() without an
# encoding use the platform default, which is cp1252 on Windows, and that raises
# UnicodeDecodeError as soon as a README contains a single character outside it.
ENCODING = "utf-8"


def read_text(path):
    with open(CWD / path, encoding=ENCODING) as handle:
        return handle.read()


def get_version():
    """Gets the mo-gymnasium version."""
    content = read_text(pathlib.Path("sumo_rl") / "__init__.py")
    for line in content.splitlines():
        if line.startswith("__version__"):
            return line.strip().split()[-1].strip().strip('"')
    raise RuntimeError("bad version data in __init__.py")


setup(
    name="sumo-rl",
    version=get_version(),
    long_description=read_text("README.md"),
    long_description_content_type="text/markdown",
)