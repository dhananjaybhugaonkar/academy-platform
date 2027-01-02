"""Links to products in other shops."""

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

AMAZON = re.compile(r'(?:^|\.)amazon\.(?:com|ca|in|co\.uk|de|fr|it|es|nl|se|pl|ae|sa|sg|co\.jp|com\.(?:au|be|br|mx|tr))\Z')


def is_amazon(link):
    return bool(AMAZON.search((urlsplit(link).hostname or '').lower()))


def with_tag(link, tag):
    """Adds the academy's Amazon tracking ID to an Amazon link, so Amazon knows who sent the buyer."""
    if not tag or not is_amazon(link):
        return link
    parts = urlsplit(link)
    query = [(name, value) for name, value in parse_qsl(parts.query, keep_blank_values=True) if name != 'tag']
    return urlunsplit(parts._replace(query=urlencode([*query, ('tag', tag)])))
