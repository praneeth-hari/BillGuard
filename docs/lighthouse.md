# BillGuard Frontend Lighthouse Report

Measured on **2026-12-02** with mobile emulation against `vite preview` and a local mock `/bills/1` fixture response.

## Command

```sh
cd frontend && npm run build && npm run lighthouse
```

## Scores

### Upload page (`/`)

| Category | Before | After |
|---|---|---|
| Performance | 100 | 100 |
| Accessibility | 94 | 100 |
| Best Practices | 100 | 100 |
| SEO | 82 | 100 |

### Report page (`/bills/1`)

| Category | Before | After |
|---|---|---|
| Performance | 98 | 99 |
| Accessibility | 100 | 100 |
| Best Practices | 100 | 100 |
| SEO | 82 | 100 |

## Changes Applied

- Dynamic font loading in `src/i18n/index.tsx`: `@fontsource/anek-latin` loads eagerly while `@fontsource/anek-devanagari` and `@fontsource/anek-telugu` load on demand only when Hindi (`hi`) or Telugu (`te`) is active.
- Route-level code splitting of `ComplaintScreen` via `React.lazy`.
- Added `aria-label` attributes to the hidden file/camera `<input>` elements in `src/components/UploadScreen.tsx` (resolved Accessibility `label` audit).
- Added `<meta name="description">`, updated `<meta name="theme-color" content="#2b3a67">`, and added `public/robots.txt` (resolved SEO `meta-description` and `robots-txt` audits).
- Added immutable asset caching and HTML navigation fallback for `/bills/*` in `frontend/nginx.conf` and `frontend/vite.config.ts`.
