# Security and privacy notes

## Implemented application controls

- Best-effort upload quotas are kept in Streamlit session state.
- Upload limit is 25 MB; parsed data is limited to 100,000 rows and 200 columns.
- CSV shape, file signatures, JSON nesting/value counts, and XLSX archive paths, member counts, expanded size and compression ratios are validated.
- CSV, XLSX, XLS and JSON parsing uses explicit, non-executable pandas parsing options.
- Spreadsheet formula-like text and headers are neutralised in CSV and Excel exports.
- User-controlled labels are escaped before custom HTML rendering.
- Streamlit CORS and XSRF protections are enabled; websocket compression is disabled.
- Dependencies are pinned and CI runs tests plus a dependency audit.

## Privacy

Uploads are held in application/session memory and processed on the hosting servers. DataPilot does not intentionally write uploaded files to persistent app storage. This does not mean the hosting provider cannot process operational metadata or that server memory is a private vault. Do not upload sensitive, confidential, personal, financial, medical or regulated data to a public instance.

## Important limitations

- Session upload quotas are best-effort and can be bypassed by starting a new browser session; they are not global IP/account rate limits.
- The 25 MB upload and dataframe limits reduce risk but do not eliminate parser, CPU or memory exhaustion.
- The public app does not provide per-user identity or authorization. Anyone who can access the app can use its features.
- No code can guarantee complete security. A production deployment needs independent review, infrastructure limits, monitoring and penetration testing.

## Reporting

Do not publish exploitable details in a public issue. Contact the repository owner privately with reproduction steps and impact.
