# Versioning

Schema versions

- Event schema: 1.x
- Certificate schema: 1.x
- The verifier accepts 1.*.* and rejects other majors.

Forward compatibility

- Top-level certificate fields are fixed; new additions should go under `extensions`.
- The schema allows `extensions` to carry forward-compatible data without breaking validation.

Software versions

- The Python package version follows SemVer and is independent from schema versions.
- A verifier update may add fields to `extensions` without breaking the schema.
