# Authentication

## API keys

Create an API key in the dashboard under Settings > Keys. Send it in the `Authorization: Bearer <key>` header.

## Rotating keys

Rotate keys every 90 days. Old keys keep working for 24 hours after rotation so deploys do not break.

## OAuth

Use OAuth for user-facing apps. Refresh tokens expire after 30 days of inactivity.
