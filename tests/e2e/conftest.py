"""Pytest configuration for the end-to-end test tier."""

# Fixture hidden tests are data for E2E runs, never TraceBench's own tests.
collect_ignore_glob = ["fixtures/*"]