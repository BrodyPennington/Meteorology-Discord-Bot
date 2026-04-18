"""
bot.py — Discord Weather Bot using the National Weather Service (NWS) API.
 
Commands:
  /weather <location>   — Current conditions
  /forecast <location>  — 7-day forecast
  /alerts <location>    — Active weather alerts
 
Location can be a zip code, city name, or county name (US only).
"""


import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

import nws
import embeds
 
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
 
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN not set in .env file!")



# ── Bot setup ──────────────────────────────────────────────────────────────────
 
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
 
 
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    print(f"   Serving {len(bot.guilds)} guild(s)")
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="the skies | /weather /forecast /alerts"
        )
    )

# ── Command implementations ─────────────────────────────────────────────────
async def _deferred_error(interaction: discord.Interaction, message: str):
    await interaction.followup.send(embed=discord.Embed(
        description=message,
        color=0xFF4444
    ))

# Current conditions command /weather
@bot.tree.command(name="weather", description="Get current weather conditions for a location")
@app_commands.describe(location="Zip code, city name, or county (US only)")
async def weather_command(interaction: discord.Interaction, location: str):
    await interaction.response.defer(thinking=True)
 
    weather_data, error = await nws.lookup(location)
    if error:
        await _deferred_error(interaction, error)
        return
 
    # Current conditions come from the hourly forecast endpoint
    periods = await nws.get_forecast(weather_data, hourly=True)
    if not periods:
        await _deferred_error(interaction, "Could not retrieve hourly data from NWS right now. Try again shortly.")
        return
 
    embed = embeds.build_current_embed(weather_data, periods)
    await interaction.followup.send(embed=embed)


# ── /forecast ─────────────────────────────────────────────────────────────────
 
@bot.tree.command(name="forecast", description="Get the 7-day weather forecast for a location")
@app_commands.describe(location="Zip code, city name, or county (US only)")
async def forecast_command(interaction: discord.Interaction, location: str):
    await interaction.response.defer(thinking=True)
 
    weather_data, error = await nws.lookup(location)
    if error:
        await _deferred_error(interaction, error)
        return
 
    periods = await nws.get_forecast(weather_data, hourly=False)
    if not periods:
        await _deferred_error(interaction, "Could not retrieve forecast data from NWS right now. Try again shortly.")
        return
 
    embed = embeds.build_forecast_embed(weather_data, periods)
    await interaction.followup.send(embed=embed)


# ── /alerts ───────────────────────────────────────────────────────────────────
 
@bot.tree.command(name="alerts", description="Check for active weather alerts in a location")
@app_commands.describe(location="Zip code, city name, or county (US only)")
async def alerts_command(interaction: discord.Interaction, location: str):
    await interaction.response.defer(thinking=True)
 
    weather_data, error = await nws.lookup(location)
    if error:
        await _deferred_error(interaction, error)
        return
 
    alert_list = await nws.get_alerts(weather_data)
    embed = embeds.build_alerts_embed(weather_data, alert_list)
    await interaction.followup.send(embed=embed)
 
 
# ── Run ───────────────────────────────────────────────────────────────────────
 
bot.run(TOKEN)