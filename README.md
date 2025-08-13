# Discord Murder Mystery Bot

A cooperative Discord bot that lets you and your friends solve murder mysteries together! Work as a team to gather clues, interview suspects, and solve cases.

## Features

- 🔍 **Cooperative Gameplay**: All players in a channel share the same game session
- 📋 **Multiple Cases**: Load unlimited murder mysteries from JSON files
- 🕵️ **Investigation Commands**: Search locations, interview suspects, gather evidence
- 📊 **Discord Embeds**: Beautiful formatting for an immersive experience
- 🎯 **Team Accusations**: Make final accusations together and see if you solved the case
- 🔄 **Replayable**: Games reset after completion for multiple playthroughs

## Setup Instructions

### 1. Discord Bot Setup
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application and bot
3. Copy the bot token
4. Add the bot to your server with appropriate permissions:
   - Send Messages
   - Read Message History
   - Use Slash Commands
   - Embed Links

### 2. Run the Bot
1. Set your Discord bot token as a secret in Replit or environment variable:
```bash
export DISCORD_BOT_TOKEN="your_bot_token_here"
```

2. Run the bot:
```bash
python bot.py
```

The bot will automatically:
- Connect to Discord
- Load all murder mystery cases from the `/cases` folder
- Be ready to accept commands in Discord channels

## Commands

Once your bot is running and added to your Discord server, use these commands:

- `!help` - Display all available commands and how to play
- `!listcases` - Show all available murder mystery cases
- `!startcase <case_name>` - Start investigating a specific case
- `!search <location>` - Search a location for clues
- `!talk <suspect>` - Interview a suspect to gather information
- `!evidence` - Review all clues and evidence discovered so far
- `!accuse <suspect>` - Make your final accusation and end the game

## How to Play

1. **Start a Case**: Use `!startcase The Last Broadcast` to begin
2. **Investigate**: Use `!search Studio` or `!talk Lucas Ward` to gather clues
3. **Work Together**: All players in the channel share the same game session
4. **Solve the Mystery**: When ready, use `!accuse Daniel Cross` with your team's final answer
5. **Learn the Truth**: The bot reveals if you're correct and explains the solution

## Adding New Cases

To add new murder mystery cases:

1. Create a new JSON file in the `/cases` folder
2. Follow this structure:

```json
{
  "case_name": "Your Mystery Name",
  "intro": "Opening story text that sets the scene...",
  "suspects": [
    {
      "name": "Suspect Name",
      "alibi": "Where they claim to have been",
      "motive": "Why they might have done it",
      "behavior": "How they act when questioned",
      "clue": "Evidence related to this suspect"
    }
  ],
  "locations": [
    {
      "name": "Location Name",
      "clue": "What players find when searching here"
    }
  ],
  "killer": "Name of the actual murderer",
  "solution": "Explanation of how and why the murder happened"
}
```

3. Restart the bot to load the new case

## Included Cases

- **The Last Broadcast**: A radio host is poisoned during her live show
- **Mansion Murder**: A wealthy lord is found dead in his locked study

## Project Structure

```
├── bot.py              # Main Discord bot file
├── game_manager.py     # Handles game state and logic
├── case_loader.py      # Loads cases from JSON files
├── cases/              # Directory containing murder mystery cases
│   ├── the_last_broadcast.json
│   └── mansion_murder.json
└── README.md           # This file
```
