import discord
from discord import app_commands
from discord.ext import commands
from aiohttp import web
import re
import json
import os
import asyncio
from datetime import datetime, timezone

import gspread
from google.oauth2.service_account import Credentials

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

ALLOWED_ROLE_ID = 1583026086093004832
ALLOWED_USER_IDS = {
    1084018853073399839,
    1197858551746539544,
}
PROMOTE_ROLE_ID = None
FIRED_ROLE_ID = 1475295755886530589
BLACKLIST_ROLE_ID = 1509910047470256248
LOG_CHANNEL_ID = 1583029812656611498
DATA_FILE = "data.json"
CREDENTIALS_FILE = "credentials.json"

HR_PANEL_THUMB_FILE = "fbi THUMB_Image_9607ccc9c18cb728.png"
HR_PANEL_FOOTER_ICON_FILE = "fbi THUMB_Image_9607ccc9c18cb728.png"
HR_PANEL_BANNER_FILE = "fib bnr_Image_304bf9e8ef89f356.jpeg"
HR_PANEL_THUMB_URL = ""
HR_PANEL_FOOTER_ICON_URL = ""
HR_PANEL_BANNER_URL = ""

SHEET_URL = "https://docs.google.com/spreadsheets/d/1kn5tpygDM9EkP-LkO9jUaAMNVSOBI5SczKjIWM7RMzY/edit?gid=0#gid=0"
HR_REVIEW_CHANNEL_ID = 1583028947581542520
HR_APPROVER_ROLE_ID = 1583026086093004832
HR_REQUEST_ROLE_IDS = {
    1475295756276731968,
}

RANK_ROLE_SECTIONS = [
    {"name": "Executive Assistant Dierctor", "role_id": 1475295756331257866, "unit_prefix": "B"},
    {"name": "OPERATIONS OFFICER", "role_id": 1475295756318544011, "unit_prefix": "B"},
    {"name": "COMMUNICATIN OFFICER", "role_id": 1475295756318544010, "unit_prefix": "S"},
    {"name": "Supervisory special Agent", "role_id": 1475295756318544007, "unit_prefix": "S"},
    {"name": "Senior special agent", "role_id": 1475295756318544006, "unit_prefix": "S"},
    {"name": "Special Agent", "role_id": 1475295756318544005, "unit_prefix": "F"},
    {"name": "Field Agent III", "role_id": 1475295756318544003, "unit_prefix": "F"},
    {"name": "Field Agent II", "role_id": 1475295756318544002, "unit_prefix": "F"},
    {"name": "Field Agent I", "role_id": 1475295756310282351, "unit_prefix": "F"},
    {"name": "Trainee Agent", "role_id": 1475295756310282349, "unit_prefix": "F"},
]

RANK_CHOICES = [
    app_commands.Choice(name="Executive Assistant Director", value="Executive Assistant Dierctor"),
    app_commands.Choice(name="Operations Officer", value="OPERATIONS OFFICER"),
    app_commands.Choice(name="Communication Officer", value="COMMUNICATIN OFFICER"),
    app_commands.Choice(name="Supervisory Special Agent", value="Supervisory special Agent"),
    app_commands.Choice(name="Senior Special Agent", value="Senior special agent"),
    app_commands.Choice(name="Special Agent", value="Special Agent"),
    app_commands.Choice(name="Field Agent III", value="Field Agent III"),
    app_commands.Choice(name="Field Agent II", value="Field Agent II"),
    app_commands.Choice(name="Field Agent I", value="Field Agent I"),
    app_commands.Choice(name="Trainee Agent", value="Trainee Agent"),
]


def _normalize_rank_key(rank_name: str) -> str:
    cleaned = re.sub(r"\s+", " ", (rank_name or "").strip().lower())
    return cleaned.replace("filed", "field")


def resolve_local_file(primary_name: str, extra_names: list):
    for name in [primary_name] + list(extra_names):
        if name and os.path.isfile(name):
            return name
    return None


def find_panel_thumb_path():
    return resolve_local_file(
        HR_PANEL_THUMB_FILE,
        ["fbi_thumb.png", "fib_thumb.png", "fib_logo.png", "fib_logo.jpg", "fib.png", "fib.jpg"],
    )


def find_panel_footer_icon_path():
    return resolve_local_file(
        HR_PANEL_FOOTER_ICON_FILE,
        ["fbi_thumb.png", "fib_thumb.png", "fib_logo.png", "fib_logo.jpg", "fib.png", "fib.jpg"],
    )


def find_panel_banner_path():
    return resolve_local_file(
        HR_PANEL_BANNER_FILE,
        ["fib_bnr.jpeg", "fib_bnr.jpg", "bnr_fib.jpg", "bnr_fib.png", "bnr fib.jpg", "bnr fib.png"],
    )


def load_data():
    if not os.path.exists(DATA_FILE):
        initial = {"blacklist": {}}
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(initial, f, ensure_ascii=False, indent=2)
        return initial
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        data.setdefault("blacklist", {})
        return data


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_empty_slot_name(val: str) -> bool:
    clean = (val or "").strip()
    return clean == "" or clean == "-"


async def send_command_log(
    guild: discord.Guild,
    command_name: str,
    executor: discord.abc.User,
    color: discord.Color,
    target: discord.abc.User = None,
    details: str = None,
    channel_info: str = None,
    used_channel: discord.abc.Messageable = None,
):
    if not LOG_CHANNEL_ID or not guild:
        return

    log_channel = guild.get_channel(LOG_CHANNEL_ID) or bot.get_channel(LOG_CHANNEL_ID)
    if not log_channel:
        return

    lines = [
        f"الأمر /{command_name}",
        f"بواسطة {executor.mention} {executor.id}",
    ]

    if target:
        lines.append(f"العميل {target.mention} {target.id}")

    if used_channel and hasattr(used_channel, "mention"):
        lines.append(f"الروم {used_channel.mention}")

    if channel_info:
        lines.append(f"الرومات {channel_info}")

    if details:
        lines.append(f"التفاصيل {details}")

    embed = discord.Embed(
        title="سجل أوامر البوت",
        description="\n".join(lines),
        color=color,
        timestamp=datetime.now(timezone.utc),
    )

    try:
        await log_channel.send(embed=embed)
    except Exception as e:
        print(f"Log send error: {e}")


def has_permission(user) -> bool:
    if getattr(user, "id", None) in ALLOWED_USER_IDS:
        return True
    roles = getattr(user, "roles", None)
    if roles:
        return discord.utils.get(roles, id=ALLOWED_ROLE_ID) is not None
    return False


def has_promote_permission(user) -> bool:
    if getattr(user, "id", None) in ALLOWED_USER_IDS:
        return True
    roles = getattr(user, "roles", None)
    if roles:
        if PROMOTE_ROLE_ID and discord.utils.get(roles, id=PROMOTE_ROLE_ID) is not None:
            return True
        return discord.utils.get(roles, id=ALLOWED_ROLE_ID) is not None
    return False


def can_request_hr(user) -> bool:
    if getattr(user, "id", None) in ALLOWED_USER_IDS:
        return True
    roles = getattr(user, "roles", None)
    if roles:
        return any(r.id in HR_REQUEST_ROLE_IDS for r in roles)
    return False


def can_approve_hr(user) -> bool:
    if getattr(user, "id", None) in ALLOWED_USER_IDS:
        return True
    roles = getattr(user, "roles", None)
    if roles:
        return discord.utils.get(roles, id=HR_APPROVER_ROLE_ID) is not None
    return False


def detect_member_rank_section(member: discord.Member):
    for section in RANK_ROLE_SECTIONS:
        if any(r.id == section["role_id"] for r in member.roles):
            return section
    return None


def get_rank_section_by_name(rank_name: str):
    target_key = _normalize_rank_key(rank_name)
    for section in RANK_ROLE_SECTIONS:
        if _normalize_rank_key(section["name"]) == target_key:
            return section
    return None


def format_unit_nickname(unit_code: str, character_name: str) -> str:
    clean_unit = (unit_code or "").strip().upper()
    match = re.match(r'^([A-Z]+)-?(\d+)$', clean_unit)
    if match:
        prefix, num = match.groups()
        formatted_unit = f"{prefix}-{num}"
    else:
        formatted_unit = clean_unit
    return f"{formatted_unit} | {character_name.strip()}"[:32]


def format_fired_nickname(character_name: str) -> str:
    return f"Fired | {character_name.strip()}"[:32]


async def apply_member_rank_role(guild: discord.Guild, member: discord.Member, target_rank_name: str):
    if not guild or not member:
        return
    rank_section = get_rank_section_by_name(target_rank_name)
    if not rank_section:
        return
    target_role = guild.get_role(rank_section["role_id"])
    if not target_role:
        return
    rank_role_ids = {s["role_id"] for s in RANK_ROLE_SECTIONS}
    roles_to_remove = [r for r in member.roles if r.id in rank_role_ids and r.id != target_role.id]
    if roles_to_remove:
        try:
            await member.remove_roles(*roles_to_remove)
        except Exception:
            pass
    if target_role not in member.roles:
        try:
            await member.add_roles(target_role)
        except Exception:
            pass


async def apply_fired_state(guild: discord.Guild, member: discord.Member, character_name: str):
    nick_status = "تم تحديث الإسم"
    roles_status = "تم تحديث الرتب"

    if not guild or not member:
        return "العميل غير موجود في السيرفر", "غير متاح"

    new_nick = format_fired_nickname(character_name)
    try:
        await member.edit(nick=new_nick)
        nick_status = new_nick
    except Exception as e:
        nick_status = f"تعذر تغيير الإسم {e}"

    fired_role = guild.get_role(FIRED_ROLE_ID)
    removable_roles = [
        r for r in member.roles
        if not r.is_default() and not r.managed and r.id != FIRED_ROLE_ID
    ]

    try:
        if removable_roles:
            await member.remove_roles(*removable_roles)
        if fired_role and fired_role not in member.roles:
            await member.add_roles(fired_role)
        roles_status = fired_role.name if fired_role else str(FIRED_ROLE_ID)
    except Exception as e:
        roles_status = f"تعذر تحديث الرتب {e}"

    return nick_status, roles_status


def _to_col_letter(idx: int) -> str:
    letters = ""
    idx += 1
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _open_sheet_and_map():
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError("ملف credentials.json غير موجود بجانب البوت")

    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    client = gspread.authorize(creds)
    spreadsheet = client.open_by_url(SHEET_URL)
    worksheet = spreadsheet.get_worksheet(0)
    all_values = worksheet.get_all_values()

    header_row_idx = None
    col_map = {}

    for r_idx, row in enumerate(all_values):
        normalized = [c.strip().lower() for c in row]
        has_name = ("name" in normalized) or ("character name" in normalized)
        has_rank = "rank" in normalized
        if has_name and has_rank:
            header_row_idx = r_idx
            for c_idx, col_title in enumerate(normalized):
                if col_title in ("badge", "unit"):
                    col_map["unit"] = c_idx
                elif col_title in ("name", "character name"):
                    col_map["character_name"] = c_idx
                elif col_title == "rank":
                    col_map["rank"] = c_idx
                elif col_title in ("citizen id", "citizenid"):
                    col_map["citizen_id"] = c_idx
                elif col_title in ("dis id", "copy user id", "user id", "discord id"):
                    col_map["user_id"] = c_idx
                elif col_title in ("discord user name", "discord username", "discord name"):
                    col_map["discord_username"] = c_idx
            break

    if header_row_idx is None:
        raise ValueError("لم يتم العثور على صف العناوين في الجدول")

    for required_key in ("unit", "character_name", "rank", "citizen_id", "user_id"):
        if required_key not in col_map:
            raise ValueError(f"العمود المطلوب غير موجود في الجدول {required_key}")

    return worksheet, all_values, header_row_idx, col_map


def _assign_hr_slot_sync(rank_name: str, character_name: str, citizen_id: str, user_id: int, discord_username: str):
    worksheet, all_values, header_row_idx, col_map = _open_sheet_and_map()

    clean_char_lower = character_name.strip().lower()
    str_user_id = str(user_id).strip()

    for r_idx in range(header_row_idx + 1, len(all_values)):
        row = all_values[r_idx]
        existing_uid = row[col_map["user_id"]].strip() if len(row) > col_map["user_id"] else ""
        existing_char_raw = row[col_map["character_name"]].strip() if len(row) > col_map["character_name"] else ""
        existing_char = "" if is_empty_slot_name(existing_char_raw) else existing_char_raw.lower()
        if (str_user_id and str_user_id != "0" and existing_uid == str_user_id) or (clean_char_lower and existing_char == clean_char_lower):
            raise ValueError("البيانات مسجلة مسبقا في الجدول")

    target_rank_key = _normalize_rank_key(rank_name)

    for r_idx in range(header_row_idx + 1, len(all_values)):
        row = all_values[r_idx]
        row_rank_key = _normalize_rank_key(row[col_map["rank"]]) if len(row) > col_map["rank"] else ""
        row_char = row[col_map["character_name"]].strip() if len(row) > col_map["character_name"] else ""
        row_unit = row[col_map["unit"]].strip() if len(row) > col_map["unit"] else ""

        if row_rank_key == target_rank_key and is_empty_slot_name(row_char):
            sheet_row_num = r_idx + 1

            batch_updates = [
                {
                    "range": f"{_to_col_letter(col_map['character_name'])}{sheet_row_num}",
                    "values": [[character_name.strip()]],
                },
                {
                    "range": f"{_to_col_letter(col_map['citizen_id'])}{sheet_row_num}",
                    "values": [[citizen_id.strip()]],
                },
                {
                    "range": f"{_to_col_letter(col_map['user_id'])}{sheet_row_num}",
                    "values": [[str_user_id]],
                },
            ]
            if "discord_username" in col_map:
                batch_updates.append({
                    "range": f"{_to_col_letter(col_map['discord_username'])}{sheet_row_num}",
                    "values": [[discord_username]],
                })

            worksheet.batch_update(batch_updates)

            return {
                "row": sheet_row_num,
                "unit": row_unit,
            }

    raise LookupError(f"لا يوجد مكان شاغر متاح لرتبة {rank_name} في الجدول")


def _promote_transfer_member_sync(target_rank_name: str, user_id: int, discord_username: str, fallback_char_name: str = ""):
    worksheet, all_values, header_row_idx, col_map = _open_sheet_and_map()

    str_user_id = str(user_id).strip()
    old_row_idx = None
    old_char_name = ""
    old_citizen_id = ""
    old_rank_name = ""
    old_unit = ""

    for r_idx in range(header_row_idx + 1, len(all_values)):
        row = all_values[r_idx]
        existing_uid = row[col_map["user_id"]].strip() if len(row) > col_map["user_id"] else ""
        if str_user_id and existing_uid == str_user_id:
            old_row_idx = r_idx
            raw_c = row[col_map["character_name"]].strip() if len(row) > col_map["character_name"] else ""
            old_char_name = "" if is_empty_slot_name(raw_c) else raw_c
            old_citizen_id = row[col_map["citizen_id"]].strip() if len(row) > col_map["citizen_id"] else ""
            old_rank_name = row[col_map["rank"]].strip() if len(row) > col_map["rank"] else ""
            old_unit = row[col_map["unit"]].strip() if len(row) > col_map["unit"] else ""
            break

    char_to_use = (old_char_name or fallback_char_name).strip()
    if not char_to_use or char_to_use == "-":
        raise ValueError("لم يتم العثور على بيانات العميل في الجدول")

    target_rank_key = _normalize_rank_key(target_rank_name)
    target_row_idx = None
    target_unit = ""

    for r_idx in range(header_row_idx + 1, len(all_values)):
        if old_row_idx is not None and r_idx == old_row_idx:
            continue
        row = all_values[r_idx]
        row_rank_key = _normalize_rank_key(row[col_map["rank"]]) if len(row) > col_map["rank"] else ""
        row_char = row[col_map["character_name"]].strip() if len(row) > col_map["character_name"] else ""
        if row_rank_key == target_rank_key and is_empty_slot_name(row_char):
            target_row_idx = r_idx
            target_unit = row[col_map["unit"]].strip() if len(row) > col_map["unit"] else ""
            break

    if target_row_idx is None:
        raise LookupError(f"لا يوجد مكان شاغر متاح لرتبة {target_rank_name} في الجدول")

    batch_updates = []
    target_sheet_row = target_row_idx + 1
    batch_updates.append({
        "range": f"{_to_col_letter(col_map['character_name'])}{target_sheet_row}",
        "values": [[char_to_use]],
    })
    batch_updates.append({
        "range": f"{_to_col_letter(col_map['citizen_id'])}{target_sheet_row}",
        "values": [[old_citizen_id]],
    })
    batch_updates.append({
        "range": f"{_to_col_letter(col_map['user_id'])}{target_sheet_row}",
        "values": [[str_user_id]],
    })
    if "discord_username" in col_map:
        batch_updates.append({
            "range": f"{_to_col_letter(col_map['discord_username'])}{target_sheet_row}",
            "values": [[discord_username]],
        })

    old_sheet_row = None
    if old_row_idx is not None:
        old_sheet_row = old_row_idx + 1
        batch_updates.append({
            "range": f"{_to_col_letter(col_map['character_name'])}{old_sheet_row}",
            "values": [[""]],
        })
        batch_updates.append({
            "range": f"{_to_col_letter(col_map['citizen_id'])}{old_sheet_row}",
            "values": [[""]],
        })
        batch_updates.append({
            "range": f"{_to_col_letter(col_map['user_id'])}{old_sheet_row}",
            "values": [[""]],
        })
        if "discord_username" in col_map:
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['discord_username'])}{old_sheet_row}",
                "values": [[""]],
            })

    worksheet.batch_update(batch_updates)

    return {
        "character_name": char_to_use,
        "old_rank": old_rank_name or "غير مسجل",
        "old_row": old_sheet_row,
        "old_unit": old_unit,
        "new_rank": target_rank_name,
        "new_row": target_sheet_row,
        "new_unit": target_unit,
    }


def _fire_member_from_sheet_sync(user_id: int, fallback_char_name: str = ""):
    worksheet, all_values, header_row_idx, col_map = _open_sheet_and_map()

    str_user_id = str(user_id).strip()
    matched_row_idx = None
    char_name = ""
    old_rank = ""
    old_unit = ""

    for r_idx in range(header_row_idx + 1, len(all_values)):
        row = all_values[r_idx]
        existing_uid = row[col_map["user_id"]].strip() if len(row) > col_map["user_id"] else ""
        if str_user_id and existing_uid == str_user_id:
            matched_row_idx = r_idx
            raw_c = row[col_map["character_name"]].strip() if len(row) > col_map["character_name"] else ""
            char_name = "" if is_empty_slot_name(raw_c) else raw_c
            old_rank = row[col_map["rank"]].strip() if len(row) > col_map["rank"] else ""
            old_unit = row[col_map["unit"]].strip() if len(row) > col_map["unit"] else ""
            break

    sheet_row_num = None
    removed_from_sheet = False

    if matched_row_idx is not None:
        sheet_row_num = matched_row_idx + 1
        batch_updates = [
            {
                "range": f"{_to_col_letter(col_map['character_name'])}{sheet_row_num}",
                "values": [[""]],
            },
            {
                "range": f"{_to_col_letter(col_map['citizen_id'])}{sheet_row_num}",
                "values": [[""]],
            },
            {
                "range": f"{_to_col_letter(col_map['user_id'])}{sheet_row_num}",
                "values": [[""]],
            },
        ]
        if "discord_username" in col_map:
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['discord_username'])}{sheet_row_num}",
                "values": [[""]],
            })
        worksheet.batch_update(batch_updates)
        removed_from_sheet = True

    final_char_name = (char_name or fallback_char_name).strip() or str(user_id)

    return {
        "removed_from_sheet": removed_from_sheet,
        "row": sheet_row_num,
        "old_rank": old_rank or "غير مسجل",
        "old_unit": old_unit or "بدون رمز",
        "character_name": final_char_name,
    }


def _compact_rank_slots_sync(rank_name: str):
    worksheet, all_values, header_row_idx, col_map = _open_sheet_and_map()

    target_rank_key = _normalize_rank_key(rank_name)
    rank_row_indices = []
    occupied_entries = []

    for r_idx in range(header_row_idx + 1, len(all_values)):
        row = all_values[r_idx]
        row_rank_key = _normalize_rank_key(row[col_map["rank"]]) if len(row) > col_map["rank"] else ""
        if row_rank_key == target_rank_key:
            rank_row_indices.append(r_idx)
            char_val = row[col_map["character_name"]].strip() if len(row) > col_map["character_name"] else ""
            if not is_empty_slot_name(char_val):
                occupied_entries.append({
                    "source_r_idx": r_idx,
                    "character_name": char_val,
                    "citizen_id": row[col_map["citizen_id"]].strip() if len(row) > col_map["citizen_id"] else "",
                    "user_id": row[col_map["user_id"]].strip() if len(row) > col_map["user_id"] else "",
                    "discord_username": row[col_map["discord_username"]].strip() if "discord_username" in col_map and len(row) > col_map["discord_username"] else "",
                })

    if not rank_row_indices:
        raise LookupError(f"لم يتم العثور على صفوف لرتبة {rank_name} في الجدول")

    moved_count = 0
    updated_members = []
    batch_updates = []

    for pos, r_idx in enumerate(rank_row_indices):
        sheet_row_num = r_idx + 1
        row_unit = all_values[r_idx][col_map["unit"]].strip() if len(all_values[r_idx]) > col_map["unit"] else ""
        prev_char = all_values[r_idx][col_map["character_name"]].strip() if len(all_values[r_idx]) > col_map["character_name"] else ""

        if pos < len(occupied_entries):
            entry = occupied_entries[pos]
            if prev_char != entry["character_name"]:
                moved_count += 1

            batch_updates.append({
                "range": f"{_to_col_letter(col_map['character_name'])}{sheet_row_num}",
                "values": [[entry["character_name"]]],
            })
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['citizen_id'])}{sheet_row_num}",
                "values": [[entry["citizen_id"]]],
            })
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['user_id'])}{sheet_row_num}",
                "values": [[entry["user_id"]]],
            })
            if "discord_username" in col_map:
                batch_updates.append({
                    "range": f"{_to_col_letter(col_map['discord_username'])}{sheet_row_num}",
                    "values": [[entry["discord_username"]]],
                })

            uid_int = int(entry["user_id"]) if entry["user_id"].isdigit() else None
            updated_members.append({
                "user_id": uid_int,
                "character_name": entry["character_name"],
                "unit": row_unit,
            })
        else:
            if not is_empty_slot_name(prev_char):
                moved_count += 1
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['character_name'])}{sheet_row_num}",
                "values": [[""]],
            })
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['citizen_id'])}{sheet_row_num}",
                "values": [[""]],
            })
            batch_updates.append({
                "range": f"{_to_col_letter(col_map['user_id'])}{sheet_row_num}",
                "values": [[""]],
            })
            if "discord_username" in col_map:
                batch_updates.append({
                    "range": f"{_to_col_letter(col_map['discord_username'])}{sheet_row_num}",
                    "values": [[""]],
                })

    if batch_updates:
        worksheet.batch_update(batch_updates)

    return {
        "total_slots": len(rank_row_indices),
        "occupied_count": len(occupied_entries),
        "moved_count": moved_count,
        "updated_members": updated_members,
    }


class HRRequestModal(discord.ui.Modal, title="طلب HR"):
    character_name = discord.ui.TextInput(
        label="Character Name",
        placeholder=" اسم الشخصية",
        required=True,
        max_length=50,
    )
    citizen_id = discord.ui.TextInput(
        label="Citizen ID",
        placeholder=" Citizen ID",
        required=True,
        max_length=30,
    )

    def __init__(self, rank_name: str):
        super().__init__()
        self.rank_name = rank_name

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        review_channel = None
        if guild:
            review_channel = guild.get_channel(HR_REVIEW_CHANNEL_ID)
            if not review_channel:
                try:
                    review_channel = await guild.fetch_channel(HR_REVIEW_CHANNEL_ID)
                except Exception:
                    review_channel = None
        if not review_channel:
            review_channel = bot.get_channel(HR_REVIEW_CHANNEL_ID)

        if not review_channel:
            await interaction.response.send_message("لم يتم العثور على روم مراجعة HR", ephemeral=True)
            return

        if guild and guild.me:
            perms = review_channel.permissions_for(guild.me)
            if not perms.view_channel or not perms.send_messages:
                await interaction.response.send_message("البوت لا يمتلك صلاحية الدخول أو الإرسال في روم مراجعة HR", ephemeral=True)
                return

        char_val = self.character_name.value.strip()
        cit_val = self.citizen_id.value.strip()
        user = interaction.user

        embed = discord.Embed(
            title="طلب  HR ",
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(name="المتقدم", value=f"{user.mention}", inline=True)
        embed.add_field(name="الرتبة", value=f"{self.rank_name}", inline=True)
        embed.add_field(name="Character Name", value=f"{char_val}", inline=True)
        embed.add_field(name="Citizen ID", value=f"{cit_val}", inline=True)
        embed.add_field(name="Dis ID", value=f"{user.id}", inline=True)
        embed.add_field(name="Discord User Name", value=f"{user.name}", inline=True)

        view = HRReviewView(
            applicant_id=user.id,
            rank_name=self.rank_name,
            character_name=char_val,
            citizen_id=cit_val,
            discord_username=user.name,
        )

        try:
            await review_channel.send(embed=embed, view=view)
        except discord.Forbidden:
            await interaction.response.send_message("تعذر إرسال الطلب لأن البوت لا يمتلك صلاحية الوصول أو الإرسال في روم المراجعة", ephemeral=True)
            return
        except Exception as e:
            await interaction.response.send_message(f"حدث خطأ أثناء إرسال الطلب {e}", ephemeral=True)
            return

        await interaction.response.send_message("تم إرسال طلبك بنجاح", ephemeral=True)


class HRReviewView(discord.ui.View):
    def __init__(self, applicant_id: int, rank_name: str, character_name: str, citizen_id: str, discord_username: str):
        super().__init__(timeout=None)
        self.applicant_id = applicant_id
        self.rank_name = rank_name
        self.character_name = character_name
        self.citizen_id = citizen_id
        self.discord_username = discord_username
        self.processed = False

    def _lock_buttons(self):
        for child in self.children:
            child.disabled = True

    @discord.ui.button(label="موافقة", style=discord.ButtonStyle.success, custom_id="hr_approve_btn")
    async def approve_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_approve_hr(interaction.user):
            await interaction.response.send_message("عذرا لا تمتلك صلاحية الموافقة على الطلبات", ephemeral=True)
            return

        if self.processed or all(getattr(c, "disabled", False) for c in self.children):
            await interaction.response.send_message("تم التعامل مع هذا الطلب مسبقا", ephemeral=True)
            return

        self.processed = True
        self._lock_buttons()

        base_embed = interaction.message.embeds[0].copy() if interaction.message and interaction.message.embeds else discord.Embed(title="طلب  HR ")
        pending_embed = base_embed.copy()
        pending_embed.color = discord.Color.blurple()
        pending_embed.add_field(name="الحالة", value=f"جاري التنفيذ بواسطة {interaction.user.mention}", inline=False)

        await interaction.response.edit_message(embed=pending_embed, view=self)

        try:
            result = await asyncio.to_thread(
                _assign_hr_slot_sync,
                self.rank_name,
                self.character_name,
                self.citizen_id,
                self.applicant_id,
                self.discord_username,
            )
        except Exception as e:
            failed_embed = base_embed.copy()
            failed_embed.color = discord.Color.red()
            failed_embed.add_field(name="الحالة", value=f"تعذر التسجيل {e}", inline=False)
            await interaction.message.edit(embed=failed_embed, view=self)
            await interaction.followup.send(f"تعذر تنفيذ الإضافة في الجدول {e}", ephemeral=True)
            return

        member = interaction.guild.get_member(self.applicant_id) if interaction.guild else None
        new_nick = format_unit_nickname(result["unit"], self.character_name)
        nick_status = "تم تحديث الإسم"

        if member:
            try:
                await member.edit(nick=new_nick)
                nick_status = f"{new_nick}"
            except Exception as e:
                nick_status = f"تعذر تغيير الإسم {e}"
        else:
            nick_status = "العميل غير موجود في السيرفر"

        updated_embed = base_embed.copy()
        updated_embed.color = discord.Color.green()
        updated_embed.add_field(name="الحالة", value=f"تمت الموافقة بواسطة {interaction.user.mention}", inline=False)
        updated_embed.add_field(name="الصف والبادج", value=f"Row {result['row']} Badge {result['unit']}", inline=True)
        updated_embed.add_field(name="الإسم", value=nick_status, inline=True)

        await interaction.message.edit(embed=updated_embed, view=self)

        if member:
            try:
                await member.send(f"تمت الموافقة على طلب HR الخاص بك وتم تسجيلك في الجدول تحت رتبة {self.rank_name}")
            except Exception:
                pass

        await send_command_log(
            interaction.guild,
            "hr-approve",
            interaction.user,
            discord.Color.green(),
            target=member,
            details=f"الرتبة {self.rank_name} الاسم {self.character_name} الصف {result['row']} النك نيم {nick_status}",
            used_channel=interaction.channel,
        )

    @discord.ui.button(label="رفض", style=discord.ButtonStyle.danger, custom_id="hr_reject_btn")
    async def reject_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_approve_hr(interaction.user):
            await interaction.response.send_message("عذرا لا تمتلك صلاحية رفض الطلبات", ephemeral=True)
            return

        if self.processed or all(getattr(c, "disabled", False) for c in self.children):
            await interaction.response.send_message("تم التعامل مع هذا الطلب مسبقا", ephemeral=True)
            return

        self.processed = True
        self._lock_buttons()

        base_embed = interaction.message.embeds[0].copy() if interaction.message and interaction.message.embeds else discord.Embed(title="طلب  HR ")
        updated_embed = base_embed.copy()
        updated_embed.color = discord.Color.red()
        updated_embed.add_field(name="الحالة", value=f"تم الرفض بواسطة {interaction.user.mention}", inline=False)

        await interaction.response.edit_message(embed=updated_embed, view=self)

        member = interaction.guild.get_member(self.applicant_id) if interaction.guild else None
        if member:
            try:
                await member.send(f"تم رفض طلب HR الخاص بك لرتبة {self.rank_name}")
            except Exception:
                pass

        await send_command_log(
            interaction.guild,
            "hr-reject",
            interaction.user,
            discord.Color.red(),
            target=member,
            details=f"الرتبة {self.rank_name} الاسم {self.character_name}",
            used_channel=interaction.channel,
        )


class HRPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="تقديم طلب HR", style=discord.ButtonStyle.danger, custom_id="hr_request_panel_btn")
    async def open_hr_modal(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not isinstance(interaction.user, discord.Member) or not can_request_hr(interaction.user):
            await interaction.response.send_message("عذرا لا تمتلك صلاحية استخدام هذا الزر", ephemeral=True)
            return

        section = detect_member_rank_section(interaction.user)
        if not section:
            await interaction.response.send_message("لم يتم العثور على رتبة وظيفية مطابقة لحسابك", ephemeral=True)
            return

        await interaction.response.send_modal(HRRequestModal(rank_name=section["name"]))


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    print(f"Slash command error {interaction.command.name if interaction.command else 'unknown'} {error}")
    if not interaction.response.is_done():
        await interaction.response.send_message(f"حدث خطأ {error}", ephemeral=True)
    else:
        await interaction.followup.send(f"حدث خطأ {error}", ephemeral=True)


@bot.event
async def on_member_join(member: discord.Member):
    if not BLACKLIST_ROLE_ID:
        return
    data = load_data()
    if str(member.id) in data.get("blacklist", {}):
        role = member.guild.get_role(BLACKLIST_ROLE_ID)
        if role and role not in member.roles:
            try:
                await member.add_roles(role, reason="Auto re-apply blacklist on rejoin")
            except Exception as e:
                print(f"Blacklist rejoin error: {e}")


@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    if not BLACKLIST_ROLE_ID:
        return
    if before.roles == after.roles:
        return
    data = load_data()
    if str(after.id) in data.get("blacklist", {}):
        role = after.guild.get_role(BLACKLIST_ROLE_ID)
        if role and role in before.roles and role not in after.roles:
            try:
                await after.add_roles(role, reason="Protected blacklist role")
            except Exception as e:
                print(f"Blacklist protect error: {e}")


@bot.event
async def on_ready():
    bot.add_view(HRPanelView())
    bot.add_view(HRReviewView(0, "", "", "", ""))
    await bot.tree.sync()
    print(f"البوت متصل {bot.user.name}")


@bot.tree.command(name="hr-panel", description="إرسال لوحة طلب HR")
async def hr_panel_slash(interaction: discord.Interaction):
    if not has_permission(interaction.user):
        await interaction.response.send_message("عذرا لا تمتلك الصلاحية لاستخدام هذا الأمر", ephemeral=True)
        return

    embed = discord.Embed(
        title="Federal Investigation Bureau | HR System",
        description=(
            "**نظام تسجيل بيانات العملاء في سجلات مكتب التحقيقات الفيدرالي** \n\n"
            "المعلومات المطلوبة عند التقديم :\n"
            "Character Name\n"
            "Citizen ID\n\n"
            "ملاحظة : \n\n"
            "التلاعب في البيانات المدخلة يعرضك للمحاسبة !! "
        ),
        color=discord.Color.dark_theme(),
    )

    files = []

    thumb_path = find_panel_thumb_path()
    if thumb_path:
        t_ext = os.path.splitext(thumb_path)[1].lower() or ".png"
        thumb_name = f"thumb_fib{t_ext}"
        files.append(discord.File(thumb_path, filename=thumb_name))
        thumb_url = f"attachment://{thumb_name}"
    else:
        thumb_url = HR_PANEL_THUMB_URL

    if thumb_url:
        embed.set_thumbnail(url=thumb_url)

    banner_path = find_panel_banner_path()
    if banner_path:
        b_ext = os.path.splitext(banner_path)[1].lower() or ".jpeg"
        banner_name = f"banner_fib{b_ext}"
        files.append(discord.File(banner_path, filename=banner_name))
        banner_url = f"attachment://{banner_name}"
    else:
        banner_url = HR_PANEL_BANNER_URL

    if banner_url:
        embed.set_image(url=banner_url)

    footer_icon_path = find_panel_footer_icon_path()
    if footer_icon_path:
        f_ext = os.path.splitext(footer_icon_path)[1].lower() or ".png"
        footer_name = f"footer_fib{f_ext}"
        files.append(discord.File(footer_icon_path, filename=footer_name))
        embed.set_footer(text="Federal Investigation Bureau HR System", icon_url=f"attachment://{footer_name}")
    elif HR_PANEL_FOOTER_ICON_URL:
        embed.set_footer(text="Federal Investigation Bureau HR System", icon_url=HR_PANEL_FOOTER_ICON_URL)
    elif thumb_url:
        embed.set_footer(text="Federal Investigation Bureau HR System", icon_url=thumb_url)
    else:
        embed.set_footer(text="Federal Investigation Bureau HR System")

    if files:
        await interaction.response.send_message(embed=embed, files=files, view=HRPanelView())
    else:
        await interaction.response.send_message(embed=embed, view=HRPanelView())


@bot.tree.command(name="promote", description="ترقية ونقل عميل إلى رتبة جديدة وتحديث بياناته واسمه")
@app_commands.describe(
    member="العميل المطلوب ترقيته ونقله",
    rank="الرتبة الجديدة المطلوبة",
)
@app_commands.choices(rank=RANK_CHOICES)
async def promote_slash(
    interaction: discord.Interaction,
    member: discord.Member,
    rank: app_commands.Choice[str],
):
    if not has_promote_permission(interaction.user):
        await interaction.response.send_message("عذرا لا تمتلك الصلاحية لاستخدام هذا الأمر", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    target_rank_name = rank.value
    guild = interaction.guild

    try:
        fallback_name = ""
        if member.nick and "|" in member.nick:
            fallback_name = member.nick.split("|", 1)[1].strip()
        elif member.display_name:
            fallback_name = member.display_name.strip()

        result = await asyncio.to_thread(
            _promote_transfer_member_sync,
            target_rank_name,
            member.id,
            member.name,
            fallback_name,
        )

        nick_status = "تم تحديث الإسم"
        if guild:
            new_nick = format_unit_nickname(result["new_unit"], result["character_name"])
            try:
                await member.edit(nick=new_nick)
                nick_status = new_nick
            except Exception as e:
                nick_status = f"تعذر تغيير الإسم {e}"

            await apply_member_rank_role(guild, member, target_rank_name)

        await interaction.followup.send(
            f"تم نقل {member.mention} ({result['character_name']}) من {result['old_rank']} إلى {result['new_rank']} الصف {result['new_row']} البادج {result['new_unit']} الإسم {nick_status}",
            ephemeral=True,
        )

        await send_command_log(
            guild,
            "promote",
            interaction.user,
            discord.Color.green(),
            target=member,
            details=f"الاسم {result['character_name']} من {result['old_rank']} إلى {result['new_rank']} الصف {result['new_row']} البادج {result['new_unit']} النك نيم {nick_status}",
            used_channel=interaction.channel,
        )

    except Exception as e:
        await interaction.followup.send(f"حدث خطأ أثناء تنفيذ الترقية والنقل {e}", ephemeral=True)


@bot.tree.command(name="violation", description="فصل عميل وإزالته من الجدول وتحديث رتبته واسمه")
@app_commands.describe(member="العميل المطلوب فصله")
async def violation_slash(interaction: discord.Interaction, member: discord.Member):
    if not has_permission(interaction.user):
        await interaction.response.send_message("عذرا لا تمتلك الصلاحية لاستخدام هذا الأمر", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    guild = interaction.guild

    try:
        fallback_name = ""
        if member.nick and "|" in member.nick:
            fallback_name = member.nick.split("|", 1)[1].strip()
        elif member.display_name:
            fallback_name = member.display_name.strip()

        result = await asyncio.to_thread(
            _fire_member_from_sheet_sync,
            member.id,
            fallback_name,
        )

        nick_status, roles_status = await apply_fired_state(guild, member, result["character_name"])
        sheet_info = f"الصف {result['row']}" if result["removed_from_sheet"] else "غير موجود في الجدول"

        await interaction.followup.send(
            f"تم فصل {member.mention} ({result['character_name']}) {sheet_info} الرتبة السابقة {result['old_rank']} الإسم {nick_status} الرتبة {roles_status}",
            ephemeral=True,
        )

        await send_command_log(
            guild,
            "violation",
            interaction.user,
            discord.Color.red(),
            target=member,
            details=f"الاسم {result['character_name']} {sheet_info} الرتبة السابقة {result['old_rank']} النك نيم {nick_status} الرتبة {roles_status}",
            used_channel=interaction.channel,
        )

    except Exception as e:
        await interaction.followup.send(f"حدث خطأ أثناء تنفيذ الفصل {e}", ephemeral=True)


@bot.tree.command(name="update", description="ترتيب كامل أعضاء الرتبة المحددة وتحديث خاناتها وأكوادها في الجدول")
@app_commands.describe(rank="اسم الرتبة المراد ترتيب كامل أعضائها")
@app_commands.choices(rank=RANK_CHOICES)
async def update_slash(interaction: discord.Interaction, rank: app_commands.Choice[str]):
    if not has_permission(interaction.user):
        await interaction.response.send_message("عذرا لا تمتلك الصلاحية لاستخدام هذا الأمر", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    target_rank_name = rank.value
    guild = interaction.guild

    try:
        result = await asyncio.to_thread(_compact_rank_slots_sync, target_rank_name)

        nick_updates = 0
        role_updates = 0
        if guild:
            for item in result["updated_members"]:
                uid = item.get("user_id")
                if not uid:
                    continue
                m_obj = guild.get_member(uid)
                if not m_obj:
                    continue
                await apply_member_rank_role(guild, m_obj, target_rank_name)
                role_updates += 1
                if item.get("unit"):
                    new_nick = format_unit_nickname(item["unit"], item["character_name"])
                    try:
                        await m_obj.edit(nick=new_nick)
                        nick_updates += 1
                    except Exception:
                        pass

        await interaction.followup.send(
            f"تم ترتيب كامل أعضاء رتبة {target_rank_name} المسجلون {result['occupied_count']} من أصل {result['total_slots']} الصفوف المحدثة {result['moved_count']} الأسماء المحدثة {nick_updates} الرتب المحدثة {role_updates}",
            ephemeral=True,
        )

        await send_command_log(
            guild,
            "update",
            interaction.user,
            discord.Color.blurple(),
            details=f"ترتيب كامل أعضاء رتبة {target_rank_name} المسجلون {result['occupied_count']} من {result['total_slots']} المحدثة {result['moved_count']} الأسماء {nick_updates} الرتب {role_updates}",
            used_channel=interaction.channel,
        )

    except Exception as e:
        await interaction.followup.send(f"حدث خطأ أثناء تنفيذ التحديث {e}", ephemeral=True)


@bot.tree.command(name="blacklist", description="إضافة عميل إلى البلاك ليست وحماية الرتبة من الإزالة أو التحايل")
@app_commands.describe(member="الشخص المطلوب إضافته للبلاك ليست", reason="سبب البلاك ليست")
async def blacklist_slash(interaction: discord.Interaction, member: discord.Member, reason: str = "بدون سبب"):
    if not has_permission(interaction.user):
        await interaction.response.send_message("عذرا لا تمتلك الصلاحية لاستخدام هذا الأمر", ephemeral=True)
        return

    if not BLACKLIST_ROLE_ID:
        await interaction.response.send_message("لم يتم تعيين رقم رتبة البلاك ليست BLACKLIST_ROLE_ID في الكود بعد", ephemeral=True)
        return

    role = interaction.guild.get_role(BLACKLIST_ROLE_ID) if interaction.guild else None
    if not role:
        await interaction.response.send_message("لم يتم العثور على رتبة البلاك ليست في السيرفر", ephemeral=True)
        return

    data = load_data()
    data.setdefault("blacklist", {})[str(member.id)] = {
        "reason": reason,
        "by": interaction.user.id,
        "at": datetime.now(timezone.utc).isoformat(),
    }
    save_data(data)

    try:
        if role not in member.roles:
            await member.add_roles(role, reason=f"Blacklist by {interaction.user}: {reason}")
    except Exception as e:
        await interaction.response.send_message(f"تم تسجيله في البلاك ليست لكن تعذر إعطاء الرتبة {e}", ephemeral=True)
        return

    await interaction.response.send_message(f"تم إضافة {member.mention} إلى البلاك ليست السبب {reason}", ephemeral=True)
    await send_command_log(
        interaction.guild,
        "blacklist",
        interaction.user,
        discord.Color.dark_red(),
        target=member,
        details=f"السبب {reason}",
        used_channel=interaction.channel,
    )


@bot.tree.command(name="unblacklist", description="إزالة شخص من البلاك ليست ")
@app_commands.describe(member="الشخص المطلوب إزالته من البلاك ليست")
async def unblacklist_slash(interaction: discord.Interaction, member: discord.Member):
    if not has_permission(interaction.user):
        await interaction.response.send_message("عذرا لا تمتلك الصلاحية لاستخدام هذا الأمر", ephemeral=True)
        return

    data = load_data()
    existed = data.get("blacklist", {}).pop(str(member.id), None) is not None
    save_data(data)

    if BLACKLIST_ROLE_ID and interaction.guild:
        role = interaction.guild.get_role(BLACKLIST_ROLE_ID)
        if role and role in member.roles:
            try:
                await member.remove_roles(role, reason=f"Unblacklist by {interaction.user}")
            except Exception:
                pass

    msg = f"تم إزالة {member.mention} من البلاك ليست" if existed else f"{member.mention} لم يكن مسجلاً في البلاك ليست وتم التأكد من إزالة الرتبة"
    await interaction.response.send_message(msg, ephemeral=True)
    await send_command_log(
        interaction.guild,
        "unblacklist",
        interaction.user,
        discord.Color.green(),
        target=member,
        details="إزالة من البلاك ليست",
        used_channel=interaction.channel,
    )


async def health_check(request):
    if request.method == "HEAD":
        return web.Response(status=200)
    return web.Response(text="FIB Bot is alive and running 24/7!", status=200)


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"Keep-Alive web server running on port {port}")


def ensure_credentials_file():
    creds_json_env = os.environ.get("GOOGLE_CREDENTIALS_JSON")
    if creds_json_env and not os.path.exists(CREDENTIALS_FILE):
        with open(CREDENTIALS_FILE, "w", encoding="utf-8") as f:
            f.write(creds_json_env)


async def main():
    ensure_credentials_file()
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("متغير البيئة DISCORD_TOKEN غير موجود! أضفه في إعدادات Render.")
    await start_web_server()
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
