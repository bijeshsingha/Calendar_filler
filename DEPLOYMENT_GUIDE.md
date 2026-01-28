# Deployment Guide: Course Calendar App

This guide explains how to deploy your Flask application to the web and configure the Google Calendar API for a multi-user web environment.

## 1. Google Cloud Console Setup (Crucial Step)

Since you are moving from a local script to a web application, you must change your Google Credentials type from "Desktop" to "Web Application".

1.  Go to the [Google Cloud Console](https://console.cloud.google.com/).
2.  Select your project.
3.  Go to **APIs & Services > Credentials**.
4.  Click **Create Credentials** > **OAuth client ID**.
5.  **Application Type**: Select **Web application**.
6.  **Name**: E.g., "Course Calendar Web App".
7.  **Authorized JavaScript origins**:
    *   `http://localhost:5000` (for local testing)
    *   `https://your-app-name.onrender.com` (after you deploy - see Section 3)
8.  **Authorized redirect URIs**:
    *   `http://localhost:5000/oauth2callback`
    *   `https://your-app-name.onrender.com/oauth2callback`
9.  Click **Create**.
10. Download the JSON file, name it `client_secret.json`, and place it in your project root.

> **Important:** If your app is in "Testing" mode in the OAuth Consent Screen, you must add users' email addresses manually to the "Test Users" list. To let anyone log in, you must "Publish" the app (requires verification for sensitive scopes like Calendar).

## 2. Code Changes (Automated)

I will update your `app.py` to handle the "Web Server" OAuth flow. This involves:
*   Using Flask Sessions to store user logins temporarily.
*   Redirecting users to Google to sign in (instead of opening a popup on the server).
*   Handling the callback from Google.

## 3. Deployment (Example: Render.com)

Render is a popular platform for hosting Python apps easily.

1.  **Push to GitHub**: Upload your code to a GitHub repository.
    *   *Note: DO NOT upload `client_secret.json`, `token.json`, or `credentials.json` to public GitHub! Use Environment Variables instead.*
2.  Create a **New Web Service** on Render.
3.  Connect your GitHub repo.
4.  **Build Command**: `pip install -r requirements.txt`
5.  **Start Command**: `gunicorn app:app`
6.  **Environment Variables**:
    *   `FLASK_SECRET_KEY`: (Generate a random string)
    *   `OAUTHLIB_INSECURE_TRANSPORT`: `1` (Only for local testing, remove or set to 0 in production with HTTPS)
    *   `GOOGLE_CLIENT_SECRET`: (Paste the content of your `client_secret.json` here if you modify the code to read from env, otherwise ensuring the file exists securely is tricky on some platforms without secrets management).

## 4. HTTPS Requirement

Google OAuth2 requires **HTTPS** for redirect URIs (except localhost). Most deployment platforms (Render, Vercel, Heroku) provide HTTPS automatically.
