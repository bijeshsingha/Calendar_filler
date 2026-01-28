# How to Run Course Calendar App

You can run this application in two ways:

## Option 1: The "One-Click" Executable (Recommended for sharing)
1.  Go to the `dist` folder.
2.  Run `CourseCalendar.exe`.
3.  The app will open a terminal window and tell you to go to `http://localhost:5000` in your browser.
4.  **Important**: You must place your `credentials.json` (Google Client ID file) in the same folder as the `.exe` if it wasn't bundled.

## Option 2: Running from Source (Requires Python)
1.  Install Python (3.9+).
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Run the app:
    ```bash
    python app.py
    ```
4.  Open `http://localhost:5000`.

## Important Note on Sharing
To allow others to use this with their *own* Google Calendar:
1.  They need their own Google Account.
2.  When they run the app, a browser window will open asking them to sign in and allow access.
3.  If you set up the Google Cloud Project, you might need to add their email to the "Test Users" list in Google Cloud Console > APIs & Services > OAuth Consent Screen, unless you verified/published the app.
