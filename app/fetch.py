"""Shared helper for calling the outside stats services."""

import requests

TIMEOUT = 20


class SourceError(Exception):
    """A stats service could not be reached or sent something unexpected."""


def get_json(url, params=None):
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        raise SourceError(f"Request failed: {error}") from error
