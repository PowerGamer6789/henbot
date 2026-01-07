TOKEN = "REDACTED_FOR_SECURITY"

import discord
from discord import app_commands
from discord.ext import commands
import asyncio
from datetime import datetime

# --- CONFIGURATION ---
GUILD_ID = "REDACTED_FOR_SECURITY"
APPLICATION_CHANNEL_ID = "REDACTED_FOR_SECURITY"
STAFF_ROLE_ID = "REDACTED_FOR_SECURITY"

class HenBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print(f"Slash commands synced to {GUILD_ID}")

bot = HenBot()

# ---------------------------
# Staff Review Buttons
# ---------------------------
class StaffReviewView(discord.ui.View):
    def __init__(self, applicant_id):
        super().__init__(timeout=None)
        self.applicant_id = applicant_id

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success, custom_id="accept_app")
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        member = guild.get_member(self.applicant_id)
        role = guild.get_role(STAFF_ROLE_ID)

        if member and role:
            try:
                await member.add_roles(role)
                await member.send(f"Congratulations! Your application for Moderator in **{guild.name}** was accepted. You have been given the {role.name} role.")
                await interaction.response.send_message(f"✅ Accepted {member.mention}", ephemeral=True)
                # Disable buttons
                for btn in self.children: btn.disabled = True
                await interaction.message.edit(view=self)
            except Exception as e:
                await interaction.response.send_message(f"Error: {e}", ephemeral=True)
        else:
            await interaction.response.send_message("Member or Role not found.", ephemeral=True)

    @discord.ui.button(label="Deny", style=discord.ButtonStyle.danger, custom_id="deny_app")
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        member = guild.get_member(self.applicant_id)
        
        if member:
            try:
                await member.send(f"Thank you for applying for Moderator in **{guild.name}**. Unfortunately, we have decided to **deny** your application.")
                await interaction.response.send_message(f"❌ Denied {member.mention}.", ephemeral=True)
                for btn in self.children: btn.disabled = True
                await interaction.message.edit(view=self)
            except Exception as e:
                await interaction.response.send_message(f"Error: {e}", ephemeral=True)

# ---------------------------
# Application Logic
# ---------------------------
QUESTIONS = [
    "Are you subscribed to henblox on YouTube and following him on TikTok?",
    "Why do you want to be a mod?",
    "Have you been a mod in any other servers? If so, which one?",
    "Are you brainrot?",
    "On average, how many hours per day are you online?",
    "If there is an issue that the entire mod team has to address, can you be available to help on a call?",
]

async def run_application(user: discord.Member):
    answers = []
    
    try:
        welcome_embed = discord.Embed(
            title="📝 Mod Application Started",
            description="Answer the questions below. You have 5 minutes per answer.",
            color=discord.Color.blue()
        )
        await user.send(embed=welcome_embed)

        for i, q in enumerate(QUESTIONS):
            q_embed = discord.Embed(title=f"Question {i+1}/{len(QUESTIONS) + 1}", description=q, color=discord.Color.blurple())
            await user.send(embed=q_embed)

            def check(m):
                return m.author.id == user.id and isinstance(m.channel, discord.DMChannel)

            try:
                msg = await bot.wait_for('message', timeout=300.0, check=check)
                answers.append(msg.content)
            except asyncio.TimeoutError:
                await user.send("Application timed out.")
                return

        view = FinalDropdownView(user, answers)
        await user.send(embed=discord.Embed(title="Question 7/7", description="Are you able to call if needed?", color=discord.Color.blurple()), view=view)

    except discord.Forbidden:
        return "ERROR_DMS_CLOSED"

class FinalDropdownView(discord.ui.View):
    def __init__(self, user, answers):
        super().__init__(timeout=None)
        self.user = user
        self.answers = answers

    @discord.ui.select(
        placeholder="Choose your availability...",
        options=[discord.SelectOption(label="Yes"), discord.SelectOption(label="No"), discord.SelectOption(label="Sometimes")]
    )
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.answers.append(select.values[0])
        
        channel = bot.get_channel(APPLICATION_CHANNEL_ID)
        if channel:
            joined_at = self.user.joined_at.strftime("%Y-%m-%d %H:%M:%S")
            time_ago = discord.utils.format_dt(self.user.joined_at, "R")

            result_embed = discord.Embed(
                title=f"New Application: {self.user.mention}",
                description=f"**User ID:** {self.user.id}\n**Joined Server:** {joined_at} ({time_ago})",
                color=discord.Color.green()
            )
            
            all_questions = QUESTIONS + ["Are you able to call if needed?"]
            for q, a in zip(all_questions, self.answers):
                result_embed.add_field(name=q, value=a, inline=False)
            
            await channel.send(embed=result_embed, view=StaffReviewView(self.user.id))
            await interaction.response.send_message("✅ Submitted! Staff will review it soon.", ephemeral=False)
            self.stop()

# ---------------------------
# Initial Button
# ---------------------------
class StartApplyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Apply Now", style=discord.ButtonStyle.primary)
    async def start(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Check your DMs!", ephemeral=True)
        
        result = await run_application(interaction.user)
        if result == "ERROR_DMS_CLOSED":
            await interaction.followup.send("Please open your DMs to apply!", ephemeral=True)

@bot.tree.command(name="apply", description="Apply for Moderator")
async def apply(interaction: discord.Interaction):
    # Only the user who used the command sees this initial embed
    embed = discord.Embed(title="Mod Recruitment", description="Click the button to start.", color=discord.Color.gold())
    await interaction.response.send_message(embed=embed, view=StartApplyView(), ephemeral=True)

bot.run(TOKEN)