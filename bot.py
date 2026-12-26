import os
import discord
from discord import app_commands
import requests

SNAPSHOT_URL = "https://raw.githubusercontent.com/YOUR_USERNAME/LoCo-Playoff-Monitor/main/playoff_snapshot.json"
TOKEN = os.environ["DISCORD_BOT_TOKEN"]

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@tree.command(
    name="playoff-picture",
    description="Show the current AL & NL LoCo playoff picture",
)
async def playoff_picture(interaction: discord.Interaction):
  await interaction.response.defer()
  try:
    r = requests.get(SNAPSHOT_URL, timeout=10)
    r.raise_for_status()
    data = r.json()
    await interaction.followup.send(data["picture"])
  except Exception as e:
    await interaction.followup.send(
        f"Could not load the latest playoff picture: {e}"
    )


@client.event
async def on_ready():
  await tree.sync()
  print(f"Logged in as {client.user} and synced /playoff-picture")


client.run(TOKEN)
