# Multi-Game Discord Bot

## Overview

This is a Discord bot that hosts two interactive games: cooperative murder mysteries and social deduction time bomb games. The bot enables groups of friends to play together in Discord channels with shared game sessions and rich interactive experiences.

### Game Types
1. **Murder Mystery**: Cooperative investigation game where players solve cases by searching locations, interviewing suspects, and gathering evidence
2. **Time Bomb**: Social deduction game where one player must say a secret word naturally while others try to identify and vote them out

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Bot Framework
- Built using `discord.py` library with command-based architecture
- Uses Discord intents for message content access
- Implements command prefix system (`!` commands)
- Leverages Discord embeds for rich, formatted responses

### Game State Management
- **GameManager Class**: Handles active game sessions per Discord channel
- Channel-based game isolation (each channel can run independent games)
- Persistent game state tracking including:
  - Searched locations and discovered clues
  - Interviewed suspects and gathered information
  - Evidence collection and progress tracking
- In-memory storage using Python dictionaries keyed by channel IDs

### Case Management System
- **CaseLoader Class**: Dynamically loads murder mystery cases from JSON files
- File-based case storage in `/cases` directory
- JSON schema validation for case data integrity
- Hot-loading of cases at bot startup
- Standardized case structure with suspects, locations, clues, and solutions

### Murder Mystery Game Mechanics
- **Cooperative Gameplay**: Shared game state across all channel participants
- **Player Management System**: Join-based participation with IGN tracking
- **Case Owner Controls**: Only case starter can begin investigation to prevent griefing
- **Location-based Investigation**: Players search predefined locations for clues
- **Suspect Interview System**: Reveals alibis, motives, and behavioral clues
- **Evidence Tracking**: Cumulative clue discovery and organization
- **Team Accusation System**: Collaborative solving with win/lose resolution

### Time Bomb Game Mechanics
- **Social Deduction**: One random player becomes the defuser with a secret keyword
- **Timer Systems**: Message-based (countdown by messages) or time-based (real minutes)
- **Steganography Challenge**: Defuser must say keyword naturally without being obvious
- **Voting System**: Majority vote determines accusation outcomes
- **Real-time Processing**: Bot monitors all messages for keyword detection
- **Automatic Game Resolution**: Multiple win conditions and timer expiration handling

### JSON Case Structure
Cases follow a standardized schema with:
- Case metadata (name, introduction)
- Suspect profiles (alibi, motive, behavior, evidence)
- Location data with searchable clues
- Solution/murderer identification
- Narrative elements for immersive storytelling

## External Dependencies

### Core Dependencies
- **discord.py**: Primary Discord bot framework for API interaction
- **Python Standard Library**: 
  - `json` for case file parsing
  - `os` and `pathlib` for file system operations
  - `asyncio` for asynchronous Discord operations

### Discord API Integration
- Discord Developer Portal bot token authentication
- Required Discord permissions:
  - Send Messages
  - Read Message History  
  - Use Slash Commands
  - Embed Links

### Environment Configuration
- `DISCORD_BOT_TOKEN` environment variable for bot authentication
- No external databases or cloud services required
- Local file system for case storage and management