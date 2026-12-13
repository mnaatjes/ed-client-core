# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initialized `ed-client-core` repository with standard `.gitignore`, `README.md`, and Unified Process `architecture/` governance scaffold.
- Authored Inception RFC `architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md` documenting Flat Modular Library + Top-Level Facade best practices, Core Ingestion Package architecture, and governing Python PEPs.
- Expanded RFC-0001 (Section 2.3) with Python Package/Module/Subpackage terminology, Module-to-Subpackage promotion invariants, Package-by-Feature rules, and a `hydrator/` subpackage directory topology example.
- Added 6 non-business-logic Flat Modular Core Architecture risks (`RISK-06`–`RISK-11`) to `architecture/risk/risk-list.md`.
- Authored 3 non-business-logic architectural RUP Use-Case Specifications (`UC-01`, `UC-02`, `UC-03`) under `architecture/use-cases/` covering Top-Level Facade consumption, Module-to-Subpackage promotion, and PEP 544 Protocol test injection.
- Initialized Barry Boehm Master Risk Register in `architecture/risk/risk-list.md`.
