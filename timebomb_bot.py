"""
Time Bomb Discord Bot - A social deduction game
Players must find and accuse the defuser before they say the secret word
"""

import discord
from discord.ext import commands
import asyncio
import random
import json
from datetime import datetime, timedelta

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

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
            "accusations": {},  # user_id -> accused_user_id
            "votes": {},  # voting_id -> {accuser, accused, yes_votes, no_votes}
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
                # Villagers win - they found the defuser
                return {"type": "villagers_win", "reason": "defuser_found", "defuser": accused_id, "keyword": game_state["keyword"]}
            else:
                # Defuser wins - wrong accusation
                return {"type": "defuser_win", "reason": "wrong_accusation", "defuser": game_state["defuser"], "keyword": game_state["keyword"], "accused": accused_id}
        else:
            # Vote failed, game continues
            game_state["game_over"] = False
            return {"type": "vote_failed", "accused": accused_id}
    
    def end_game(self, channel_id):
        """End the current game"""
        if channel_id in self.active_games:
            del self.active_games[channel_id]

# Initialize game manager
game_manager = TimeBombGame()

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Time Bomb bot is ready and serving in {len(bot.guilds)} servers')

@bot.event
async def on_message(message):
    # Don't process bot's own messages
    if message.author == bot.user:
        return
    
    # Process commands first
    await bot.process_commands(message)
    
    # Process game messages
    if game_manager.is_game_active(message.channel.id):
        result = game_manager.process_message(message.channel.id, message.author.id, message.content)
        
        if result:
            if result["type"] == "keyword_said":
                embed = discord.Embed(
                    title="💣 BOMB DEFUSED!",
                    description=f'<@{result["defuser"]}> said the magic word: **{result["keyword"]}**',
                    color=0x00FF00
                )
                embed.add_field(name="🏆 Winner", value="Defuser", inline=True)
                await message.channel.send(embed=embed)
                game_manager.end_game(message.channel.id)
            
            elif result["type"] == "countdown_warning":
                await message.channel.send(f"💣 **Bomb explodes in {result['remaining']} messages!**")
            
            elif result["type"] == "timer_expired":
                embed = discord.Embed(
                    title="💥 BOMB EXPLODED!",
                    description="Time ran out! The keyword was never said.",
                    color=0xFF0000
                )
                game_state = game_manager.get_game_state(message.channel.id)
                embed.add_field(name="Secret Word", value=game_state["keyword"], inline=True)
                embed.add_field(name="Defuser Was", value=f'<@{game_state["defuser"]}>', inline=True)
                embed.add_field(name="🏆 Winners", value="Villagers", inline=True)
                await message.channel.send(embed=embed)
                game_manager.end_game(message.channel.id)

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
    result = game_manager.start_game(channel_id, players, timer_type, timer_value)
    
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
        value="• One player knows the defuse code\n• They must say it naturally in chat\n• Use `!sus @player` to accuse someone\n• Majority vote decides the outcome",
        inline=False
    )
    
    await ctx.send(embed=embed)

@bot.command(name='sus')
async def accuse_player(ctx, target: discord.Member):
    """Accuse a player of being the defuser"""
    channel_id = ctx.channel.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No time bomb game is running!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    result = game_manager.make_accusation(channel_id, ctx.author.id, target.id)
    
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
        value="Use `!vote yes` or `!vote no`\nMajority decides the outcome!",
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
            description="Use `!vote yes` or `!vote no`",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    result = game_manager.cast_vote(channel_id, ctx.author.id, choice.lower())
    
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
        game_manager.end_game(channel_id)
    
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
        game_manager.end_game(channel_id)
    
    elif result["type"] == "vote_failed":
        embed = discord.Embed(
            title="🚫 Accusation Rejected",
            description=f'<@{result["accused"]}> is safe... for now.',
            color=0xFFA500
        )
        embed.set_footer(text="Game continues...")
        await ctx.send(embed=embed)

@bot.command(name='status')
async def game_status(ctx):
    """Show current game status"""
    channel_id = ctx.channel.id
    
    if not game_manager.is_game_active(channel_id):
        embed = discord.Embed(
            title="❌ No Active Game",
            description="No time bomb game is running!\nUse `!startbomb` to begin.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return
    
    game_state = game_manager.get_game_state(channel_id)
    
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
    
    embed.set_footer(text="Use !sus @player to make accusations")
    await ctx.send(embed=embed)

@bot.command(name='bombhelp')
async def bomb_help(ctx):
    """Show game help"""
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
        value="`!startbomb [time] [type]` - Start game (30 messages/minutes default)\n`!sus @player` - Accuse someone\n`!vote yes/no` - Vote on accusations\n`!status` - Check game status",
        inline=False
    )
    
    embed.add_field(
        name="🏆 Win Conditions",
        value="**Defuser Wins:** Say keyword without being caught\n**Villagers Win:** Catch defuser or time runs out",
        inline=False
    )
    
    embed.set_footer(text="Have fun and be creative with your conversations!")
    await ctx.send(embed=embed)

# Run the bot
if __name__ == "__main__":
    import os
    token = os.getenv('DISCORD_BOT_TOKEN')
    if token:
        bot.run(token)
    else:
        print("Error: DISCORD_BOT_TOKEN environment variable not found!")