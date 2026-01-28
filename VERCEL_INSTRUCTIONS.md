# How to Deploy to Vercel (Production Ready)

## 1. Setup Vercel
1.  Sign up at [vercel.com](https://vercel.com/) and install CLI (`npm i -g vercel`).
2.  Run `vercel` in your project folder.

## 2. Environment Variables (The Important Part)
To allow the app to work without uploading sensitive files, you must set these Environment Variables in your Vercel Project Settings (or during the `vercel` command setup).

1.  **FLASK_SECRET_KEY**: A long random string (e.g., `s3cr3t_k3y_123`).
2.  **GOOGLE_CLIENT_ID**: Your Client ID from Google Cloud credentials.
3.  **GOOGLE_CLIENT_SECRET**: Your Client Secret from Google Cloud credentials.
4.  **GOOGLE_PROJECT_ID**: Your Google Cloud Project ID (e.g., `mimetic-gravity-485603`).

*Note:* You can find these values inside your downloaded `client_secret.json`.

## 3. Final Google Cloud Configuration
Ensure your Google Cloud Console "Web Client" has the correct URIs:
*   **Authorized JavaScript origins**: `https://your-app-name.vercel.app`
*   **Authorized redirect URIs**: `https://your-app-name.vercel.app/oauth2callback`

## 4. That's it!
Your users can now visit the URL, sign in with *their* Google Account, and use the app. They do **not** need to provide any JSON files.
