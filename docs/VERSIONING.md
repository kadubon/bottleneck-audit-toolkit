# Versioning

Schema versions

- Event schema: 1.x
- Certificate schema: 1.x
- The verifier accepts 1.*.* and rejects other majors.

Software versions

- The Python package version follows SemVer and is independent from schema versions.
- A verifier update may add fields to certificates without breaking the schema.
