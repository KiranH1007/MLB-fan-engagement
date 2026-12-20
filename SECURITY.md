# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.x` (`main`) | Yes |
| `< 1.0` | No |

## Reporting a Vulnerability

Please do **not** open public GitHub issues for security vulnerabilities. Report suspected vulnerabilities privately through GitHub Security Advisories on this repository, including reproduction steps and affected component(s).

## Built-In Security Practices

- No secrets or `google-services.json` files committed to source control.
- Recommendation service loads validated JSON artifacts instead of unsafe `pickle` deserialization.
- Containers run as non-root UID `10001` with `readOnlyRootFilesystem: true` and all Linux capabilities dropped.
- Android client disables cleartext HTTP traffic and enforces connect/read timeouts and response-size caps.
