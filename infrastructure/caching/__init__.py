"""Cache configuration and utilities.

The default cache is Django's in-process LocMemCache (see `config/settings/base.py`).
A shared cache backend (e.g. Redis) should only be introduced when a concrete
requirement — multi-process rate limiting, shared sessions — justifies it.
"""
