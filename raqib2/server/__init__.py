"""The server of Raqib 2 (ADR-0002). Code here may import its dependencies, each named at one exact version in
pyproject.toml's `server` extra (decision 7); what runs on an endpoint stays standard library only.

store.py is the only module that speaks to a database (decision 1); copy.py is `raqib2 db copy` (decision 4).
"""
