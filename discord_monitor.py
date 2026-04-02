from email import message
import re

import discord
import aiohttp
import asyncio
import json
import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")

# --- CONFIGURE THESE ---
MONITORED_CHANNELS = [          # Add channel IDs to monitor (right-click channel -> Copy ID)
    1455614735587213314,        # VS kt
    1488981836859314316,        # VS kira
    1421347693971902585,        # TOS
    1442205574472270046,        # HS Hetal
    1416485999848067285,        # HS Tweets
]

CHANNEL_FORWARD_MAP = {
    1421347693971902585: 1489086747525517343,
}

KEYWORDS = [                    # Keywords to watch for (case-insensitive)
    "buy",
    "sell",
    "long",
    "short",
    "alert",
    "signal",
]
# -----------------------

class SelfBot(discord.Client):

    async def on_ready(self):
        print(f"Logged in as {self.user} - monitoring {len(MONITORED_CHANNELS)} channel(s)")

    async def on_message(self, message):
        # Extract plain text content
        plain_content = message.content or ""
        
        # Also extract text from embeds
        embed_text = ""
        for embed in message.embeds:
            if embed.description:
                embed_text += f" {embed.description}"
            for field in embed.fields:
                embed_text += f" {field.name} {field.value}"

        full_content = (plain_content + " " + embed_text).strip()
        
        print(f"[MESSAGE] Channel: {message.channel.id} | Author: {message.author} | Content: {full_content}")

        # Handle forward-only channels (no keyword matching)
        if message.channel.id in CHANNEL_FORWARD_MAP:
            print(f"[FORWARD] Forwarding message from {message.channel.id}")
            await self.forward_message(message, full_content)
            return

        # Handle keyword monitored channels
        if message.channel.id not in MONITORED_CHANNELS:
            print(f"[SKIP] Channel {message.channel.id} not in monitored list")
            return

        content_lower = full_content.lower()
        matched_keywords = [kw for kw in KEYWORDS if re.search(r'\b' + re.escape(kw) + r'\b', content_lower)]

        print(f"[CHECK] Keywords matched: {matched_keywords}")

        if matched_keywords:
            print(f"[MATCH] {message.author}: {full_content}")
            await self.send_to_n8n(message, matched_keywords, full_content)


    async def send_to_n8n(self, message, matched_keywords, full_content):
        payload = {
            "author": str(message.author),
            "author_id": str(message.author.id),
            "channel": str(message.channel),
            "channel_id": str(message.channel.id),
            "content": full_content,
            "matched_keywords": matched_keywords,
            "timestamp": str(message.created_at),
        }

        try:
            print(f"[DEBUG] Posting to: {N8N_WEBHOOK_URL}")
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    N8N_WEBHOOK_URL,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    if response.status == 200:
                        print(f"[OK] Sent to n8n: {matched_keywords}")
                    else:
                        print(f"[ERROR] n8n returned status {response.status}")
        except Exception as e:
            print(f"[ERROR] Failed to send to n8n: {e}")


client = SelfBot()
client.run(DISCORD_TOKEN)