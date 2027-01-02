"""Helpers for the tests of pages."""

import os
import re
import shutil
import subprocess
from functools import cache
from pathlib import Path
from unittest import skipUnless

from django.contrib.staticfiles import finders


@cache
def names_in(picture):
    """The parts of a picture file that have a name, such as every icon in icons.svg."""
    return set(re.findall(r' id="([^"]+)"', Path(finders.find(picture)).read_text('utf-8')))


def missing_files(response):
    """The styles, scripts and pictures that a page asks for, but that do not exist in this project."""
    missing = []
    for name in set(re.findall(r'"/static/([^"]+)"', response.content.decode())):
        file, _, part = name.partition('#')
        if not finders.find(file) or (part and part not in names_in(file)):
            missing.append(name)
    return missing


def has_node():
    """True when Node 22.7 or newer is installed. Older versions cannot read these files."""
    if not shutil.which('node'):
        return False
    version = subprocess.run(['node', '--version'], capture_output=True, text=True).stdout
    return tuple(int(part) for part in re.findall(r'\d+', version)[:2]) >= (22, 7)


needs_node = skipUnless(has_node(), 'Node 22.7 or newer is needed for the JavaScript tests.')


def javascript_problems(folder, **environment):
    """Runs every *.test.mjs file in a folder, and returns what Node says when a test fails."""
    files = sorted(str(file) for file in Path(folder).glob('*.test.mjs'))
    if not files:
        return f'There are no JavaScript tests in {folder}.'
    result = subprocess.run(
        ['node', '--test', *files], capture_output=True, text=True, encoding='utf-8', timeout=120,
        env={**os.environ, **environment},
    )
    return result.stdout[-4000:] if result.returncode else ''
