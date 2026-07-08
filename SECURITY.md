# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly by emailing the maintainers directly. Do not create a public GitHub issue for security vulnerabilities.

## Security Measures

- All API keys are stored as environment variables, never committed to the repository.
- The frontend uses HTTPS-only connections to the backend.
- CORS is restricted to known origins in production.
