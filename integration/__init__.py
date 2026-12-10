"""Adapters for external systems (email, file storage, third-party APIs).

Business modules depend on these adapters, never on vendor SDKs directly.
This package must not import from `modules`.
"""
