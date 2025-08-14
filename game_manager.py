"""
Game Manager - Handles game state and logic for murder mystery games
"""

class GameManager:
    def __init__(self):
        # Dictionary to store active games by channel ID
        self.active_games = {}
    
    def is_game_active(self, channel_id):
        """Check if a game is currently active in the given channel"""
        return channel_id in self.active_games
    
    def start_game(self, channel_id, case_name, case_data, starter_user_id):
        """Start a new game in the specified channel"""
        if self.is_game_active(channel_id):
            return False  # Game already active
        
        # Initialize game state for this channel
        self.active_games[channel_id] = {
            'case_name': case_name,
            'case_data': case_data,
            'searched_locations': set(),
            'interviewed_suspects': set(),
            'clues_found': {},
            'suspect_info': {},
            'players': set(),  # Set of player IDs who joined the game
            'player_names': {},  # Map of player ID to display name
            'game_started': False,  # Whether the investigation has started
            'case_starter': starter_user_id  # User ID of who started the case
        }
        return True
    
    def end_game(self, channel_id):
        """End the game in the specified channel"""
        if channel_id in self.active_games:
            del self.active_games[channel_id]
    
    def add_player(self, channel_id, user_id, display_name):
        """Add a player to the game"""
        if not self.is_game_active(channel_id):
            return False
        
        game_state = self.active_games[channel_id]
        if game_state['game_started']:
            return False  # Can't join after game started
        
        game_state['players'].add(user_id)
        game_state['player_names'][user_id] = display_name
        return True
    
    def is_player(self, channel_id, user_id):
        """Check if user is a player in the game"""
        if not self.is_game_active(channel_id):
            return False
        
        game_state = self.active_games[channel_id]
        return user_id in game_state['players']
    
    def start_investigation(self, channel_id, user_id):
        """Start the investigation phase - only case starter can begin"""
        if not self.is_game_active(channel_id):
            return {'status': 'no_game'}
        
        game_state = self.active_games[channel_id]
        
        # Check if user is the case starter
        if game_state['case_starter'] != user_id:
            return {'status': 'not_starter'}
        
        # Check if investigation already started
        if game_state['game_started']:
            return {'status': 'already_started'}
        
        # Need at least one player
        if len(game_state['players']) == 0:
            return {'status': 'no_players'}
        
        game_state['game_started'] = True
        return {'status': 'success'}
    
    def get_joined_players(self, channel_id):
        """Get list of joined player names"""
        if not self.is_game_active(channel_id):
            return []
        
        game_state = self.active_games[channel_id]
        return list(game_state['player_names'].values())
    
    def get_available_locations(self, channel_id):
        """Get list of available locations to search"""
        if not self.is_game_active(channel_id):
            return []
        
        game_state = self.active_games[channel_id]
        case_data = game_state['case_data']
        
        return [loc['name'] for loc in case_data['locations']]
    
    def get_available_suspects(self, channel_id):
        """Get list of available suspects to interview"""
        if not self.is_game_active(channel_id):
            return []
        
        game_state = self.active_games[channel_id]
        case_data = game_state['case_data']
        
        return [suspect['name'] for suspect in case_data['suspects']]
    
    def get_players(self, channel_id):
        """Get list of players in the game"""
        if not self.is_game_active(channel_id):
            return []
        
        game_state = self.active_games[channel_id]
        return list(game_state['players'])
    
    def search_location(self, channel_id, location_name, user_id):
        """Search a location for clues"""
        if not self.is_game_active(channel_id):
            return {'status': 'no_game'}
        
        game_state = self.active_games[channel_id]
        
        # Check if user is a player
        if user_id not in game_state['players']:
            return {'status': 'not_player'}
        
        # Check if game has started
        if not game_state['game_started']:
            return {'status': 'not_started'}
        
        game_state = self.active_games[channel_id]
        case_data = game_state['case_data']
        
        # Find the location (case-insensitive)
        location_data = None
        actual_location_name = None
        
        for loc in case_data['locations']:
            if loc['name'].lower() == location_name.lower():
                location_data = loc
                actual_location_name = loc['name']
                break
        
        if not location_data:
            return {'status': 'not_found'}
        
        # Check if already searched
        if actual_location_name in game_state['searched_locations']:
            return {'status': 'already_searched'}
        
        # Add to searched locations and store clue
        game_state['searched_locations'].add(actual_location_name)
        game_state['clues_found'][actual_location_name] = location_data['clue']
        
        return {
            'status': 'found',
            'location': actual_location_name,
            'clue': location_data['clue']
        }
    
    def interview_suspect(self, channel_id, suspect_name, user_id):
        """Interview a suspect"""
        if not self.is_game_active(channel_id):
            return {'status': 'no_game'}
        
        game_state = self.active_games[channel_id]
        
        # Check if user is a player
        if user_id not in game_state['players']:
            return {'status': 'not_player'}
        
        # Check if game has started
        if not game_state['game_started']:
            return {'status': 'not_started'}
        
        game_state = self.active_games[channel_id]
        case_data = game_state['case_data']
        
        # Find the suspect (case-insensitive)
        suspect_data = None
        actual_suspect_name = None
        
        for suspect in case_data['suspects']:
            if suspect['name'].lower() == suspect_name.lower():
                suspect_data = suspect
                actual_suspect_name = suspect['name']
                break
        
        if not suspect_data:
            return {'status': 'not_found'}
        
        # Check if already interviewed
        if actual_suspect_name in game_state['interviewed_suspects']:
            return {
                'status': 'already_interviewed',
                'suspect_info': suspect_data
            }
        
        # Add to interviewed suspects and store info
        game_state['interviewed_suspects'].add(actual_suspect_name)
        game_state['suspect_info'][actual_suspect_name] = suspect_data
        
        return {
            'status': 'interviewed',
            'suspect_info': suspect_data
        }
    
    def get_evidence(self, channel_id):
        """Get all evidence discovered so far"""
        if not self.is_game_active(channel_id):
            return {'status': 'no_game'}
        
        game_state = self.active_games[channel_id]
        
        return {
            'clues_found': game_state['clues_found'],
            'suspects_interviewed': game_state['suspect_info']
        }
    
    def make_accusation(self, channel_id, accused_suspect, user_id):
        """Make final accusation and end the game"""
        if not self.is_game_active(channel_id):
            return {'status': 'no_game'}
        
        game_state = self.active_games[channel_id]
        
        # Check if user is a player
        if user_id not in game_state['players']:
            return {'status': 'not_player'}
        
        # Check if game has started
        if not game_state['game_started']:
            return {'status': 'not_started'}
        
        game_state = self.active_games[channel_id]
        case_data = game_state['case_data']
        
        # Find the accused suspect (case-insensitive)
        suspect_exists = False
        actual_accused_name = None
        
        for suspect in case_data['suspects']:
            if suspect['name'].lower() == accused_suspect.lower():
                suspect_exists = True
                actual_accused_name = suspect['name']
                break
        
        if not suspect_exists:
            return {'status': 'invalid_suspect'}
        
        # Check if accusation is correct
        correct_killer = case_data['killer']
        is_correct = (actual_accused_name and correct_killer and 
                     actual_accused_name.lower() == correct_killer.lower())
        
        # End the game
        self.end_game(channel_id)
        
        return {
            'status': 'correct' if is_correct else 'incorrect',
            'accused': actual_accused_name,
            'case_data': case_data
        }
    
    def get_game_status(self, channel_id):
        """Get current game status and progress"""
        if not self.is_game_active(channel_id):
            return {'status': 'no_game'}
        
        game_state = self.active_games[channel_id]
        case_data = game_state['case_data']
        
        total_locations = len(case_data['locations'])
        total_suspects = len(case_data['suspects'])
        searched_count = len(game_state['searched_locations'])
        interviewed_count = len(game_state['interviewed_suspects'])
        
        return {
            'status': 'active',
            'case_name': game_state['case_name'],
            'progress': {
                'locations_searched': searched_count,
                'total_locations': total_locations,
                'suspects_interviewed': interviewed_count,
                'total_suspects': total_suspects,
                'total_evidence': searched_count + interviewed_count
            }
        }
