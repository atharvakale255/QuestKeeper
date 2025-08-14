import discord
from discord.ext import commands
import os
import asyncio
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

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is ready and serving in {len(bot.guilds)} servers')
    # Load all cases from the /cases folder
    case_loader.load_cases()
    print(f'Loaded {len(case_loader.cases)} murder mystery cases')

@bot.command(name='help')
async def help_command(ctx):
    """Display all available commands"""
    embed = discord.Embed(
        title="🔍 Murder Mystery Bot Commands",
        description="Work together to solve murder mysteries!",
        color=0x8B0000
    )
    
    embed.add_field(
        name="Game Commands",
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

if __name__ == "__main__":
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
