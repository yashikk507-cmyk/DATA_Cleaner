# Security and privacy notes

## Authentication

- Each visitor must create or use an individual Supabase Auth account; the former shared-password gate is removed in this branch.
- Supabase email/password authentication is used with email verification when enabled in the Supabase project.
- The app uses only the Supabase project URL and public anon key. Never put a service-role key in Streamlit secrets or client code.
- Sign-out revokes the Supabase session where possible and clears the Streamlit session state.
- Supabase Auth provides account-level password handling and service-side authentication controls. Configure email verification, strong password policy, and appropriate Auth rate limits in the Supabase dashboard.

## Data isolation and storage

- DataPilot currently processes uploads in the active Streamlit session and does not intentionally save uploaded files or cleaned datasets to persistent application storage.
- Each Streamlit visitor has an independent session state; do not move uploaded data into module-level globals, shared caches, or shared temporary paths.
- This version does not create database tables or a Storage bucket. If persistent history, saved datasets, or file storage is added later, every row and object must be owner-scoped and protected by Supabase Row Level Security (RLS) and private Storage policies. Never rely on a user ID supplied by the browser as authorization.
- Do not upload confidential, personal, financial, medical or regulated data to a public demo.

## Upload and processing controls

- Upload limit is 25 MB; parsed data is limited to 100,000 rows and 200 columns.
- CSV shape, file signatures, JSON nesting/value counts, and XLSX archive paths, member counts, expanded size and compression ratios are validated.
- CSV, XLSX, XLS and JSON parsing uses explicit, non-executable pandas parsing options.
- Spreadsheet formula-like text and headers are neutralised in CSV and Excel exports.
- User-controlled labels are escaped before custom HTML rendering.
- Streamlit CORS and XSRF protections are enabled; websocket compression is disabled.
- Session upload quotas are best-effort and are not global account/IP rate limits.

## Required Streamlit secrets

Add the following in Streamlit Community Cloud → App → Settings → Secrets:

```toml
[supabase]
url = "https://YOUR-PROJECT.supabase.co"
anon_key = "YOUR-SUPABASE-PUBLISHABLE-OR-ANON-KEY"
```

Use the project's public anon/publishable key only. Never add the service-role/secret key. In Supabase Auth settings, enable email sign-up and email confirmation, configure the allowed redirect URL for the deployed Streamlit app, and set the password policy/rate limits.

## Limitations

- No application can be guaranteed unhackable. This branch adds per-user authentication but does not constitute a penetration test or independent security audit.
- Streamlit Community Cloud and Supabase still process operational metadata.
- The app's current file processing is session-scoped and ephemeral; it is not a private persistent file vault.
- Session quotas can be bypassed by opening a new session. Platform-level limits and monitoring are still needed.
- If the app later stores user files or records, deploy RLS and private object-storage policies before enabling that feature.

## Reporting

Do not publish exploitable details in a public issue. Contact the repository owner privately with reproduction steps and impact.
