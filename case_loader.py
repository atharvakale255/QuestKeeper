"""
Case Loader - Loads murder mystery cases from JSON files
"""

import json
import os
from pathlib import Path

class CaseLoader:
    def __init__(self):
        self.cases = {}
        self.cases_directory = "cases"
    
    def load_cases(self):
        """Load all murder mystery cases from the cases directory"""
        self.cases = {}
        
        # Create cases directory if it doesn't exist
        if not os.path.exists(self.cases_directory):
            os.makedirs(self.cases_directory)
            print(f"Created {self.cases_directory} directory")
            return
        
        # Load all JSON files from the cases directory
        cases_path = Path(self.cases_directory)
        json_files = list(cases_path.glob("*.json"))
        
        if not json_files:
            print(f"No JSON files found in {self.cases_directory} directory")
            return
        
        for json_file in json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as file:
                    case_data = json.load(file)
                    
                    # Validate case structure
                    if self._validate_case(case_data):
                        case_name = case_data['case_name']
                        self.cases[case_name] = case_data
                        print(f"Loaded case: {case_name}")
                    else:
                        print(f"Invalid case structure in {json_file.name}")
                        
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON in {json_file.name}: {e}")
            except Exception as e:
                print(f"Error loading {json_file.name}: {e}")
        
        print(f"Successfully loaded {len(self.cases)} cases")
    
    def _validate_case(self, case_data):
        """Validate that a case has all required fields"""
        required_fields = ['case_name', 'intro', 'suspects', 'locations', 'killer', 'solution']
        
        # Check top-level fields
        for field in required_fields:
            if field not in case_data:
                print(f"Missing required field: {field}")
                return False
        
        # Validate suspects structure
        if not isinstance(case_data['suspects'], list) or not case_data['suspects']:
            print("'suspects' must be a non-empty list")
            return False
        
        for suspect in case_data['suspects']:
            suspect_fields = ['name', 'alibi', 'motive', 'behavior', 'clue']
            for field in suspect_fields:
                if field not in suspect:
                    print(f"Suspect missing required field: {field}")
                    return False
        
        # Validate locations structure
        if not isinstance(case_data['locations'], list) or not case_data['locations']:
            print("'locations' must be a non-empty list")
            return False
        
        for location in case_data['locations']:
            location_fields = ['name', 'clue']
            for field in location_fields:
                if field not in location:
                    print(f"Location missing required field: {field}")
                    return False
        
        # Validate that killer exists in suspects
        killer = case_data['killer']
        suspect_names = [s['name'] for s in case_data['suspects']]
        if killer not in suspect_names:
            print(f"Killer '{killer}' not found in suspects list")
            return False
        
        return True
    
    def get_case(self, case_name):
        """Get a specific case by name"""
        return self.cases.get(case_name)
    
    def get_all_cases(self):
        """Get all loaded cases"""
        return self.cases
    
    def reload_cases(self):
        """Reload all cases from the directory"""
        self.load_cases()
