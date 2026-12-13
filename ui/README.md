# YojanaMitra UI

The browser UI for YojanaMitra: plain HTML, CSS and JavaScript. It talks JSON to the Flask API in the [yojanamitra_api](https://github.com/Shreyas0605/yojanamitra_api) repository (checked out next to this one as `ym_api/yojanamitra_ym` for local development) and is served by any static file host.

## Run locally

```sh
python ../ym_api/yojanamitra_ym/app.py     # API on http://localhost:5000
npx serve . -l 8080                         # UI on http://localhost:8080
```

When the UI is served from localhost it calls `http://localhost:5000` by default. To point it elsewhere, open a page with `?api=https://api.example.com` (remembered in `localStorage`), or set `window.YM_API` / the `ym-api-base` meta tag. [`js/api-base.js`](js/api-base.js) does the rewriting and must load first on every page. API 403s asking for the development-access code send the visitor to `dev-access.html`.

Each page is a standalone entry point: `desktop_home.html`, `mobile_home.html`, `dashboard.html`, `all_schemes.html`, `vault.html`, `profile_setup.html`, `local_admin.html`, `admin.html`, `auth.html`.

## Folders

| Folder | Contents |
| --- | --- |
| `css/`, `js/` | Shared styles and browser scripts |
| `img/` | Images and the intro logo |
| `assets/` | The legacy React landing-page project (`yojanamitra-react/`, `src/`, `build/`) |
| `desktop_app/` | Electron Portal Helper widget (standalone; `npm start`) |
| `cypress/` | Browser end-to-end tests against a running API (`YM_API_URL`, default `http://localhost:5000`) |
| `videos/` | Overview MP4s for `desktop_home.html`; published by the static host, not committed |

Backend tests live with the API: `cd ../ym_api/yojanamitra_ym && python -m pytest -q tests`.
