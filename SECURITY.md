# Security and privacy notes

## Implemented application controls

- Shared-password gate using PBKDF2-HMAC-SHA256; only the salt and hash belong in Streamlit secrets.
- Login state and best-effort upload quotas are kept in Streamlit session state.
- Upload limit is 25 MB; parsed data is limited to 100,000 rows and 200 columns.
- CSV shape, file signatures, JSON nesting/value counts, and XLSX archive paths, member counts, expanded size and compression ratios are validated.
- CSV, XLSX, XLS and JSON parsing uses explicit, non-executable pandas parsing options.
- Spreadsheet formula-like text and headers are neutralised in CSV and Excel exports.
- User-controlled labels are escaped before custom HTML rendering.
- Streamlit CORS and XSRF protections are enabled; websocket compression is disabled.
- Dependencies are pinned and CI runs tests plus a dependency audit.

## Privacy

Uploads are held in application/session memory and processed on Streamlit Cloud servers. DataPilot does not intentionally write uploaded files to persistent app storage. This does not mean the hosting provider cannot process operational metadata or that server memory is a private vault. Do not upload sensitive, confidential, personal, financial, medical or regulated data to a public instance.

## Important limitations

- The password gate is a shared-password layer, not per-user identity or authorization. Anyone who knows the password can access the same app features.
- Session upload quotas are best-effort and can be bypassed by starting a new browser session; they are not global IP/account rate limits.
- The 25 MB upload and dataframe limits reduce risk but do not eliminate parser, CPU or memory exhaustion.
- Authentication does not replace Streamlit Community Cloud's native private-app visibility controls.
- No code can guarantee complete security. A production deployment needs independent review, infrastructure limits, monitoring and penetration testing.

## Recommended deployment

For a named list of viewers, set the app to **Only specific people can view this app** in Streamlit Community Cloud's Sharing settings and invite each viewer by email. Keep the GitHub repository private if source-code confidentiality is required. Community Cloud currently allows one private app per workspace.

## Secret setup

Add this only in Streamlit Community Cloud App settings → Secrets (never commit it to Git):

```toml
[auth]
password_salt = "64-character-hex-salt"
password_hash = "64-character-pbkdf2-sha256-hash"
```

Generate the values locally with Python using a strong password and a random salt. Rotate the hash and salt if the shared password is disclosed.

## Reporting

Do not publish exploitable details in a public issue. Contact the repository owner privately with reproduction steps and impact.
