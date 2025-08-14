# Discord Murder Mystery Bot

## Overview

This is a cooperative Discord bot that enables groups of friends to solve murder mysteries together in Discord channels. The bot loads mystery cases from JSON files and provides an interactive investigation experience where all players in a channel share the same game session. Players can search locations, interview suspects, gather evidence, and make team accusations to solve cases collaboratively.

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

### Core Game Mechanics
- **Cooperative Gameplay**: Shared game state across all channel participants
- **Player Management System**: Join-based participation with IGN tracking
- **Case Owner Controls**: Only case starter can begin investigation to prevent griefing
- **Location-based Investigation**: Players search predefined locations for clues
- **Suspect Interview System**: Reveals alibis, motives, and behavioral clues
- **Evidence Tracking**: Cumulative clue discovery and organization
- **Team Accusation System**: Collaborative solving with win/lose resolution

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