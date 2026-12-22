import datetime
import io
import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

PASTEL_PINK = 0xFFA8D5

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

def get_max_members(mode: str) -> int:
    m = mode.lower()
    if "10" in m:
        return 10
    if "プラベ" in mode or "プライベート" in mode or "8" in m:
        return 8
    return 4

def draw_squid(draw, cx, cy, size, fill):
    draw.polygon([(cx, cy - size), (cx - size, cy + int(size*0.1)), (cx + size, cy + int(size*0.1))], fill=fill)
    draw.rounded_rectangle((cx - int(size*0.7), cy - int(size*0.1), cx + int(size*0.7), cy + int(size*0.85)), radius=max(size//3, 2), fill=fill)
    for tx in (-0.5, -0.17, 0.17, 0.5):
        draw.ellipse((cx + int(size*tx) - max(size//5, 2), cy + int(size*0.65), cx + int(size*tx) + max(size//5, 2), cy + int(size*1.05)), fill=fill)
    eye_y = cy + int(size*0.28)
    er = max(size//4, 3)
    draw.ellipse((cx - int(size*0.42) - er, eye_y - er, cx - int(size*0.42) + er, eye_y + er), fill=(255,255,255))
    draw.ellipse((cx + int(size*0.42) - er, eye_y - er, cx + int(size*0.42) + er, eye_y + er), fill=(255,255,255))
    pr = max(er//2, 2)
    draw.ellipse((cx - int(size*0.35) - pr, eye_y - pr, cx - int(size*0.35) + pr, eye_y + pr), fill=(116,76,98))
    draw.ellipse((cx + int(size*0.35) - pr, eye_y - pr, cx + int(size*0.35) + pr, eye_y + pr), fill=(116,76,98))

def draw_heart(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, fill):
    r = size // 2
    draw.ellipse((cx - r, cy - r, cx, cy), fill=fill)
    draw.ellipse((cx, cy - r, cx + r, cy), fill=fill)
    draw.polygon([(cx - r, cy - r // 4), (cx + r, cy - r // 4), (cx, cy + size)], fill=fill)

def _unused_sparkle(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, fill):
    pts = [
        (cx, cy - size),
        (cx + size // 3, cy - size // 3),
        (cx + size, cy),
        (cx + size // 3, cy + size // 3),
        (cx, cy + size),
        (cx - size // 3, cy + size // 3),
        (cx - size, cy),
        (cx - size // 3, cy - size // 3),
    ]
    draw.polygon(pts, fill=fill)

def make_circle_avatar(avatar_bytes: bytes, size: int) -> Image.Image:
    av = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(av, (0, 0), mask)
    return out

def build_card_file(mode: str, start_time: str, members: list[dict], closed: bool = False) -> discord.File:
    max_m = get_max_members(mode)
    w, h = 960, 560
    img = Image.new("RGB", (w, h), (255, 224, 240))
    draw = ImageDraw.Draw(img)

    for y in range(h):
        t = y / max(h - 1, 1)
        r = 255
        g = int(226 + (242 - 226) * t)
        b = int(241 + (249 - 241) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    card_bg = (242, 236, 240) if closed else (255, 250, 253)
    border = (180, 160, 172) if closed else (255, 168, 213)
    draw.rounded_rectangle((32, 34, w - 24, h - 22), radius=34, fill=(238, 196, 220))
    draw.rounded_rectangle((28, 28, w - 28, h - 28), radius=34, fill=card_bg, outline=border, width=6)
    draw.rounded_rectangle((38, 38, w - 38, h - 38), radius=26, outline=(255, 255, 255), width=3)
    for dx in range(68, w - 68, 36):
        draw_heart(draw, dx, 46, 8, (255, 180, 220))
        draw_heart(draw, dx, h - 46, 8, (255, 180, 220))

    checker_size = 24
    for i in range(4):
        for j in range(2):
            if (i + j) % 2 == 0:
                draw.rectangle((w - 130 + i * checker_size, 36 + j * checker_size, w - 130 + (i + 1) * checker_size, 36 + (j + 1) * checker_size), fill=(255, 216, 236))
                draw.rectangle((36 + i * checker_size, h - 84 + j * checker_size, 36 + (i + 1) * checker_size, h - 84 + (j + 1) * checker_size), fill=(255, 216, 236))



    font_title = load_font(42)
    font_sub = load_font(25)
    font_slot = load_font(19)

    accent = (145, 128, 138) if closed else (255, 138, 198)
    status_text = "〆切" if closed else "募集中"
    draw.rounded_rectangle((124, 58, 266, 108), radius=24, fill=accent)
    draw.text((156, 67), status_text, fill=(255, 255, 255), font=font_sub)
    draw_squid(draw, 88, 82, 20, (255, 138, 198) if not closed else (145, 128, 138))
    draw.text((290, 58), "Splatoon Match", fill=(235, 110, 178) if not closed else (130, 115, 125), font=font_title)

    draw.rounded_rectangle((68, 126, 650, 174), radius=24, fill=(255, 236, 246))
    draw.ellipse((86,140,114,168),outline=(120,82,104),width=3); draw.line([(100,146),(100,154),(107,158)],fill=(120,82,104),width=3); lm="プラベ (観戦回します！)" if max_m==10 else ("プラベ" if max_m==8 else "オープン"); draw.text((126,136),f"{start_time}  |  {lm}",fill=(120,82,104),font=font_sub)

    draw.rounded_rectangle((68, 190, 355, 238), radius=24, fill=(255, 236, 246))
    draw.text((92, 200), f"メンバー: {len(members)} / {max_m}", fill=(120, 82, 104), font=font_sub)

    bar_x0, bar_y0, bar_x1, bar_y1 = 382, 198, 892, 230
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x1, bar_y1), radius=16, fill=(250, 242, 248), outline=(224, 196, 214), width=3)
    ratio = min(len(members) / max(max_m, 1), 1.0)
    if ratio > 0:
        fill_w = max(int((bar_x1 - bar_x0 - 8) * ratio), 28)
        draw.rounded_rectangle((bar_x0 + 4, bar_y0 + 4, bar_x0 + 4 + fill_w, bar_y1 - 4), radius=12, fill=accent)

    if max_m == 10:
        cols, rows = 5, 2
        gap = 12
        slot_w = (892 - 68 - gap * (cols - 1)) // cols
        slot_h = 84
        avatar_size = 40
    elif max_m == 8:
        cols, rows = 4, 2
        gap = 16
        slot_w = (892 - 68 - gap * (cols - 1)) // cols
        slot_h = 88
        avatar_size = 44
    else:
        cols, rows = 2, 2
        gap = 18
        slot_w = (892 - 68 - gap * (cols - 1)) // cols
        slot_h = 88
        avatar_size = 44

    for i in range(max_m):
        col = i % cols
        row = i // cols
        x0 = 68 + col * (slot_w + gap)
        y0 = 274 + row * (slot_h + 18)
        x1 = x0 + slot_w
        y1 = y0 + slot_h
        filled = i < len(members)
        slot_bg = (255, 224, 240) if filled else (252, 244, 249)
        slot_outline = (255, 152, 205) if filled else (228, 204, 218)
        draw.rounded_rectangle((x0 + 2, y0 + 4, x1 + 2, y1 + 4), radius=18, fill=(242, 206, 226)) if filled else None
        draw.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=slot_bg, outline=slot_outline if filled else None, width=2)
        if not filled:
            for px in range(x0 + 18, x1 - 18, 14):
                draw.line([(px, y0), (min(px + 7, x1 - 18), y0)], fill=slot_outline, width=2)
                draw.line([(px, y1), (min(px + 7, x1 - 18), y1)], fill=slot_outline, width=2)
            for py in range(y0 + 18, y1 - 18, 14):
                draw.line([(x0, py), (x0, min(py + 7, y1 - 18))], fill=slot_outline, width=2)
                draw.line([(x1, py), (x1, min(py + 7, y1 - 18))], fill=slot_outline, width=2)

        if filled:
            m = members[i]
            av_x = x0 + 10
            av_y = y0 + (slot_h - avatar_size) // 2
            if m.get("avatar"):
                try:
                    circle_av = make_circle_avatar(m["avatar"], avatar_size)
                    img.paste(circle_av, (av_x, av_y), circle_av)
                except Exception:
                    pass
            max_chars = 5 if max_m == 10 else (6 if max_m == 8 else 14)
            raw_name = m["name"]
            short_name = raw_name[:max_chars] + "…" if len(raw_name) > max_chars else raw_name
            draw.text((av_x + avatar_size + 8, y0 + (slot_h - 24) // 2), short_name, fill=(116, 76, 98), font=font_slot)
        else:
            draw.text((x0 + 14, y0 + (slot_h - 24) // 2), f"{i+1}. Waiting...", fill=(178, 152, 168), font=font_slot)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return discord.File(buf, filename="recruit_card.png")

def build_embed(mode: str, start_time: str, members: list[dict], closed: bool = False) -> discord.Embed:
    max_m = get_max_members(mode)
    title = f"【募集中】{mode}" if not closed else f"【終了】{mode}"
    embed = discord.Embed(title=title, description=f"開始時間: {start_time}", color=PASTEL_PINK)
    member_text = "\n".join(f"{i+1}. {m['name']}" for i, m in enumerate(members)) if members else "まだ参加者なし"
    embed.add_field(name=f"参加者 ({len(members)}/{max_m})", value=member_text, inline=False)
    embed.set_image(url="attachment://recruit_card.png")
    return embed

class RecruitView(discord.ui.View):
    def __init__(self, mode: str, start_time: str, owner_id: int = None):
        super().__init__(timeout=None)
        self.mode = mode
        self.start_time = start_time
        self.max_members = get_max_members(mode)
        self.members: list[dict] = []
        self.closed = False
        self.owner_id = owner_id
        self.owner_id = owner_id

    async def refresh_message(self, interaction: discord.Interaction):
        embed = build_embed(self.mode, self.start_time, self.members, closed=self.closed)
        card = build_card_file(self.mode, self.start_time, self.members, closed=self.closed)
        await interaction.edit_original_response(embed=embed, attachments=[card], view=self)

    @discord.ui.button(label="参加する", style=discord.ButtonStyle.primary)
    async def join(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.closed:
            await interaction.response.send_message("この募集は終了してるよ！", ephemeral=True)
            return
        uid = interaction.user.id
        if any(m["id"] == uid for m in self.members):
            await interaction.response.send_message("もう参加中だよ！", ephemeral=True)
            return
        if len(self.members) >= self.max_members:
            await interaction.response.send_message(f"{self.max_members}人満員だよ！", ephemeral=True)
            return

        await interaction.response.defer()
        try:
            avatar_bytes = await interaction.user.display_avatar.replace(size=64, format="png").read()
        except Exception:
            avatar_bytes = None

        self.members.append({
            "id": uid,
            "name": interaction.user.display_name,
            "avatar": avatar_bytes,
        })
        await self.refresh_message(interaction)

    @discord.ui.button(label="抜ける", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, button: discord.ui.Button):
        uid = interaction.user.id
        if not any(m["id"] == uid for m in self.members):
            await interaction.response.send_message("まだ参加してないよ！", ephemeral=True)
            return
        await interaction.response.defer()
        self.members = [m for m in self.members if m["id"] != uid]
        await self.refresh_message(interaction)

    @discord.ui.button(label="募集終了", style=discord.ButtonStyle.danger)
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            await interaction.response.send_message("勝手に終わらせるな！", ephemeral=True)
            return
        await interaction.response.defer()
        self.closed = True
        for child in self.children:
            child.disabled = True
        await self.refresh_message(interaction)

@bot.event
async def on_ready():
    print(f"ログイン成功: {bot.user}")
    await bot.tree.sync()

@bot.command()
async def ping(ctx):
    await ctx.send("ぽん！動いてるよ！")

@bot.command()
async def recruit(ctx, mode: str = "オープン", arg1: str = "22:00", arg2: str = None):
    today_str = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%m/%d")
    start_time = f"{arg1} {arg2}" if arg2 else f"{today_str} {arg1}"
    view = RecruitView(mode, start_time, interaction.user.id)
    embed = build_embed(mode, start_time, [])
    card = build_card_file(mode, start_time, [])
    await ctx.send(embed=embed, file=card, view=view)


@bot.tree.command(name="recruit", description="スプラの募集カードを作成します")
@app_commands.choices(mode=[app_commands.Choice(name="オープン (4人)", value="オープン"), app_commands.Choice(name="プラベ (8人)", value="プラベ8"), app_commands.Choice(name="プラベ (10人)", value="プラベ10")])
@app_commands.describe(mode="モードを選択", time="開始時間 (例: 22:30)", date="日付 (省略すると今日、例: 12/25)")
async def recruit_slash(interaction: discord.Interaction, mode: app_commands.Choice[str], time: str = "22:00", date: str = None):
    today_str = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%m/%d")
    start_time = f"{date} {time}" if date else f"{today_str} {time}"
    view = RecruitView(mode.value, start_time, interaction.user.id)
    embed = build_embed(mode.value, start_time, [])
    card = build_card_file(mode.value, start_time, [])
    await interaction.response.send_message(embed=embed, file=card, view=view)

bot.run(os.getenv("DISCORD_TOKEN"))
