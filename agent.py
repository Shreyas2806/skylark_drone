import pandas as pd
from datetime import datetime, timedelta
import re
from difflib import SequenceMatcher

class DroneCoordinatorAgent:
    def __init__(self, pilots_df, drones_df, missions_df):
        self.pilots = pilots_df
        self.drones = drones_df
        self.missions = missions_df
        self.assigned_missions = pd.DataFrame(columns=['mission', 'pilot', 'drone', 'start_date', 'end_date'])
        self.conflict_log = []
    
    # ========== ROSTER MANAGEMENT ==========
    def query_available_pilots(self, required_skills=None, required_certs=None, location=None, start_date=None, end_date=None):
        """Query pilots based on skills, certifications, location, and date availability"""
        suitable_pilots = []
        
        for _, p in self.pilots.iterrows():
            # Check skill match
            if required_skills and required_skills.lower() not in str(p.get('skills', '')).lower():
                continue
            
            # Check certification match
            if required_certs:
                certs_list = required_certs.split(',') if ',' in required_certs else [required_certs]
                pilot_certs = str(p.get('certifications', '')).lower()
                if not all(cert.strip().lower() in pilot_certs for cert in certs_list):
                    continue
            
            # Check location match
            if location and p.get('location', '').lower() != location.lower():
                continue
            
            # Check availability status
            if p.get('status', '').lower() != 'available':
                continue
            
            # Check date conflict
            if start_date and end_date and self._has_conflict(p['name'], start_date, end_date):
                continue
            
            suitable_pilots.append({
                'name': p['name'],
                'skills': p.get('skills', 'N/A'),
                'certifications': p.get('certifications', 'N/A'),
                'location': p.get('location', 'N/A'),
                'status': p.get('status', 'N/A')
            })
        
        return suitable_pilots
    
    def get_pilot_status(self, pilot_name):
        """Get detailed status of a pilot"""
        for _, p in self.pilots.iterrows():
            if p['name'].lower() == pilot_name.lower():
                assigned = self.assigned_missions[self.assigned_missions['pilot'] == p['name']]
                return {
                    'name': p['name'],
                    'skills': p.get('skills', 'N/A'),
                    'certifications': p.get('certifications', 'N/A'),
                    'location': p.get('location', 'N/A'),
                    'status': p.get('status', 'N/A'),
                    'current_assignments': len(assigned),
                    'assignments': assigned.to_dict('records') if not assigned.empty else []
                }
        return None
    
    def update_pilot_status(self, pilot_name, new_status):
        """Update pilot status (Available, On Leave, Unavailable)"""
        valid_statuses = ['available', 'on leave', 'unavailable']
        if new_status.lower() not in valid_statuses:
            return {"success": False, "error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"}
        
        for idx, row in self.pilots.iterrows():
            if row['name'].lower() == pilot_name.lower():
                self.pilots.loc[idx, 'status'] = new_status.title()
                return {"success": True, "message": f"Updated {pilot_name}'s status to {new_status.title()}"}
        
        return {"success": False, "error": f"Pilot '{pilot_name}' not found"}
    
    # ========== DRONE INVENTORY ==========
    def query_available_drones(self, required_capabilities=None, location=None):
        """Query drones based on capabilities and location"""
        suitable_drones = []
        
        for _, d in self.drones.iterrows():
            # Check capability match
            if required_capabilities and required_capabilities.lower() not in str(d.get('capabilities', '')).lower():
                continue
            
            # Check location match
            if location and d.get('location', '').lower() != location.lower():
                continue
            
            # Check availability status
            if d.get('status', '').lower() != 'available':
                continue
            
            suitable_drones.append({
                'model': d.get('model', 'N/A'),
                'serial': d.get('serial', 'N/A'),
                'capabilities': d.get('capabilities', 'N/A'),
                'location': d.get('location', 'N/A'),
                'status': d.get('status', 'N/A')
            })
        
        return suitable_drones
    
    def get_drone_status(self, drone_id):
        """Get detailed status of a drone"""
        for _, d in self.drones.iterrows():
            if d.get('serial', '').lower() == drone_id.lower() or d.get('model', '').lower() == drone_id.lower():
                assigned = self.assigned_missions[self.assigned_missions['drone'] == d.get('serial', '')]
                return {
                    'model': d.get('model', 'N/A'),
                    'serial': d.get('serial', 'N/A'),
                    'capabilities': d.get('capabilities', 'N/A'),
                    'location': d.get('location', 'N/A'),
                    'status': d.get('status', 'N/A'),
                    'current_assignments': len(assigned),
                    'assignments': assigned.to_dict('records') if not assigned.empty else []
                }
        return None
    
    def update_drone_status(self, drone_id, new_status):
        """Update drone status (Available, Maintenance, Deployed)"""
        valid_statuses = ['available', 'maintenance', 'deployed']
        if new_status.lower() not in valid_statuses:
            return {"success": False, "error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"}
        
        for idx, row in self.drones.iterrows():
            if (row.get('serial', '').lower() == drone_id.lower() or 
                row.get('model', '').lower() == drone_id.lower()):
                self.drones.loc[idx, 'status'] = new_status.title()
                return {"success": True, "message": f"Updated drone {drone_id}'s status to {new_status.title()}"}
        
        return {"success": False, "error": f"Drone '{drone_id}' not found"}
    
    # ========== ASSIGNMENT TRACKING ==========
    def assign_mission(self, mission_id, pilot_name=None, drone_id=None, start_date=None, end_date=None):
        """Assign a mission to a pilot and drone"""
        # Find mission details
        mission = None
        for _, m in self.missions.iterrows():
            if m.get('mission', '').lower() == mission_id.lower():
                mission = m
                break
        
        if mission is None:
            return {"success": False, "error": f"Mission '{mission_id}' not found"}
        
        # Find pilot if not specified
        if not pilot_name:
            pilots = self.query_available_pilots(
                required_skills=mission.get('required_skills'),
                required_certs=mission.get('required_certs'),
                location=mission.get('location'),
                start_date=mission.get('start_date'),
                end_date=mission.get('end_date')
            )
            if not pilots:
                return {"success": False, "error": "No available pilots matching mission requirements"}
            pilot_name = pilots[0]['name']
        
        # Find drone if not specified
        if not drone_id:
            drones = self.query_available_drones(
                required_capabilities='LiDAR',  # Default capability
                location=mission.get('location')
            )
            if not drones:
                return {"success": False, "error": "No available drones for this mission location"}
            drone_id = drones[0]['serial']
        
        # Create assignment
        new_assignment = {
            'mission': mission_id,
            'pilot': pilot_name,
            'drone': drone_id,
            'start_date': start_date or mission.get('start_date'),
            'end_date': end_date or mission.get('end_date')
        }
        
        self.assigned_missions = pd.concat([self.assigned_missions, pd.DataFrame([new_assignment])], ignore_index=True)
        
        return {
            "success": True,
            "message": f"Successfully assigned {pilot_name} with drone {drone_id} to mission {mission_id}"
        }
    
    def get_assignments(self, filter_type=None, filter_value=None):
        """Get all assignments or filter by pilot/drone"""
        if filter_type == 'pilot' and filter_value:
            return self.assigned_missions[self.assigned_missions['pilot'].str.lower() == filter_value.lower()].to_dict('records')
        elif filter_type == 'drone' and filter_value:
            return self.assigned_missions[self.assigned_missions['drone'].str.lower() == filter_value.lower()].to_dict('records')
        else:
            return self.assigned_missions.to_dict('records')
    
    # ========== CONFLICT DETECTION ==========
    def detect_conflicts(self):
        """Detect all scheduling, certification, and location conflicts"""
        conflicts = []
        
        # Check pilot double-bookings
        for _, assignment in self.assigned_missions.iterrows():
            pilot = assignment['pilot']
            start = assignment['start_date']
            end = assignment['end_date']
            
            overlapping = self.assigned_missions[
                (self.assigned_missions['pilot'] == pilot) &
                (self.assigned_missions.index != self.assigned_missions[
                    (self.assigned_missions['pilot'] == pilot) &
                    (self.assigned_missions['mission'] == assignment['mission'])
                ].index[0]) &
                ((self.assigned_missions['start_date'] <= end) & (self.assigned_missions['end_date'] >= start))
            ]
            
            if not overlapping.empty:
                for _, overlap in overlapping.iterrows():
                    conflicts.append({
                        'type': 'Double Booking',
                        'pilot': pilot,
                        'missions': [assignment['mission'], overlap['mission']],
                        'dates': f"{start} to {end}"
                    })
        
        # Check certification mismatches
        for _, assignment in self.assigned_missions.iterrows():
            pilot_data = self.pilots[self.pilots['name'] == assignment['pilot']]
            mission_data = self.missions[self.missions['mission'] == assignment['mission']]
            
            if not pilot_data.empty and not mission_data.empty:
                pilot_certs = str(pilot_data.iloc[0].get('certifications', '')).lower()
                required_certs = str(mission_data.iloc[0].get('required_certs', '')).lower()
                
                if required_certs and required_certs not in pilot_certs:
                    conflicts.append({
                        'type': 'Certification Mismatch',
                        'pilot': assignment['pilot'],
                        'mission': assignment['mission'],
                        'required': required_certs,
                        'has': pilot_certs
                    })
        
        # Check location mismatches
        for _, assignment in self.assigned_missions.iterrows():
            pilot_data = self.pilots[self.pilots['name'] == assignment['pilot']]
            drone_data = self.drones[self.drones.get('serial') == assignment['drone']]
            
            if not pilot_data.empty and not drone_data.empty:
                pilot_loc = pilot_data.iloc[0].get('location', '').lower()
                drone_loc = drone_data.iloc[0].get('location', '').lower()
                
                if pilot_loc != drone_loc:
                    conflicts.append({
                        'type': 'Location Mismatch',
                        'pilot': assignment['pilot'],
                        'drone': assignment['drone'],
                        'pilot_location': pilot_loc,
                        'drone_location': drone_loc
                    })
        
        return conflicts
    
    # ========== URGENT REASSIGNMENT ==========
    def urgent_reassignment(self, mission_id, reason=""):
        """Handle urgent mission reassignment"""
        # Find current assignment
        assignment = self.assigned_missions[self.assigned_missions['mission'] == mission_id]
        
        if assignment.empty:
            return {"success": False, "error": f"No assignment found for mission {mission_id}"}
        
        current = assignment.iloc[0]
        mission = self.missions[self.missions['mission'] == mission_id]
        
        if mission.empty:
            return {"success": False, "error": f"Mission {mission_id} not found"}
        
        # Find alternative pilots
        alternative_pilots = self.query_available_pilots(
            required_skills=mission.iloc[0].get('required_skills'),
            required_certs=mission.iloc[0].get('required_certs'),
            location=mission.iloc[0].get('location'),
            start_date=mission.iloc[0].get('start_date'),
            end_date=mission.iloc[0].get('end_date')
        )
        
        # Remove current pilot from alternatives
        alternative_pilots = [p for p in alternative_pilots if p['name'].lower() != current['pilot'].lower()]
        
        if not alternative_pilots:
            return {"success": False, "error": "No alternative pilots available for urgent reassignment"}
        
        # Reassign to first available
        new_pilot = alternative_pilots[0]['name']
        self.assigned_missions.loc[self.assigned_missions['mission'] == mission_id, 'pilot'] = new_pilot
        
        return {
            "success": True,
            "message": f"Urgently reassigned mission {mission_id} from {current['pilot']} to {new_pilot}",
            "reason": reason,
            "previous_pilot": current['pilot'],
            "new_pilot": new_pilot
        }
    
    # ========== HELPER METHODS ==========
    def _has_conflict(self, pilot_name, start_date, end_date):
        """Check if pilot has scheduling conflicts"""
        assignments = self.assigned_missions[self.assigned_missions['pilot'] == pilot_name]
        for _, assignment in assignments.iterrows():
            if not (end_date < assignment['start_date'] or start_date > assignment['end_date']):
                return True
        return False
    
    def _fuzzy_match(self, input_str, options):
        """Find best matching option using fuzzy string matching"""
        best_match = None
        best_ratio = 0
        
        for option in options:
            ratio = SequenceMatcher(None, input_str.lower(), option.lower()).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_match = option
        
        return best_match if best_ratio > 0.6 else None
    
    def get_summary(self):
        """Get system summary statistics"""
        return {
            'total_pilots': len(self.pilots),
            'available_pilots': len(self.pilots[self.pilots['status'].str.lower() == 'available']),
            'total_drones': len(self.drones),
            'available_drones': len(self.drones[self.drones['status'].str.lower() == 'available']),
            'total_missions': len(self.missions),
            'assigned_missions': len(self.assigned_missions),
            'conflicts_detected': len(self.detect_conflicts())
        }
