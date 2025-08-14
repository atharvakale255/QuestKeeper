import discord
from discord.ext import commands
import os
import asyncio
import random
from datetime import datetime, timedelta
from game_manager import GameManager
from case_loader import CaseLoader

# Discord bot setup
intents = discord.Intents.default()
intents.message_content = True
# Remove the default help command so we can create our own
bot = commands.Bot(command_prefix='=', intents=intents, help_command=None)

# Initialize game components
case_loader = CaseLoader()
game_manager = GameManager()

class TimeBombGame:
    def __init__(self):
        self.active_games = {}  # channel_id -> game_state
        self.word_list = [
            "banana", "elevator", "penguin", "coffee", "rainbow", "wizard", "dragon",
            "pizza", "butterfly", "guitar", "ocean", "mountain", "chocolate", "thunder",
            "spaceship", "castle", "dinosaur", "treasure", "robot", "unicorn", "jungle",
            "festival", "galaxy", "volcano", "crystal", "phoenix", "tornado", "submarine",
            "carnival", "magician", "adventure", "mystery", "journey", "paradise", "legend"
        ]
    
    def start_game(self, channel_id, players, timer_type, timer_value):
        """Start a new time bomb game"""
        if len(players) < 3:
            return {"status": "error", "message": "Need at least 3 players to start!"}
        
        if channel_id in self.active_games:
            return {"status": "error", "message": "Game already running in this channel!"}
        
        # Pick random defuser and keyword
        defuser = random.choice(players)
        keyword = random.choice(self.word_list)
        
        # Set timer
        if timer_type == "messages":
            countdown = timer_value
            timer_end = None
        else:  # time-based
            countdown = None
            timer_end = datetime.now() + timedelta(minutes=timer_value)
        
        game_state = {
            "channel_id": channel_id,
            "players": set(players),
            "defuser": defuser,
            "keyword": keyword,
            "timer_type": timer_type,
            "timer_value": timer_value,
            "countdown": countdown,
            "timer_end": timer_end,
            "message_count": 0,
            "started_at": datetime.now(),
            "accusations": {},
            "votes": {},
            "active_vote": None,
            "keyword_said": False,
            "game_over": False
        }
        
        self.active_games[channel_id] = game_state
        return {"status": "success", "defuser": defuser, "keyword": keyword, "game_state": game_state}
    
    def is_game_active(self, channel_id):
        """Check if game is active in channel"""
        return channel_id in self.active_games and not self.active_games[channel_id]["game_over"]
    
    def get_game_state(self, channel_id):
        """Get current game state"""
        return self.active_games.get(channel_id)
    
    def process_message(self, channel_id, user_id, message_content):
        """Process a message and check for keyword/timer updates"""
        if not self.is_game_active(channel_id):
            return None
        
        game_state = self.active_games[channel_id]
        
        # Don't count bot messages
        if user_id == bot.user.id:
            return None
        
        # Increment message count for message-based timer
        if game_state["timer_type"] == "messages":
            game_state["message_count"] += 1
            game_state["countdown"] -= 1
        
        # Check if defuser said the keyword
        if user_id == game_state["defuser"] and game_state["keyword"].lower() in message_content.lower():
            game_state["keyword_said"] = True
            return {"type": "keyword_said", "defuser": game_state["defuser"], "keyword": game_state["keyword"]}
        
        # Check timer expiry
        result = self.check_timer(channel_id)
        if result:
            return result
        
        # Return countdown warning if needed
        if game_state["timer_type"] == "messages":
            remaining = game_state["countdown"]
            if remaining in [20, 10, 5, 3, 2, 1]:
                return {"type": "countdown_warning", "remaining": remaining}
        
        return None
    
    def check_timer(self, channel_id):
        """Check if timer has expired"""
        if not self.is_game_active(channel_id):
            return None
        
        game_state = self.active_games[channel_id]
        
        if game_state["timer_type"] == "messages":
            if game_state["countdown"] <= 0:
                game_state["game_over"] = True
                return {"type": "timer_expired", "reason": "messages"}
        else:  # time-based
            if datetime.now() >= game_state["timer_end"]:
                game_state["game_over"] = True
                return {"type": "timer_expired", "reason": "time"}
        
        return None
    
    def make_accusation(self, channel_id, accuser_id, accused_id):
        """Make an accusation against a player"""
        if not self.is_game_active(channel_id):
            return {"status": "error", "message": "No active game!"}
        
        game_state = self.active_games[channel_id]
        
        if accuser_id not in game_state["players"]:
            return {"status": "error", "message": "You're not in this game!"}
        
        if accused_id not in game_state["players"]:
            return {"status": "error", "message": "That player isn't in this game!"}
        
        if accuser_id == accused_id:
            return {"status": "error", "message": "You can't accuse yourself!"}
        
        if game_state["active_vote"]:
            return {"status": "error", "message": "Voting already in progress!"}
        
        # Start voting
        vote_id = f"{accuser_id}_{accused_id}_{datetime.now().timestamp()}"
        game_state["active_vote"] = vote_id
        game_state["votes"][vote_id] = {
            "accuser": accuser_id,
            "accused": accused_id,
            "yes_votes": set(),
            "no_votes": set(),
            "started_at": datetime.now()
        }
        
        return {"status": "success", "vote_id": vote_id}
    
    def cast_vote(self, channel_id, voter_id, vote_choice):
        """Cast a vote in active accusation"""
        if not self.is_game_active(channel_id):
            return {"status": "error", "message": "No active game!"}
        
        game_state = self.active_games[channel_id]
        
        if not game_state["active_vote"]:
            return {"status": "error", "message": "No active vote!"}
        
        if voter_id not in game_state["players"]:
            return {"status": "error", "message": "You're not in this game!"}
        
        vote_data = game_state["votes"][game_state["active_vote"]]
        
        # Remove from opposite vote if exists
        if vote_choice == "yes":
            vote_data["no_votes"].discard(voter_id)
            vote_data["yes_votes"].add(voter_id)
        else:
            vote_data["yes_votes"].discard(voter_id)
            vote_data["no_votes"].add(voter_id)
        
        # Check if majority reached
        total_players = len(game_state["players"])
        majority_needed = (total_players // 2) + 1
        
        yes_count = len(vote_data["yes_votes"])
        no_count = len(vote_data["no_votes"])
        
        if yes_count >= majority_needed:
            return self.resolve_vote(channel_id, True)
        elif no_count >= majority_needed:
            return self.resolve_vote(channel_id, False)
        
        return {"status": "success", "yes_count": yes_count, "no_count": no_count, "majority_needed": majority_needed}
    
    def resolve_vote(self, channel_id, accusation_passed):
        """Resolve the current vote"""
        game_state = self.active_games[channel_id]
        vote_data = game_state["votes"][game_state["active_vote"]]
        
        accused_id = vote_data["accused"]
        is_defuser = (accused_id == game_state["defuser"])
        
        game_state["game_over"] = True
        game_state["active_vote"] = None
        
        if accusation_passed:
            if is_defuser:
                return {"type": "villagers_win", "reason": "defuser_found", "defuser": accused_id, "keyword": game_state["keyword"]}
            else:
                return {"type": "defuser_win", "reason": "wrong_accusation", "defuser": game_state["defuser"], "keyword": game_state["keyword"], "accused": accused_id}
        else:
            game_state["game_over"] = False
            return {"type": "vote_failed", "accused": accused_id}
    
    def end_game(self, channel_id):
        """End the current game"""
        if channel_id in self.active_games:
            del self.active_games[channel_id]

# Initialize bomb game manager
bomb_manager = TimeBombGame()

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is ready and serving in {len(bot.guilds)} servers')
    # Load all cases from the /cases folder
    case_loader.load_cases()
    print(f'Loaded {len(case_loader.cases)} murder mystery cases')

@bot.event
async def on_message(message):
    # Don't process bot's own messages
    if message.author == bot.user:
        return
    
    # Process commands first
    await bot.process_commands(message)
    
    # Process bomb game messages
    if bomb_manager.is_game_active(message.channel.id):
        result = bomb_manager.process_message(message.channel.id, message.author.id, message.content)
        
        if result:
            if result["type"] == "keyword_said":
                embed = discord.Embed(
                    title="💣 BOMB DEFUSED!",
                    description=f'<@{result["defuser"]}> said the magic word: **{result["keyword"]}**',
                    color=0x00FF00
                )
                embed.add_field(name="🏆 Winner", value="Defuser", inline=True)
                await message.channel.send(embed=embed)
                bomb_manager.end_game(message.channel.id)
            
            elif result["type"] == "countdown_warning":
                await message.channel.send(f"💣 **Bomb explodes in {result['remaining']} messages!**")
            
            elif result["type"] == "timer_expired":
                embed = discord.Embed(
                    title="💥 BOMB EXPLODED!",
                    description="Time ran out! The keyword was never said.",
                    color=0xFF0000
                )
                game_state = bomb_manager.get_game_state(message.channel.id)
                embed.add_field(name="Secret Word", value=game_state["keyword"], inline=True)
                embed.add_field(name="Defuser Was", value=f'<@{game_state["defuser"]}>', inline=True)
                embed.add_field(name="🏆 Winners", value="Villagers", inline=True)
                await message.channel.send(embed=embed)
                bomb_manager.end_game(message.channel.id)

@bot.command(name='help')
async def help_command(ctx):
    """Display all available commands"""
    embed = discord.Embed(
        title="🎮 Multi-Game Discord Bot",
        description="Play Murder Mystery and Time Bomb games!",
        color=0x8B0000
    )
    
    embed.add_field(
        name="🔍 Murder Mystery Commands",
        value="""
        `=listcases` - Show all available cases
        `=startcase <case_name>` - Start a mystery case
        `=join` - Join the current case as a detective
        `=begin` - Start the investigation (after players join)
        `=search <location>` - Search a location for clues
        `=talk <suspect>` - Interview a suspect
        `=evidence` - View all discovered evidence
        `=accuse <suspect>` - Make your final accusation
        """,
        inline=False
    )
    
    embed.add_field(
        name="💣 Time Bomb Commands",
        value="""
        `=startbomb [time] [type]` - Start bomb game (30 messages/minutes default)
        `=sus @player` - Accuse someone of being the defuser
        `=vote yes/no` - Vote on accusations
        `=bombstatus` - Check bomb game status
        `=bombhelp` - Time bomb game rules
        """,
        inline=False
    )
    
    embed.add_field(
        name="How to Play",
        value="🔸 Start a case with `=startcase`\n🔸 Join the case with `=join`\n🔸 Begin investigating with `=begin`\n🔸 Search locations and talk to suspects\n🔸 Work together to solve the mystery!",
        inline=False
    )
    
    embed.set_footer(text="Good luck, detective!")
    await ctx.send(embed=embed)

@bot.command(name='listcases')
async def list_cases(ctx):
    """List all available murder mystery cases"""
    if not case_loader.cases:
        embed = discord.Embed(
            title="❌ No Cases Available",
            description="No murder mystery cases are currently loaded.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    embed = discord.Embed(
        title="📋 Available Murder Mystery Cases",
        description="Choose a case to investigate:",
        color=0x4169E1
    )
    
    for case_name in case_loader.cases.keys():
        case_data = case_loader.cases[case_name]
        embed.add_field(
            name=f"🔍 {case_name}",
            value=case_data.get('intro', 'No description available')[:100] + "...",
            inline=False
        )
    
    embed.set_footer(text="Use =startcase <case_name> to begin investigating!")
    await ctx.send(embed=embed)

@bot.command(name='startcase')
async def start_case(ctx, *, case_name=None):
    """Start a murder mystery case"""
    if not case_name:
        embed = discord.Embed(
            title="❌ Missing Case Name",
            description="Please specify which case to start.\nUse `=listcases` to see available options.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    # Check if case exists
    if case_name not in case_loader.cases:
        embed = discord.Embed(
            title="❌ Case Not Found",
            description=f"Case '{case_name}' doesn't exist.\nUse `=listcases` to see available cases.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    # Start the game for this channel
    channel_id = ctx.channel.id
    success = game_manager.start_game(channel_id, case_name, case_loader.cases[case_name], ctx.author.id)
    
    if not success:
        embed = discord.Embed(
            title="⚠️ Game Already Active",
            description=f"A game is already running in this channel.\nUse `=accuse` to end the current game first.",
            color=0xFFA500
        )
        await ctx.send(embed=embed)
        return
    
    case_data = case_loader.cases[case_name]
    embed = discord.Embed(
        title=f"🔍 Case: {case_data['case_name']}",
        description=case_data['intro'],
        color=0x8B0000
    )
    
    # Show available suspects
    suspects = [suspect['name'] for suspect in case_data['suspects']]
    embed.add_field(
        name="👥 Suspects",
        value=", ".join(suspects),
        inline=False
    )
    
    # Show available locations
    locations = [location['name'] for location in case_data['locations']]
    embed.add_field(
        name="📍 Locations to Investigate",
        value=", ".join(locations),
        inline=False
    )
    
    embed.add_field(
        name="🎯 Next Steps",
        value="Use `=join` to join as a detective, then `=begin` to start investigating!",
        inline=False
    )
    
    embed.set_footer(text="Waiting for detectives to join...")
    await ctx.send(embed=embed)

@bot.command(name='join')
async def join_game(ctx):
    """Join the current mystery case as a detective"""
    channel_id = ctx.channel.id
    user_id = ctx.author.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Case",
            description="No case is currently set up in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    if game_manager.is_player(channel_id, user_id):
        embed = discord.Embed(
            title="⚠️ Already Joined",
            description=f"{ctx.author.display_name}, you're already part of this investigation!",
            color=0xFFA500
        )
        await ctx.send(embed=embed)
        return
    
    success = game_manager.add_player(channel_id, user_id, ctx.author.display_name)
    if not success:
        embed = discord.Embed(
            title="❌ Can't Join",
            description="The investigation has already started. You can't join mid-case!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    joined_players = game_manager.get_joined_players(channel_id)
    embed = discord.Embed(
        title="✅ Detective Joined!",
        description=f"{ctx.author.display_name} joined the investigation team!",
        color=0x00FF00
    )
    embed.add_field(
        name="👥 Current Detectives",
        value=", ".join(joined_players) if joined_players else "No detectives yet",
        inline=False
    )
    embed.add_field(
        name="🚀 Ready to Start?",
        value="Use `=begin` to start investigating when everyone has joined!",
        inline=False
    )
    await ctx.send(embed=embed)

@bot.command(name='begin')
async def begin_investigation(ctx):
    """Start the investigation phase"""
    channel_id = ctx.channel.id
    user_id = ctx.author.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Case",
            description="No case is currently set up in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    if not game_manager.is_player(channel_id, user_id):
        embed = discord.Embed(
            title="❌ Not a Detective",
            description="Only detectives who joined with `=join` can start the investigation!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    result = game_manager.start_investigation(channel_id, user_id)
    
    if result['status'] == 'no_game':
        embed = discord.Embed(
            title="❌ No Active Case",
            description="No case is currently set up in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    elif result['status'] == 'not_starter':
        embed = discord.Embed(
            title="❌ Not Case Owner",
            description="Only the person who started the case can begin the investigation!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    elif result['status'] == 'already_started':
        embed = discord.Embed(
            title="⚠️ Already Started",
            description="The investigation has already begun! Use investigation commands to continue.",
            color=0xFFA500
        )
        await ctx.send(embed=embed)
        return
    elif result['status'] == 'no_players':
        embed = discord.Embed(
            title="❌ No Detectives",
            description="At least one detective must join before starting!\nUse `=join` to join the investigation.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    # Get case info and show available options
    case_data = game_manager.active_games[channel_id]['case_data']
    suspects = game_manager.get_available_suspects(channel_id)
    locations = game_manager.get_available_locations(channel_id)
    joined_players = game_manager.get_joined_players(channel_id)
    
    embed = discord.Embed(
        title="🔍 Investigation Started!",
        description=f"The investigation is now underway. Good luck, detectives!\n\n**Active Detectives:** {', '.join(joined_players)}",
        color=0x00FF00
    )
    
    embed.add_field(
        name="👥 Suspects to Interview",
        value=", ".join(suspects),
        inline=False
    )
    
    embed.add_field(
        name="📍 Locations to Search",
        value=", ".join(locations),
        inline=False
    )
    
    embed.add_field(
        name="🔍 Available Commands",
        value="`=search <location>` - Search for clues\n`=talk <suspect>` - Interview suspects\n`=evidence` - Review findings\n`=accuse <suspect>` - Make final accusation",
        inline=False
    )
    
    embed.set_footer(text="Work together to solve the mystery!")
    await ctx.send(embed=embed)

@bot.command(name='search')
async def search_location(ctx, *, location=None):
    """Search a location for clues"""
    channel_id = ctx.channel.id
    user_id = ctx.author.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No murder mystery is currently running in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    if not location:
        available_locations = game_manager.get_available_locations(channel_id)
        embed = discord.Embed(
            title="❌ Missing Location",
            description="Please specify which location to search.",
            color=0xFF0000
        )
        if available_locations:
            embed.add_field(
                name="📍 Available Locations",
                value=", ".join(available_locations),
                inline=False
            )
            embed.add_field(
                name="Example",
                value=f"`=search {available_locations[0]}`",
                inline=False
            )
        await ctx.send(embed=embed)
        return
    
    result = game_manager.search_location(channel_id, location, user_id)
    
    if result['status'] == 'not_player':
        embed = discord.Embed(
            title="❌ Not a Detective",
            description="Only detectives who joined with `=join` can search locations!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
    elif result['status'] == 'not_started':
        embed = discord.Embed(
            title="❌ Investigation Not Started",
            description="The investigation hasn't started yet! Use `=begin` to start.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
    elif result['status'] == 'not_found':
        available_locations = game_manager.get_available_locations(channel_id)
        embed = discord.Embed(
            title="❌ Location Not Found",
            description=f"'{location}' is not a valid location in this case.",
            color=0xFF0000
        )
        if available_locations:
            embed.add_field(
                name="📍 Available Locations",
                value=", ".join(available_locations),
                inline=False
            )
        await ctx.send(embed=embed)
    elif result['status'] == 'already_searched':
        embed = discord.Embed(
            title="🔍 Already Searched",
            description=f"You've already thoroughly searched '{location}' and found all available clues.",
            color=0xFFA500
        )
        await ctx.send(embed=embed)
    elif result['status'] == 'found':
        embed = discord.Embed(
            title=f"🔍 Clue Found at {location.title()}!",
            description=result['clue'],
            color=0x00FF00
        )
        embed.add_field(
            name="🎉 Discovery",
            value=f"{ctx.author.display_name} found this clue for the team!",
            inline=False
        )
        embed.set_footer(text="Use =evidence to review all discoveries")
        await ctx.send(embed=embed)

@bot.command(name='talk')
async def talk_to_suspect(ctx, *, suspect=None):
    """Interview a suspect"""
    channel_id = ctx.channel.id
    user_id = ctx.author.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No murder mystery is currently running in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    if not suspect:
        available_suspects = game_manager.get_available_suspects(channel_id)
        embed = discord.Embed(
            title="❌ Missing Suspect Name",
            description="Please specify which suspect to interview.",
            color=0xFF0000
        )
        if available_suspects:
            embed.add_field(
                name="👥 Available Suspects",
                value=", ".join(available_suspects),
                inline=False
            )
            embed.add_field(
                name="Example",
                value=f"`=talk {available_suspects[0]}`",
                inline=False
            )
        await ctx.send(embed=embed)
        return
    
    result = game_manager.interview_suspect(channel_id, suspect, user_id)
    
    if result['status'] == 'not_player':
        embed = discord.Embed(
            title="❌ Not a Detective",
            description="Only detectives who joined with `=join` can interview suspects!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
    elif result['status'] == 'not_started':
        embed = discord.Embed(
            title="❌ Investigation Not Started",
            description="The investigation hasn't started yet! Use `=begin` to start.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
    elif result['status'] == 'not_found':
        available_suspects = game_manager.get_available_suspects(channel_id)
        embed = discord.Embed(
            title="❌ Suspect Not Found",
            description=f"'{suspect}' is not a suspect in this case.",
            color=0xFF0000
        )
        if available_suspects:
            embed.add_field(
                name="👥 Available Suspects",
                value=", ".join(available_suspects),
                inline=False
            )
        await ctx.send(embed=embed)
    elif result['status'] == 'already_interviewed':
        suspect_data = result['suspect_info']
        embed = discord.Embed(
            title=f"💬 {suspect_data['name']} (Already Interviewed)",
            description="You've already spoken with this suspect extensively.",
            color=0xFFA500
        )
        embed.add_field(name="🕵️ Alibi", value=suspect_data['alibi'], inline=False)
        embed.add_field(name="💰 Motive", value=suspect_data['motive'], inline=False)
        embed.add_field(name="😠 Behavior", value=suspect_data['behavior'], inline=False)
        embed.add_field(name="🔍 Evidence", value=suspect_data['clue'], inline=False)
        await ctx.send(embed=embed)
    elif result['status'] == 'interviewed':
        suspect_data = result['suspect_info']
        embed = discord.Embed(
            title=f"💬 Interview with {suspect_data['name']}",
            description=f"{ctx.author.display_name} conducted this interview for the team!",
            color=0x4169E1
        )
        embed.add_field(name="🕵️ Alibi", value=suspect_data['alibi'], inline=False)
        embed.add_field(name="💰 Motive", value=suspect_data['motive'], inline=False)
        embed.add_field(name="😠 Behavior", value=suspect_data['behavior'], inline=False)
        embed.add_field(name="🔍 Evidence Found", value=suspect_data['clue'], inline=False)
        embed.set_footer(text="Use =evidence to review all discoveries")
        await ctx.send(embed=embed)

@bot.command(name='evidence')
async def show_evidence(ctx):
    """Display all discovered evidence"""
    channel_id = ctx.channel.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No murder mystery is currently running in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    evidence = game_manager.get_evidence(channel_id)
    
    if not evidence['clues_found'] and not evidence['suspects_interviewed']:
        embed = discord.Embed(
            title="📝 Evidence Log - Empty",
            description="No evidence has been discovered yet.\nStart investigating with `=search` and `=talk` commands!",
            color=0x808080
        )
        await ctx.send(embed=embed)
        return
    
    embed = discord.Embed(
        title="📝 Evidence Log",
        description="All discoveries made by the team:",
        color=0x4169E1
    )
    
    if evidence['clues_found']:
        clue_text = ""
        for location, clue in evidence['clues_found'].items():
            clue_text += f"**{location}**: {clue}\n\n"
        embed.add_field(name="🔍 Location Clues", value=clue_text, inline=False)
    
    if evidence['suspects_interviewed']:
        suspect_text = ""
        for name, info in evidence['suspects_interviewed'].items():
            suspect_text += f"**{name}**: {info['clue']}\n"
        embed.add_field(name="💬 Suspect Evidence", value=suspect_text, inline=False)
    
    total_evidence = len(evidence['clues_found']) + len(evidence['suspects_interviewed'])
    embed.set_footer(text=f"Total evidence pieces: {total_evidence}")
    
    await ctx.send(embed=embed)

@bot.command(name='accuse')
async def accuse_suspect(ctx, *, suspect=None):
    """Make final accusation and end the game"""
    channel_id = ctx.channel.id
    user_id = ctx.author.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No murder mystery is currently running in this channel.\nUse `=startcase <case_name>` to begin!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    if not suspect:
        available_suspects = game_manager.get_available_suspects(channel_id)
        embed = discord.Embed(
            title="❌ Missing Suspect Name",
            description="Please specify which suspect you're accusing.",
            color=0xFF0000
        )
        if available_suspects:
            embed.add_field(
                name="👥 Available Suspects",
                value=", ".join(available_suspects),
                inline=False
            )
            embed.add_field(
                name="Example",
                value=f"`=accuse {available_suspects[0]}`",
                inline=False
            )
        await ctx.send(embed=embed)
        return
    
    result = game_manager.make_accusation(channel_id, suspect, user_id)
    
    if result['status'] == 'not_player':
        embed = discord.Embed(
            title="❌ Not a Detective",
            description="Only detectives who joined with `=join` can make accusations!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    elif result['status'] == 'not_started':
        embed = discord.Embed(
            title="❌ Investigation Not Started",
            description="The investigation hasn't started yet! Use `=begin` to start.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    elif result['status'] == 'invalid_suspect':
        available_suspects = game_manager.get_available_suspects(channel_id)
        embed = discord.Embed(
            title="❌ Invalid Accusation",
            description=f"'{suspect}' is not a valid suspect in this case.",
            color=0xFF0000
        )
        if available_suspects:
            embed.add_field(
                name="👥 Available Suspects",
                value=", ".join(available_suspects),
                inline=False
            )
        await ctx.send(embed=embed)
        return
    
    # Game has ended, show results
    case_data = result['case_data']
    
    if result['status'] == 'correct':
        embed = discord.Embed(
            title="🎉 CASE SOLVED!",
            description=f"Congratulations! You correctly identified **{case_data['killer']}** as the murderer!",
            color=0x00FF00
        )
        embed.add_field(
            name="🔍 The Solution",
            value=case_data['solution'],
            inline=False
        )
        embed.add_field(
            name="👏 Team Success",
            value=f"Great detective work by {ctx.author.display_name} and the team!",
            inline=False
        )
    else:
        embed = discord.Embed(
            title="❌ Case Unsolved",
            description=f"Unfortunately, **{suspect}** was not the murderer.\nThe real killer was **{case_data['killer']}**.",
            color=0xFF0000
        )
        embed.add_field(
            name="🔍 The Real Solution",
            value=case_data['solution'],
            inline=False
        )
        embed.add_field(
            name="🎯 Better Luck Next Time",
            value="Don't worry - you can try this case again or start a new one!",
            inline=False
        )
    
    embed.add_field(
        name="🔄 Play Again",
        value="Use `=listcases` to see available mysteries and `=startcase` to begin a new investigation!",
        inline=False
    )
    
    await ctx.send(embed=embed)

# Time Bomb Game Commands

@bot.command(name='startbomb')
async def start_bomb(ctx, timer_value: int = 30, timer_type: str = "messages"):
    """Start a time bomb game"""
    channel_id = ctx.channel.id
    
    if timer_type not in ["messages", "minutes"]:
        embed = discord.Embed(
            title="❌ Invalid Timer Type",
            description="Timer type must be 'messages' or 'minutes'",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    # Wait for players to join
    embed = discord.Embed(
        title="💣 Time Bomb Game Starting!",
        description="React with 💣 to join the game!\n\nNeed at least 3 players.",
        color=0xFF6B00
    )
    embed.add_field(name="Timer", value=f"{timer_value} {timer_type}", inline=True)
    embed.set_footer(text="Game will start in 30 seconds or when enough players join")
    
    message = await ctx.send(embed=embed)
    await message.add_reaction('💣')
    
    # Wait for reactions
    await asyncio.sleep(30)
    
    # Get fresh message to see reactions
    message = await ctx.channel.fetch_message(message.id)
    players = []
    
    for reaction in message.reactions:
        if str(reaction.emoji) == '💣':
            async for user in reaction.users():
                if not user.bot:
                    players.append(user.id)
    
    # Start game
    result = bomb_manager.start_game(channel_id, players, timer_type, timer_value)
    
    if result["status"] == "error":
        embed = discord.Embed(
            title="❌ Cannot Start Game",
            description=result["message"],
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    # Send defuser DM
    defuser_user = bot.get_user(result["defuser"])
    if defuser_user:
        dm_embed = discord.Embed(
            title="🎯 You are the Defuser!",
            description=f'Your secret word is: **{result["keyword"]}**',
            color=0x00FF00
        )
        dm_embed.add_field(
            name="Mission",
            value="Say this word naturally in conversation before the bomb explodes!\nDon't be too obvious - if they guess you're the defuser, you lose!",
            inline=False
        )
        try:
            await defuser_user.send(embed=dm_embed)
        except:
            pass  # User might have DMs disabled
    
    # Announce game start
    player_mentions = [f'<@{pid}>' for pid in players]
    embed = discord.Embed(
        title="💣 BOMB ACTIVATED!",
        description="A bomb is hidden in this chat! Someone knows how to defuse it...",
        color=0xFF0000
    )
    embed.add_field(name="Players", value=", ".join(player_mentions), inline=False)
    embed.add_field(name="Timer", value=f"{timer_value} {timer_type}", inline=True)
    embed.add_field(
        name="How to Play",
        value="• One player knows the defuse code\n• They must say it naturally in chat\n• Use `=sus @player` to accuse someone\n• Majority vote decides the outcome",
        inline=False
    )
    
    await ctx.send(embed=embed)

@bot.command(name='sus')
async def accuse_player(ctx, target: discord.Member):
    """Accuse a player of being the defuser"""
    channel_id = ctx.channel.id
    
    if not bomb_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No time bomb game is running!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    result = bomb_manager.make_accusation(channel_id, ctx.author.id, target.id)
    
    if result["status"] == "error":
        embed = discord.Embed(
            title="❌ Cannot Accuse",
            description=result["message"],
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    # Start vote
    embed = discord.Embed(
        title="🤔 Accusation Made!",
        description=f'{ctx.author.mention} suspects {target.mention} is the defuser!',
        color=0xFFFF00
    )
    embed.add_field(
        name="Vote Now!",
        value="Use `=vote yes` or `=vote no`\nMajority decides the outcome!",
        inline=False
    )
    embed.set_footer(text="Voting in progress...")
    
    await ctx.send(embed=embed)

@bot.command(name='vote')
async def cast_vote(ctx, choice: str):
    """Vote on an active accusation"""
    channel_id = ctx.channel.id
    
    if choice.lower() not in ["yes", "no"]:
        embed = discord.Embed(
            title="❌ Invalid Vote",
            description="Use `=vote yes` or `=vote no`",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    result = bomb_manager.cast_vote(channel_id, ctx.author.id, choice.lower())
    
    if result["status"] == "error":
        embed = discord.Embed(
            title="❌ Cannot Vote",
            description=result["message"],
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    if result["status"] == "success" and "yes_count" in result:
        # Vote cast successfully, show current tally
        embed = discord.Embed(
            title="🗳️ Vote Recorded",
            description=f'{ctx.author.mention} voted **{choice.upper()}**',
            color=0x00BFFF
        )
        embed.add_field(
            name="Current Tally",
            value=f"Yes: {result['yes_count']} | No: {result['no_count']}\nNeed {result['majority_needed']} for majority",
            inline=False
        )
        await ctx.send(embed=embed)
        return
    
    # Handle vote resolution
    if result["type"] == "villagers_win":
        embed = discord.Embed(
            title="🎉 VILLAGERS WIN!",
            description=f'<@{result["defuser"]}> was caught red-handed!',
            color=0x00FF00
        )
        embed.add_field(name="Secret Word Was", value=result["keyword"], inline=True)
        embed.add_field(name="🏆 Winners", value="Villagers", inline=True)
        await ctx.send(embed=embed)
        bomb_manager.end_game(channel_id)
    
    elif result["type"] == "defuser_win":
        embed = discord.Embed(
            title="💣 DEFUSER WINS!",
            description=f'Wrong accusation! <@{result["accused"]}> was innocent!',
            color=0xFF0000
        )
        embed.add_field(name="Real Defuser", value=f'<@{result["defuser"]}>', inline=True)
        embed.add_field(name="Secret Word Was", value=result["keyword"], inline=True)
        embed.add_field(name="🏆 Winner", value="Defuser", inline=True)
        await ctx.send(embed=embed)
        bomb_manager.end_game(channel_id)
    
    elif result["type"] == "vote_failed":
        embed = discord.Embed(
            title="🚫 Accusation Rejected",
            description=f'<@{result["accused"]}> is safe... for now.',
            color=0xFFA500
        )
        embed.set_footer(text="Game continues...")
        await ctx.send(embed=embed)

@bot.command(name='bombstatus')
async def bomb_status(ctx):
    """Show current bomb game status"""
    channel_id = ctx.channel.id
    
    if not bomb_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No time bomb game is running!\nUse `=startbomb` to begin.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    game_state = bomb_manager.get_game_state(channel_id)
    
    embed = discord.Embed(
        title="💣 Game Status",
        description="Time bomb is active!",
        color=0xFF6B00
    )
    
    # Timer info
    if game_state["timer_type"] == "messages":
        embed.add_field(
            name="⏰ Timer",
            value=f"{game_state['countdown']} messages remaining",
            inline=True
        )
    else:
        remaining = game_state["timer_end"] - datetime.now()
        minutes = int(remaining.total_seconds() / 60)
        embed.add_field(
            name="⏰ Timer",
            value=f"{minutes} minutes remaining",
            inline=True
        )
    
    # Player count
    embed.add_field(
        name="👥 Players",
        value=f"{len(game_state['players'])} players",
        inline=True
    )
    
    # Active vote
    if game_state["active_vote"]:
        vote_data = game_state["votes"][game_state["active_vote"]]
        embed.add_field(
            name="🗳️ Active Vote",
            value=f'Accusing <@{vote_data["accused"]}>\nYes: {len(vote_data["yes_votes"])} | No: {len(vote_data["no_votes"])}',
            inline=False
        )
    
    embed.set_footer(text="Use =sus @player to make accusations")
    await ctx.send(embed=embed)

@bot.command(name='bombhelp')
async def bomb_help(ctx):
    """Show time bomb game help"""
    embed = discord.Embed(
        title="💣 Time Bomb Game - How to Play",
        description="A social deduction game where one player must defuse a bomb!",
        color=0xFF6B00
    )
    
    embed.add_field(
        name="🎯 Objective",
        value="**Defuser:** Say your secret word naturally before time runs out\n**Villagers:** Find and vote out the defuser",
        inline=False
    )
    
    embed.add_field(
        name="🎮 Commands",
        value="`=startbomb [time] [type]` - Start game (30 messages/minutes default)\n`=sus @player` - Accuse someone\n`=vote yes/no` - Vote on accusations\n`=bombstatus` - Check game status",
        inline=False
    )
    
    embed.add_field(
        name="🏆 Win Conditions",
        value="**Defuser Wins:** Say keyword without being caught\n**Villagers Win:** Catch defuser or time runs out",
        inline=False
    )
    
    embed.set_footer(text="Have fun and be creative with your conversations!")
    await ctx.send(embed=embed)

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors gracefully"""
    if isinstance(error, commands.CommandNotFound):
        embed = discord.Embed(
            title="❓ Unknown Command",
            description="That command doesn't exist. Use `=help` to see all available commands.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Missing Information",
            description=f"You're missing some required information for this command. Use `=help` for guidance.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
    else:
        embed = discord.Embed(
            title="⚠️ Something Went Wrong",
            description="An unexpected error occurred. Please try again.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        print(f"Unhandled error: {error}")

from keep_alive import keep_alive

if __name__ == "__main__":
    # Start keep-alive server first
    keep_alive()
    print("Keep-alive server started")
    
    # Get bot token from environment variable
    TOKEN = os.getenv("DISCORD_BOT_TOKEN")
    
    if not TOKEN:
        print("ERROR: DISCORD_BOT_TOKEN environment variable not set!")
        print("Please set your Discord bot token as an environment variable:")
        print("export DISCORD_BOT_TOKEN='your_token_here'")
        exit(1)
    
    try:
        bot.run(TOKEN)
    except discord.LoginFailure:
        print("ERROR: Invalid Discord bot token!")
        print("Please check your DISCORD_BOT_TOKEN environment variable.")
    except Exception as e:
        print(f"ERROR: Failed to start bot: {e}")
