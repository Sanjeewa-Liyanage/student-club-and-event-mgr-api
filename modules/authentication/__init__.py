"""Authentication module: user identity and JWT token issuance.

Owns the custom `User` model. Business-specific authorisation (roles,
permissions on clubs/events, etc.) belongs to the modules that own those rules.
"""
