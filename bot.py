import io
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

LIGHT_BLUE = 0x7EC8E3

def load_font(size: int):
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()

def build_card_file(mode: str, start_time: str, members: list[str], closed: bool = False) -> discord.File:
    w, h = 900, 460
    img = Image.new("RGB", (w, h), (224, 245, 255))
    draw = ImageDraw.Draw(img)

    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(224 + (126 - 224) * t)
        g = int(245 + (200 - 245) * t)
        b = int(255 + (227 - 255) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    for x in range(40, w, 64):
        for y in range(36, h, 64):
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255))

    card_color = (232, 238, 243) if closed else (255, 255, 255)
    accent = (120, 138, 153) if closed else (38, 148, 204)
    draw.rounded_rectangle((36, 36, w - 36, h - 36), radius=28, fill=card_color, outline=accent, width=4)

    font_title = load_font(42)
    font_sub = load_font(28)
    font_slot = load_font(24)

    status_label = "CLOSED" if closed else "OPEN"
    draw.rounded_rectangle((68, 66, 220, 118), radius=16, fill=accent)
    draw.text((96, 76), status_label, fill=(255, 255, 255), font=font_sub)

    draw.text((246, 70), f"MODE: {mode}", fill=(20, 58, 82), font=font_title)
    draw.text((68, 136), f"START: {start_time}   |   MEMBERS: {len(members)}/4", fill=(54, 96, 122), font=font_sub)

    for i in range(4):
        col = i % 2
        row = i // 2
        x0 = 68 + col * 392
        y0 = 198 + row * 102
        x1 = x0 + 372
        y1 = y0 + 82
        filled = i < len(members)
        slot_bg = (212, 240, 255) if filled else (244, 249, 252)
        slot_outline = (45, 155, 212) if filled else (188, 212, 226)
        draw.rounded_rectangle((x0, y0, x1, y1), radius=16, fill=slot_bg, outline=slot_outline, width=2)
        label = f"{i + 1}. {members[i]}" if filled else f"{i + 1}. Waiting..."
        text_color = (16, 52, 74) if filled else (125, 152, 168)
        draw.text((x0 + 20, y0 + 25), label, fill=text_color, font=font_slot)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return discord.File(buf, filename="recruit_card.png")

def build_embed(mode: str, start_time: str, members: list[str], closed: bool = False) -> discord.Embed:
    title = f"【募集】{mode}" if not closed else f"【終了】{mode}"
    embed = discord.Embed(title=title, description=f"開始時間: {start_time}", color=LIGHT_BLUE)
    member_text = "\n".join(f"{i+1}. {m}" for i, m in enumerate(members)) if members else "まだ参加者なし"
    embed.add_field(name=f"参加者 ({len(members)}/4)", value=member_text, inline=False)
    embed.set_image(url="attachment://recruit_card.png")
    return embed

class RecruitView(discord.ui.View):
    def __init__(self, mode: str, start_time: str):
        super().__init__(timeout=None)
        self.mode = mode
        self.start_time = start_time
        self.members: list[str] = []
        self.closed = False

    async def refresh_message(self, interaction: discord.Interaction):
        embed = build_embed(self.mode, self.start_time, self.members, closed=self.closed)
        card = build_card_file(self.mode, self.start_time, self.members, closed=self.closed)
        await interaction.response.edit_message(embed=embed, attachments=[card], view=self)

    @discord.ui.button(label="参加する", style=discord.ButtonStyle.primary)
    async def join(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.closed:
            await interaction.response.send_message("この募集は終了してるよ！", ephemeral=True)
            return
        name = interaction.user.display_name
        if name in self.members:
            await interaction.response.send_message("もう参加中だよ！", ephemeral=True)
            return
        if len(self.members) >= 4:
            await interaction.response.send_message("4人満員だよ！", ephemeral=True)
            return
        self.members.append(name)
        await self.refresh_message(interaction)

    @discord.ui.button(label="抜ける", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, button: discord.ui.Button):
        name = interaction.user.display_name
        if name not in self.members:
            await interaction.response.send_message("まだ参加してないよ！", ephemeral=True)
            return
        self.members.remove(name)
        await self.refresh_message(interaction)

    @discord.ui.button(label="募集終了", style=discord.ButtonStyle.danger)
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.closed = True
        for child in self.children:
            child.disabled = True
        await self.refresh_message(interaction)

@bot.event
async def on_ready():
    print(f"ログイン成功: {bot.user}")

@bot.command()
async def ping(ctx):
    await ctx.send("ぽん！動いてるよ！")

@bot.command()
async def recruit(ctx, mode: str = "オープン", start_time: str = "22:00"):
    view = RecruitView(mode, start_time)
    embed = build_embed(mode, start_time, [])
    card = build_card_file(mode, start_time, [])
    await ctx.send(embed=embed, file=card, view=view)

bot.run(os.getenv("DISCORD_TOKEN"))
