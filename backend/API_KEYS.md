# Updating AI API keys

For local development, edit `api_keys.env` in the project root:

```dotenv
NVIDIA_API_KEY=your_nvidia_key
GEMINI_API_KEY=your_gemini_key
```

The app checks this file at startup and again when requests or AI calls begin. A saved change is used on the next request; restarting the local app is normally unnecessary. Leave a key blank to fall back to the existing process environment or `.env` value. `api_keys.env` is ignored by Git; do not commit it or paste real keys into source files.

For Render or another hosted deployment, edit the service's `NVIDIA_API_KEY` and/or `GEMINI_API_KEY` environment variables in its dashboard and redeploy/restart the service. The local key file is not a durable or shared secrets store on hosted platforms.
