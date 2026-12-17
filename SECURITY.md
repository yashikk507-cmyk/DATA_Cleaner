# Security notes

## Current protections

- Uploads are limited to 70 MB by both Streamlit configuration and application validation.
- Accepted extensions are CSV, XLSX, XLS and JSON; file content receives additional validation.
- CSV row/column bounds, JSON nesting limits, and XLSX archive size/member/path/compression checks are enforced before parsing.
- Parsed data is bounded to 500,000 rows and 500 columns.
- User-controlled column labels are HTML-escaped before insertion into custom HTML.
- Spreadsheet formula-like text is neutralised in CSV and Excel exports.
- Streamlit CORS and XSRF protections are explicitly enabled.
- CI runs unit tests and a Python dependency vulnerability audit.

## Important deployment limitations

This repository does NOT implement user authentication, account-level authorisation, tenant isolation, per-user quotas, request rate limiting, or a private deployment boundary. A public Streamlit deployment may be reachable by anyone with the app URL. Do not upload confidential, regulated, financial, medical, or otherwise sensitive data unless the deployment owner has separately approved the hosting and privacy controls.

The app processes uploads in the Streamlit server process. The 70 MB upload allowance can still consume substantial memory, especially with Excel and JSON parsing. The post-parse dataframe limits are not a complete defence against memory exhaustion during parsing.

No code change can guarantee that an application is fully secure. Before production use, the deployed service needs an access-control design, infrastructure/resource limits, secret review, dependency monitoring, backup/logging review, and independent security testing.

## Deployment checklist

1. Keep the GitHub repository and deployment secrets private where appropriate. Never commit credentials, API keys, or the Streamlit secrets file.
2. Restrict access using an identity-aware proxy or an authentication layer supported by the hosting platform before accepting private datasets.
3. Configure CPU, memory, concurrency, and request limits at the hosting layer.
4. Review the hosting provider's retention, logging, region, and data-processing terms.
5. Run dependency audits and tests on every change.
6. Rotate any credential that has ever been committed to Git history.
7. Arrange a security review and penetration test before handling sensitive or business-critical data.

## Reporting a vulnerability

Please do not publish exploitable details in a public issue. Contact the repository owner privately with reproduction steps and impact.
