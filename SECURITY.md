# Security Policy

- **Zero Secrets in Git**: Never commit `.env`, API keys, GCP service account JSON files, or browser session cookies.
- **Sanitized Profile Exports**: `export_sanitized_profile_zip()` strips all secret-like keys automatically before writing `profile.zip`.
- **Reporting Vulnerabilities**: Please open a private security advisory on GitHub rather than posting credentials or exploit details in public issues.
