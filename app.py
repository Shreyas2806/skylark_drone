from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import pandas as pd
from datetime import datetime
import json
import re
from difflib import get_close_matches
from google.oauth2.service_account import Credentials
from google.auth.transport.requests import Request
import gspread
from agent import DroneCoordinatorAgent

app = Flask(__name__)
CORS(app)

# Global dataframes and agent
pilots = None
drones = None
missions = None
agent = None

# Google Sheets setup
SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
SPREADSHEET_ID = 'YOUR_SPREADSHEET_ID'  # Replace with actual ID
PILOT_SHEET_NAME = 'Pilot Roster'
DRONE_SHEET_NAME = 'Drone Fleet'
MISSIONS_SHEET_NAME = 'Missions'

# Initialize Google Sheets connection
def init_google_sheets():
    try:
        # For local testing, use service account JSON
        creds = Credentials.from_service_account_file('credentials.json', scopes=SCOPES)
        return gspread.authorize(creds)
    except:
        return None

def load_data_from_sheets():
    global pilots, drones, missions
    gc = init_google_sheets()
    
    if gc is None:
        # Fallback to local CSVs
        load_local_data()
        return
    
    try:
        sh = gc.open_by_key(SPREADSHEET_ID)
        
        # Load pilot roster
        pilots_data = sh.worksheet(PILOT_SHEET_NAME).get_all_values()
        pilots = pd.DataFrame(pilots_data[1:], columns=pilots_data[0])
        
        # Load drone fleet
        drones_data = sh.worksheet(DRONE_SHEET_NAME).get_all_values()
        drones = pd.DataFrame(drones_data[1:], columns=drones_data[0])
        
        # Load missions
        missions_data = sh.worksheet(MISSIONS_SHEET_NAME).get_all_values()
        missions = pd.DataFrame(missions_data[1:], columns=missions_data[0])
        
    except Exception as e:
        print(f"Error loading from sheets: {e}")
        load_local_data()

def load_local_data():
    global pilots, drones, missions
    try:
        pilots = pd.read_csv(r'C:\Users\SHREYAS R K\Desktop\drone\dataset\pilot_roster.csv')
        drones = pd.read_csv(r'C:\Users\SHREYAS R K\Desktop\drone\dataset\drone_fleet.csv')
        missions = pd.read_csv(r'C:\Users\SHREYAS R K\Desktop\drone\dataset\missions.csv')
        normalize_columns(pilots)
        normalize_columns(drones)
        normalize_columns(missions)
    except Exception as e:
        print(f"Error loading local data: {e}")

def normalize_columns(df):
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )
    return df

def map_columns():
    global pilots, drones, missions
    
    pilot_map = {
        'name': ['name'],
        'skills': ['skill'],
        'certifications': ['cert'],
        'location': ['location', 'city'],
        'status': ['status']
    }
    
    drone_map = {
        'serial': ['serial', 'id', 'drone'],
        'model': ['model', 'name'],
        'capabilities': ['capab', 'feature'],
        'location': ['location', 'city'],
        'status': ['status']
    }
    
    mission_map = {
        'mission': ['project_id', 'project', 'mission'],
        'client': ['client'],
        'location': ['location'],
        'required_skills': ['required_skills'],
        'required_certs': ['required_certs'],
        'start_date': ['start'],
        'end_date': ['end'],
        'priority': ['priority']
    }
    
    pilots = map_df_columns(pilots, pilot_map)
    drones = map_df_columns(drones, drone_map)
    missions = map_df_columns(missions, mission_map)

def map_df_columns(df, mapping):
    rename_dict = {}
    for key, options in mapping.items():
        for col in df.columns:
            if any(opt in col for opt in options):
                rename_dict[col] = key
                break
    return df.rename(columns=rename_dict)


# ---------- NLP helper utilities ----------
def find_pilot_name_in_query(query):
    """Try to find a pilot name mentioned in the free-text query.
    Prefer exact substring matches from the loaded `pilots` dataframe,
    fallback to a fuzzy match using difflib.get_close_matches.
    """
    if pilots is None or pilots.empty or 'name' not in pilots.columns:
        return None
    try:
        q = query.lower()
        # exact substring match (prefer longest matching name)
        matches = []
        for name in pilots['name'].dropna().unique():
            if name.strip().lower() in q:
                matches.append(name)
        if matches:
            # return the longest match (handles multi-word names)
            return sorted(matches, key=lambda s: len(s), reverse=True)[0]

        # fuzzy fallback: try each name token against the query
        names = [str(n) for n in pilots['name'].dropna().unique()]
        if not names:
            return None
        close = get_close_matches(query, names, n=1, cutoff=0.6)
        if close:
            return close[0]

        # try token-level fuzzy matching (single words from query)
        tokens = re.findall(r"[A-Za-z]+", query)
        for t in tokens:
            close = get_close_matches(t, names, n=1, cutoff=0.8)
            if close:
                return close[0]

        return None
    except Exception as e:
        print(f"Error in find_pilot_name_in_query: {str(e)}")
        return None

# Core Agent Functions
def date_conflict(pilot_name, start, end):
    p_missions = assigned_missions[assigned_missions['pilot'] == pilot_name]
    for _, mission in p_missions.iterrows():
        if not (end < mission['start_date'] or start > mission['end_date']):
            return True
    return False

def find_pilot(skill, cert, location, start, end):
    for _, p in pilots.iterrows():
        if (skill.lower() in str(p['skills']).lower() and
            cert.lower() in str(p['certifications']).lower() and
            p['status'].lower() == 'available' and
            p['location'].lower() == location.lower() and
            not date_conflict(p['name'], start, end)):
            return p
    return None

def find_drone(capability, location):
    for _, d in drones.iterrows():
        if (capability.lower() in str(d['capabilities']).lower() and
            d['status'].lower() == 'available' and
            d['location'].lower() == location.lower()):
            return d
    return None

def query_available_pilots(required_skills, required_certs, location, start_date, end_date):
    suitable_pilots = []
    for _, p in pilots.iterrows():
        if (required_skills.lower() in str(p['skills']).lower() and
            required_certs.lower() in str(p['certifications']).lower() and
            p['status'].lower() == 'available' and
            p['location'].lower() == location.lower() and
            not date_conflict(p['name'], start_date, end_date)):
            suitable_pilots.append(p['name'])
    return suitable_pilots

def query_available_drones(capability, location):
    suitable_drones = []
    for _, d in drones.iterrows():
        if (capability.lower() in str(d['capabilities']).lower() and
            d['status'].lower() == 'available' and
            d['location'].lower() == location.lower()):
            suitable_drones.append(d['model'])
    return suitable_drones

def assign_mission(skill, cert, capability, location, start, end, mission_name):
    global assigned_missions
    
    pilot = find_pilot(skill, cert, location, start, end)
    if pilot is None:
        return {"success": False, "message": "No pilot available"}
    
    drone = find_drone(capability, location)
    if drone is None:
        return {"success": False, "message": "No drone available"}
    
    new_assignment = {
        'mission': mission_name,
        'pilot': pilot['name'],
        'drone': drone['serial'] if 'serial' in drone else drone['model'],
        'start_date': start,
        'end_date': end
    }
    
    assigned_missions = pd.concat([assigned_missions, pd.DataFrame([new_assignment])], ignore_index=True)
    return {"success": True, "message": f"Assigned {pilot['name']} with drone {drone['model']}"}

def update_pilot_status(pilot_name, new_status):
    global pilots
    for idx, row in pilots.iterrows():
        if row['name'].lower() == pilot_name.lower():
            pilots.loc[idx, 'status'] = new_status
            sync_to_sheets('pilot', pilot_name, new_status)
            return True
    return False

def sync_to_sheets(entity_type, entity_id, status):
    """Sync updates back to Google Sheets"""
    gc = init_google_sheets()
    if gc is None:
        return False
    
    try:
        sh = gc.open_by_key(SPREADSHEET_ID)
        if entity_type == 'pilot':
            ws = sh.worksheet(PILOT_SHEET_NAME)
            # Find and update the row
        elif entity_type == 'drone':
            ws = sh.worksheet(DRONE_SHEET_NAME)
        return True
    except Exception as e:
        print(f"Sync error: {e}")
        return False

# Conversational Agent
def process_user_query(user_input):
    """Process natural language queries and return responses"""
    user_input_lower = user_input.lower()
    
    # ROSTER MANAGEMENT
    if any(keyword in user_input_lower for keyword in ['available pilot', 'find pilot', 'pilots with']):
        return handle_pilot_query(user_input)
    
    elif any(keyword in user_input_lower for keyword in ['pilot status', 'how is', 'status of']):
        return handle_status_query(user_input)
    
    elif any(keyword in user_input_lower for keyword in ['update status', 'mark', 'set status']):
        return handle_status_update(user_input)
    
    # DRONE QUERIES
    elif any(keyword in user_input_lower for keyword in ['available drone', 'find drone', 'drones with']):
        return handle_drone_query(user_input)
    
    elif any(keyword in user_input_lower for keyword in ['drone status', 'update drone']):
        return handle_drone_update(user_input)
    
    # ASSIGNMENT QUERIES
    elif any(keyword in user_input_lower for keyword in ['assign', 'assign mission', 'assign project']):
        return handle_assignment(user_input)
    
    elif any(keyword in user_input_lower for keyword in ['current assignment', 'assignments', 'show assignments']):
        return view_assignments()
    
    # CONFLICT DETECTION
    elif any(keyword in user_input_lower for keyword in ['conflict', 'double book', 'detect conflict']):
        return check_conflicts()
    
    # URGENT REASSIGNMENT
    elif any(keyword in user_input_lower for keyword in ['urgent', 'reassign', 'emergency']):
        return handle_urgent_reassignment(user_input)
    
    # SUMMARY
    elif 'summary' in user_input_lower or 'overview' in user_input_lower:
        return get_summary()
    
    # HELP
    elif 'help' in user_input_lower or '?' in user_input_lower:
        return get_help()
    
    else:
        return {"response": "I didn't understand that. Try:\n- 'Find available pilots in [location]'\n- 'Show current assignments'\n- 'Update [pilot] status to [status]'\n- 'Help' for more options"}

def handle_pilot_query(query):
    """Handle pilot availability queries"""
    try:
        # Extract parameters using regex
        location_match = re.search(r'in\s+(\w+)', query, re.IGNORECASE)
        location = location_match.group(1) if location_match else None
        
        skill_match = re.search(r'(?:with\s+)?(\w+(?:\s+\w+)*)\s+(?:skill|expertise|experience)', query, re.IGNORECASE)
        skill = skill_match.group(1) if skill_match else None
        
        cert_match = re.search(r'(?:with|certified in)\s+(\w+)', query, re.IGNORECASE)
        cert = cert_match.group(1) if cert_match else None
        
        pilots_available = agent.query_available_pilots(
            required_skills=skill,
            required_certs=cert,
            location=location
        )
        
        if not pilots_available:
            return {"response": f"No pilots found matching your criteria."}
        
        response = f"Found {len(pilots_available)} available pilot(s):\n\n"
        for p in pilots_available:
            response += f"👤 {p['name']}\n   Skills: {p['skills']}\n   Certs: {p['certifications']}\n   Location: {p['location']}\n\n"
        
        return {"response": response}
    except Exception as e:
        return {"response": f"Error querying pilots: {str(e)}"}

def handle_status_query(query):
    """Handle pilot status queries"""
    try:
        # Prefer matching a pilot name directly from the roster to avoid
        # capturing common words like 'the'. Fallback to regex if none found.
        pilot_name = find_pilot_name_in_query(query)
        if not pilot_name:
            name_match = re.search(r'(?:status(?: of| for)?|is the status of|status of)\s+([A-Za-z][\w\- ]+)', query, re.IGNORECASE)
            if name_match:
                pilot_name = name_match.group(1).strip()

        if not pilot_name:
            return {"response": "Please specify a pilot name. e.g., 'What is the status of Arjun?'"}
        status = agent.get_pilot_status(pilot_name)
        
        if not status:
            return {"response": f"Pilot '{pilot_name}' not found."}
        
        response = f"Pilot: {status['name']}\n"
        response += f"Status: {status['status']}\n"
        response += f"Location: {status['location']}\n"
        response += f"Skills: {status['skills']}\n"
        response += f"Certifications: {status['certifications']}\n"
        response += f"Current Assignments: {status['current_assignments']}\n"
        
        if status['assignments']:
            response += "\nAssigned to:\n"
            for a in status['assignments']:
                response += f"  - {a['mission']} ({a['start_date']} to {a['end_date']})\n"
        
        return {"response": response}
    except Exception as e:
        return {"response": f"Error: {str(e)}"}

def handle_status_update(query):
    """Handle pilot status updates"""
    try:
        name_match = re.search(r'(?:update|mark)\s+(\w+)\s+(?:status\s+)?(?:to|as)\s+(\w+\s*\w*)', query, re.IGNORECASE)
        
        if not name_match:
            return {"response": "Format: 'Update [pilot name] status to [Available/On Leave/Unavailable]'"}
        
        pilot_name = name_match.group(1)
        new_status = name_match.group(2)
        
        result = agent.update_pilot_status(pilot_name, new_status)
        return {"response": result['message'] if result['success'] else f"Error: {result['error']}"}
    except Exception as e:
        return {"response": f"Error: {str(e)}"}

def handle_drone_query(query):
    """Handle drone availability queries"""
    try:
        location_match = re.search(r'in\s+(\w+)', query, re.IGNORECASE)
        location = location_match.group(1) if location_match else None
        
        capability_match = re.search(r'(?:with|with\s+)?(\w+(?:\s+\w+)*)\s+(?:capability|capabilities)', query, re.IGNORECASE)
        capability = capability_match.group(1) if capability_match else None
        
        drones_available = agent.query_available_drones(
            required_capabilities=capability,
            location=location
        )
        
        if not drones_available:
            return {"response": "No drones found matching your criteria."}
        
        response = f"Found {len(drones_available)} available drone(s):\n\n"
        for d in drones_available:
            response += f"🚁 {d['model']} ({d['serial']})\n   Capabilities: {d['capabilities']}\n   Location: {d['location']}\n\n"
        
        return {"response": response}
    except Exception as e:
        return {"response": f"Error querying drones: {str(e)}"}

def handle_drone_update(query):
    """Handle drone status updates"""
    try:
        drone_match = re.search(r'(?:drone\s+)?(\w+)', query, re.IGNORECASE)
        status_match = re.search(r'(?:to|as)\s+(\w+(?:\s+\w+)*)', query, re.IGNORECASE)
        
        if not drone_match or not status_match:
            return {"response": "Format: 'Update drone [ID/model] status to [Available/Maintenance/Deployed]'"}
        
        drone_id = drone_match.group(1)
        new_status = status_match.group(1)
        
        result = agent.update_drone_status(drone_id, new_status)
        return {"response": result['message'] if result['success'] else f"Error: {result['error']}"}
    except Exception as e:
        return {"response": f"Error: {str(e)}"}

def handle_assignment(query):
    """Handle mission assignments"""
    try:
        # Prefer explicit PRJ IDs (PRJ001) first, then look for 'project <id>' or
        # fall back to the token after 'assign'. Avoid capturing the literal
        # word 'project' as the mission id.
        mission_id = None
        prj_match = re.search(r"\b(PRJ\d+)\b", query, re.IGNORECASE)
        if prj_match:
            mission_id = prj_match.group(1)
        else:
            proj_match = re.search(r"(?:project|mission)\s+([A-Za-z0-9_\-]+)", query, re.IGNORECASE)
            if proj_match:
                mission_id = proj_match.group(1)
            else:
                assign_match = re.search(r"(?:assign(?:ing)?(?:\s+project)?|assign)\s+([A-Za-z0-9_\-]+)", query, re.IGNORECASE)
                if assign_match:
                    token = assign_match.group(1)
                    if token.lower() == 'project':
                        # try to find the next token after the match
                        remainder = query[assign_match.end():]
                        next_token = re.search(r"\b([A-Za-z0-9_\-]+)\b", remainder)
                        mission_id = next_token.group(1) if next_token else None
                    else:
                        mission_id = token

        if not mission_id:
            return {"response": "Please specify a mission. e.g., 'Assign PRJ001'"}

        # Prefer roster-based pilot extraction to avoid common-word matches
        pilot_name = find_pilot_name_in_query(query)
        if not pilot_name:
            pilot_match = re.search(r"\bto\s+([A-Za-z][\w\- ]+)", query, re.IGNORECASE)
            pilot_name = pilot_match.group(1).strip() if pilot_match else None

        result = agent.assign_mission(mission_id, pilot_name=pilot_name)
        return {"response": result['message'] if result.get('success') else f"Error: {result.get('error')}"}
    except Exception as e:
        return {"response": f"Error: {str(e)}"}

def view_assignments():
    """View all current assignments"""
    assignments = agent.get_assignments()
    
    if not assignments:
        return {"response": "No assignments currently."}
    
    response = "📋 Current Assignments:\n\n"
    for a in assignments:
        response += f"Mission: {a['mission']}\n  Pilot: {a['pilot']}\n  Drone: {a['drone']}\n  Dates: {a['start_date']} to {a['end_date']}\n\n"
    
    return {"response": response}

def check_conflicts():
    """Detect and report conflicts"""
    conflicts = agent.detect_conflicts()
    
    if not conflicts:
        return {"response": "✅ No conflicts detected!"}
    
    response = f"⚠️ {len(conflicts)} conflict(s) detected:\n\n"
    for c in conflicts:
        response += f"• {c['type']}\n"
        for key, value in c.items():
            if key != 'type':
                response += f"  {key}: {value}\n"
        response += "\n"
    
    return {"response": response}

def handle_urgent_reassignment(query):
    """Handle urgent mission reassignments"""
    try:
        mission_match = re.search(r'(?:for|mission|project)\s+(\w+)', query, re.IGNORECASE)
        reason_match = re.search(r'(?:because|reason|due to)\s+(.+?)(?:\.|$)', query, re.IGNORECASE)
        
        if not mission_match:
            return {"response": "Please specify which mission needs urgent reassignment. e.g., 'Urgent reassignment for PRJ001'"}
        
        mission_id = mission_match.group(1)
        reason = reason_match.group(1) if reason_match else ""
        
        result = agent.urgent_reassignment(mission_id, reason=reason)
        return {"response": result['message'] if result['success'] else f"Error: {result['error']}"}
    except Exception as e:
        return {"response": f"Error: {str(e)}"}

def get_summary():
    """Get system summary"""
    summary = agent.get_summary()
    
    response = "📊 System Summary:\n\n"
    response += f"Pilots: {summary['available_pilots']}/{summary['total_pilots']} available\n"
    response += f"Drones: {summary['available_drones']}/{summary['total_drones']} available\n"
    response += f"Missions: {summary['assigned_missions']}/{summary['total_missions']} assigned\n"
    response += f"⚠️  Conflicts: {summary['conflicts_detected']}\n"
    
    return {"response": response}

def get_help():
    help_text = """📖 Available Commands:

📋 ROSTER MANAGEMENT:
• "Find available pilots with [skill] in [location]"
• "What's the status of [pilot name]?"
• "Update [pilot name] status to [Available/On Leave/Unavailable]"

🚁 DRONE INVENTORY:
• "Find drones with [capability] in [location]"
• "Update drone [ID] status to [Available/Maintenance/Deployed]"

📊 ASSIGNMENTS:
• "Show current assignments"
• "Assign [mission] to [pilot]"
• "Check for conflicts"

⚡ URGENT:
• "Urgent reassignment needed for [mission]"

💡 OTHER:
• "Summary" - System overview
• "Help" - Show this menu
"""
    return {"response": help_text}

# Flask Routes
@app.route('/')
def index():
    try:
        return render_template('index.html')
    except Exception as e:
        print(f"Error rendering template: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}, 500

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({"response": "Please enter a message."})
        
        if agent is None:
            return jsonify({"response": "Error: Agent not initialized. Please restart the server."}), 500
        
        response = process_user_query(user_message)
        return jsonify(response)
    except Exception as e:
        print(f"Chat API error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"response": f"Error processing request: {str(e)}"}), 500

@app.route('/api/pilots', methods=['GET'])
def get_pilots():
    return jsonify(pilots.to_dict(orient='records'))

@app.route('/api/drones', methods=['GET'])
def get_drones():
    return jsonify(drones.to_dict(orient='records'))

@app.route('/api/assignments', methods=['GET'])
def get_assignments():
    return jsonify(assigned_missions.to_dict(orient='records'))

# Initialize and run
if __name__ == '__main__':
    try:
        load_data_from_sheets()
        map_columns()
        
        # Convert date columns
        for df in [missions]:
            if 'start_date' in df.columns:
                df['start_date'] = pd.to_datetime(df['start_date'], errors='coerce')
            if 'end_date' in df.columns:
                df['end_date'] = pd.to_datetime(df['end_date'], errors='coerce')
        
        # Initialize agent
        agent = DroneCoordinatorAgent(pilots, drones, missions)
        
        print("🛸 Skylark Drones - Operations Coordinator Agent")
        print("Starting Flask server on http://localhost:5000")
        print("✅ Agent initialized successfully")
        app.run(debug=False, port=5000, use_reloader=False)
    except Exception as e:
        print(f"❌ Initialization error: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)
