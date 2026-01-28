import os
import datetime
import json
from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from werkzeug.middleware.proxy_fix import ProxyFix
# from ics import Calendar, Event # Lazy import to prevent startup crash
import io

app = Flask(__name__)
# Fix for Vercel: Ensure the app knows it's behind a proxy (SSL termination)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Secret key is still good practice for flashing messages
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "super_secret_key_change_me_in_prod")

def load_courses():
    try:
        # parsed_output.json must be in the function root/included in build
        file_path = os.path.join(os.path.dirname(__file__), 'parsed_output.json')
        with open(file_path, 'r') as f:
            data = json.load(f)
            events = data.get('events', [])
            
            # Extract unique courses, their sections, and areas
            courses_map = {}
            unique_areas = set()

            for event in events:
                course_name = event.get('course')
                section = event.get('section')
                area = event.get('area')
                
                if area:
                    unique_areas.add(area)
                
                if course_name:
                    if course_name not in courses_map:
                        courses_map[course_name] = {'sections': set(), 'area': area}
                    
                    if not courses_map[course_name]['area'] and area:
                        courses_map[course_name]['area'] = area

                    if section:
                        courses_map[course_name]['sections'].add(section)
                    else:
                         courses_map[course_name]['sections'].add("No Section")

            # Convert to sorted lists for the template
            sorted_courses = []
            for course in sorted(courses_map.keys()):
                sections = sorted(list(courses_map[course]['sections']))
                sorted_courses.append({
                    'name': course,
                    'sections': sections,
                    'area': courses_map[course]['area'] or "Unspecified"
                })
            
            sorted_areas = sorted(list(unique_areas))
            return sorted_courses, events, sorted_areas
    except FileNotFoundError:
        return [], [], []
    except json.JSONDecodeError:
        return [], [], []

@app.route('/')
def index():
    courses, _, areas = load_courses()
    return render_template('index.html', courses=courses, areas=areas)

def filter_events(form_data):
    # Helper to get selected courses
    selected_courses_map = {} # course_name -> selected_section
    for key, value in form_data.items():
        if key.startswith("course_") and value == "on":
            course_name = key[7:] # remove "course_"
            section_key = f"section_{course_name}"
            selected_section = form_data.get(section_key)
            selected_courses_map[course_name] = selected_section

    if not selected_courses_map:
        return [], "No courses selected."

    _, all_events, _ = load_courses()
    
    target_events = []
    
    for event in all_events:
        course_name = event.get('course')
        if course_name not in selected_courses_map:
            continue
            
        selected_section = selected_courses_map[course_name]
        event_section = event.get('section')
        
        # Section Filter Logic
        if event_section and selected_section != "All" and selected_section != "No Section" and event_section != selected_section:
            continue
        if selected_section == "No Section" and event_section is not None:
             continue
        
        event_date_str = event.get('date')
        if not event_date_str:
            continue
            
        event_date = datetime.datetime.strptime(event_date_str, '%Y-%m-%d').date()
        target_events.append((course_name, event, event_date))

    if not target_events:
        return [], "No matching events found in the data file to process."
        
    return target_events, None

@app.route('/download_ics', methods=['POST'])
def download_ics():
    from ics import Calendar, Event # Lazy import
    target_events, error_msg = filter_events(request.form)
    
    if error_msg:
        flash(error_msg, "warning")
        return redirect(url_for('index'))

    c = Calendar()
    created_count = 0

    try:
        for course_name, event, event_date in target_events:
            event_time_str = event.get('time')
            event_venue = event.get('venue', 'Unknown Venue')
            event_section = event.get('section')
            
            if not event_time_str:
                continue

            start_time_str, end_time_str = event_time_str.split('-')
            
            # Prepare datetime objects
            # Note: ICS library handles timezones best if we use arrow or specific tz libraries, 
            # but simplest is often naive with a specific timezone hint or UTC. 
            # Here we will construct a naive datetime and let the user's calendar application handle it 
            # or ideally specify 'Asia/Kolkata'.
            
            # Using basic ISO format string for ics library usually works well
            start_dt = datetime.datetime.combine(event_date, datetime.datetime.strptime(start_time_str.strip(), "%H:%M").time())
            end_dt = datetime.datetime.combine(event_date, datetime.datetime.strptime(end_time_str.strip(), "%H:%M").time())
            
            e = Event()
            e.name = f"{course_name} ({event.get('lecture_number', '')})"
            e.begin = start_dt
            e.end = end_dt
            e.location = event_venue
            e.description = f"Section: {event_section}\nArea: {event.get('area')}"
            
            c.events.add(e)
            created_count += 1
            
        if created_count == 0:
             flash("No valid events could be generated.", "warning")
             return redirect(url_for('index'))

        # Create the file in memory
        output = io.StringIO()
        output.writelines(c.serialize_iter())
        output_bytes = io.BytesIO(output.getvalue().encode('utf-8'))
        output_bytes.seek(0)
        
        return send_file(
            output_bytes,
            as_attachment=True,
            download_name='course_calendar.ics',
            mimetype='text/calendar'
        )

    except Exception as e:
        flash(f"An error occurred while generating the calendar file: {str(e)}", "error")
        return redirect(url_for('index'))

@app.route('/preview_events', methods=['POST'])
def preview_events():
    target_events, error_msg = filter_events(request.form)
    
    if error_msg:
         return json.dumps({'error': error_msg}), 400, {'Content-Type': 'application/json'}

    preview_data = []
    for course_name, event, event_date in target_events:
        preview_data.append({
            'course': course_name,
            'summary': f"{course_name} ({event.get('lecture_number', '')})",
            'date': event_date.strftime('%Y-%m-%d'),
            'time': event.get('time'),
            'venue': event.get('venue'),
            'section': event.get('section'),
             'area': event.get('area')
        })

    return json.dumps({'events': preview_data}), 200, {'Content-Type': 'application/json'}

if __name__ == '__main__':
    app.run(debug=True, port=5000)
import json
from flask import Flask, render_template, request, redirect, url_for, flash, session
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
# Fix for Vercel: Ensure the app knows it's behind a proxy (SSL termination)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# In Vercel/Production, set this env var!
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "super_secret_key_change_me_in_prod")

# Allow HTTP for local testing; remove in production (HTTPS required)
# Vercel provides HTTPS, so this handles the 'redirect_uri_mismatch' if http is used.
# But for OAuthlib, we need to be careful. 
# On Vercel, x-forwarded-proto is https.
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1' # ONLY FOR LOCALHOST TEST. 
os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1' # Prevent crash if Google returns extra scopes

# If you deploy, you must ensure your Callback URI in Google Console is https://...

CLIENT_SECRETS_FILE = "client_secret.json"
# Use the broader scope to match previous user consent and avoid "Scope has changed" errors
SCOPES = ['https://www.googleapis.com/auth/calendar']

def get_calendar_service():
    if 'credentials' not in session:
        return None, "User not logged in"
    
    credentials = Credentials(**session['credentials'])
    
    # Refresh if expired
    if credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
            session['credentials'] = credentials_to_dict(credentials)
        except Exception as e:
            return None, f"Token refresh failed: {e}"

    return build('calendar', 'v3', credentials=credentials), None

def credentials_to_dict(credentials):
    return {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }

def load_courses():
    try:
        # parsed_output.json must be in the function root/included in build
        file_path = os.path.join(os.path.dirname(__file__), 'parsed_output.json')
        with open(file_path, 'r') as f:
            data = json.load(f)
            events = data.get('events', [])
            
            # Extract unique courses, their sections, and areas
            courses_map = {}
            unique_areas = set()

            for event in events:
                course_name = event.get('course')
                section = event.get('section')
                area = event.get('area')
                
                if area:
                    unique_areas.add(area)
                
                if course_name:
                    if course_name not in courses_map:
                        courses_map[course_name] = {'sections': set(), 'area': area}
                    
                    if not courses_map[course_name]['area'] and area:
                        courses_map[course_name]['area'] = area

                    if section:
                        courses_map[course_name]['sections'].add(section)
                    else:
                         courses_map[course_name]['sections'].add("No Section")

            # Convert to sorted lists for the template
            sorted_courses = []
            for course in sorted(courses_map.keys()):
                sections = sorted(list(courses_map[course]['sections']))
                sorted_courses.append({
                    'name': course,
                    'sections': sections,
                    'area': courses_map[course]['area'] or "Unspecified"
                })
            
            sorted_areas = sorted(list(unique_areas))
            return sorted_courses, events, sorted_areas
    except FileNotFoundError:
        return [], [], []
    except json.JSONDecodeError:
        return [], [], []

@app.route('/')
def index():
    if 'credentials' not in session:
        return render_template('login.html')
        
    courses, _, areas = load_courses()
    return render_template('index.html', courses=courses, areas=areas)

def get_client_config():
    # Priority 1: Environment Variables (Production/Vercel)
    if os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET"):
        return {
            "web": {
                "client_id": os.environ.get("GOOGLE_CLIENT_ID"),
                "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET"),
                "project_id": os.environ.get("GOOGLE_PROJECT_ID", "calendar-app"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                # Redirect URIs are handled dynamically by the flow, but strict matching is done by Google
            }
        }
    # Priority 2: Local File
    if os.path.exists(CLIENT_SECRETS_FILE):
        with open(CLIENT_SECRETS_FILE, 'r') as f:
            return json.load(f)
            
    return None

@app.route('/login')
def login():
    client_config = get_client_config()
    if not client_config:
        return "Missing Google Credentials. Set GOOGLE_CLIENT_ID/SECRET env vars or add client_secret.json", 500

    flow = Flow.from_client_config(
        client_config, 
        scopes=SCOPES,
        redirect_uri=url_for('oauth2callback', _external=True)
    )
    
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent' # Force consent to ensure we get a refresh_token
    )
    
    session['state'] = state
    return redirect(authorization_url)

@app.route('/oauth2callback')
def oauth2callback():
    state = session.get('state')
    if not state:
        return redirect(url_for('login'))

    client_config = get_client_config()
    if not client_config:
         return "Credentials missing during callback", 500

    flow = Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        state=state,
        redirect_uri=url_for('oauth2callback', _external=True)
    )
    
    # Use the authorization server's response to fetch the OAuth 2.0 token.
    flow.fetch_token(authorization_response=request.url)
    
    credentials = flow.credentials
    session['credentials'] = credentials_to_dict(credentials)
    
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return "Logged out"

def filter_events(form_data):
    # Helper to get selected courses
    selected_courses_map = {} # course_name -> selected_section
    for key, value in form_data.items():
        if key.startswith("course_") and value == "on":
            course_name = key[7:] # remove "course_"
            section_key = f"section_{course_name}"
            selected_section = form_data.get(section_key)
            selected_courses_map[course_name] = selected_section

    if not selected_courses_map:
        return [], None, None, "No courses selected."

    _, all_events, _ = load_courses()
    
    target_events = []
    min_date = None
    max_date = None

    for event in all_events:
        course_name = event.get('course')
        if course_name not in selected_courses_map:
            continue
            
        selected_section = selected_courses_map[course_name]
        event_section = event.get('section')
        
        # Section Filter Logic
        if event_section and selected_section != "All" and selected_section != "No Section" and event_section != selected_section:
            continue
        if selected_section == "No Section" and event_section is not None:
             continue
        
        event_date_str = event.get('date')
        if not event_date_str:
            continue
            
        event_date = datetime.datetime.strptime(event_date_str, '%Y-%m-%d').date()
        
        if min_date is None or event_date < min_date:
            min_date = event_date
        if max_date is None or event_date > max_date:
            max_date = event_date
            
        target_events.append((course_name, event, event_date))

    if not target_events:
        return [], None, None, "No matching events found in the data file to process."
        
    return target_events, min_date, max_date, None

@app.route('/action', methods=['POST'])
def handle_calendar_action():
    if 'credentials' not in session:
        return redirect(url_for('login'))

    action = request.form.get('action')
    service, error = get_calendar_service()
    if error:
        flash(f"Error authenticating with Google Calendar: {error}", "error")
        return redirect(url_for('index'))

    target_events, min_date, max_date, error_msg = filter_events(request.form)
    
    if error_msg:
        flash(error_msg, "warning")
        return redirect(url_for('index'))

    if action == 'populate':
        created_count = 0
        try:
            for course_name, event, event_date in target_events:
                event_time_str = event.get('time')
                event_venue = event.get('venue', 'Unknown Venue')
                event_section = event.get('section')
                
                if not event_time_str:
                    continue

                start_time_str, end_time_str = event_time_str.split('-')
                start_dt = datetime.datetime.combine(event_date, datetime.datetime.strptime(start_time_str.strip(), "%H:%M").time())
                end_dt = datetime.datetime.combine(event_date, datetime.datetime.strptime(end_time_str.strip(), "%H:%M").time())
                
                event_body = {
                    'summary': f"{course_name} ({event.get('lecture_number', '')})",
                    'location': event_venue,
                    'description': f"Section: {event_section}\nArea: {event.get('area')}",
                    'start': {
                        'dateTime': start_dt.isoformat(),
                        'timeZone': 'Asia/Kolkata',
                    },
                    'end': {
                        'dateTime': end_dt.isoformat(),
                        'timeZone': 'Asia/Kolkata',
                    },
                     'reminders': {
                        'useDefault': False,
                        'overrides': [
                            {'method': 'popup', 'minutes': 10},
                        ],
                    },
                }
                service.events().insert(calendarId='primary', body=event_body).execute()
                created_count += 1
            flash(f"Successfully added {created_count} events to your calendar!", "success")
        except Exception as e:
            flash(f"An error occurred while adding events: {str(e)}", "error")

    elif action == 'remove':
        deleted_count = 0
        try:
            # Expand search range slightly to be safe
            time_min = datetime.datetime.combine(min_date, datetime.time.min).isoformat() + 'Z'
            time_max = datetime.datetime.combine(max_date, datetime.time.max).isoformat() + 'Z'
            
            # List events in range
            events_result = service.events().list(calendarId='primary', timeMin=time_min, timeMax=time_max, singleEvents=True).execute()
            calendar_events = events_result.get('items', [])
            
            selected_courses = set()
            for key, value in request.form.items():
                if key.startswith("course_") and value == "on":
                    selected_courses.add(key[7:])

            for cal_event in calendar_events:
                summary = cal_event.get('summary', '')
                should_delete = False
                for name in selected_courses:
                    if summary == name or summary.startswith(f"{name} ("):
                        should_delete = True
                        break
                
                if should_delete:
                    service.events().delete(calendarId='primary', eventId=cal_event['id']).execute()
                    deleted_count += 1
            
            flash(f"Successfully removed {deleted_count} events matching selected courses from your calendar.", "success")
            
        except Exception as e:
            flash(f"An error occurred while removing events: {str(e)}", "error")

    return redirect(url_for('index'))

@app.route('/preview_events', methods=['POST'])
def preview_events():
    if 'credentials' not in session:
        return json.dumps({'error': 'Not logged in'}), 401, {'Content-Type': 'application/json'}

    target_events, _, _, error_msg = filter_events(request.form)
    
    if error_msg:
         return json.dumps({'error': error_msg}), 400, {'Content-Type': 'application/json'}

    preview_data = []
    for course_name, event, event_date in target_events:
        preview_data.append({
            'course': course_name,
            'summary': f"{course_name} ({event.get('lecture_number', '')})",
            'date': event_date.strftime('%Y-%m-%d'),
            'time': event.get('time'),
            'venue': event.get('venue'),
            'section': event.get('section'),
             'area': event.get('area')
        })

    return json.dumps({'events': preview_data}), 200, {'Content-Type': 'application/json'}

if __name__ == '__main__':
    app.run(debug=True, port=5000)
