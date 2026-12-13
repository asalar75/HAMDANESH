"""Shared kernel for cross-module contracts (ports and event schemas; docs/ARCHITECTURE.md §11).

Intentionally empty in Phase 01: the PaymentsPort and booking/payment events are defined in
Phase 05. This package must not depend on models, services or api (enforced by import-linter).
"""
