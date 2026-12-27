import json
import re
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple
from aiogram import Bot
from aiogram.types import Message, MessageEntity, User


def u16_len(s: str) -> int:
    return len((s or "").encode("utf-16-le")) // 2


def py_idx_to_u16(s: str, py_idx: int) -> int:
    return u16_len((s or "")[:py_idx])


class _HTMLRichParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: List[str] = []
        self.u16_pos: int = 0
        self.stack: List[Dict[str, Any]] = []
        self.entities: List[Dict[str, Any]] = []

    def handle_data(self, data: str):
        if not data:
            return
        self.parts.append(data)
        self.u16_pos += u16_len(data)

    def handle_starttag(self, tag: str, attrs):
        attrs_map = dict(attrs)
        t = tag.lower()
        mapping = {
            "b": "bold", "strong": "bold",
            "i": "italic", "em": "italic",
            "u": "underline",
            "s": "strikethrough", "strike": "strikethrough", "del": "strikethrough",
            "code": "code",
            "blockquote": "blockquote",
        }
        if t in mapping:
            self.stack.append({"type": mapping[t], "start": self.u16_pos})
        elif t == "pre":
            self.stack.append({"type": "pre", "start": self.u16_pos, "language": attrs_map.get("language")})
        elif t == "a" and attrs_map.get("href"):
            self.stack.append({"type": "text_link", "start": self.u16_pos, "url": attrs_map["href"]})
        elif t == "tg-emoji" and attrs_map.get("emoji-id"):
            self.stack.append({
                "type": "custom_emoji",
                "start": self.u16_pos,
                "custom_emoji_id": attrs_map["emoji-id"],
            })

    def handle_endtag(self, tag: str):
        t = tag.lower()
        mapping = {
            "b": "bold", "strong": "bold",
            "i": "italic", "em": "italic",
            "u": "underline",
            "s": "strikethrough", "strike": "strikethrough", "del": "strikethrough",
            "code": "code",
            "pre": "pre",
            "blockquote": "blockquote",
            "a": "text_link",
            "tg-emoji": "custom_emoji",
        }
        target = mapping.get(t)
        if not target:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["type"] == target:
                item = self.stack.pop(i)
                length = self.u16_pos - item["start"]
                if length > 0:
                    ent: Dict[str, Any] = {
                        "type": item["type"],
                        "offset": item["start"],
                        "length": length,
                    }
                    if "url" in item:
                        ent["url"] = item["url"]
                    if "custom_emoji_id" in item:
                        ent["custom_emoji_id"] = item["custom_emoji_id"]
                    if item.get("language"):
                        ent["language"] = item["language"]
                    self.entities.append(ent)
                break


def html_to_rich(html_str: str) -> Dict[str, Any]:
    parser = _HTMLRichParser()
    parser.feed(html_str or "")
    parser.close()
    return {"text": "".join(parser.parts), "entities": parser.entities}


def message_to_rich(message: Message, strip_edges: bool = False) -> Dict[str, Any]:
    raw_text = message.text if message.text is not None else (message.caption or "")
    raw_entities = message.entities if message.text is not None else (message.caption_entities or [])
    entities_list = [e.model_dump(exclude_none=True) for e in (raw_entities or [])]
    if not strip_edges:
        return {"text": raw_text, "entities": entities_list}
    lead_py = len(raw_text) - len(raw_text.lstrip())
    trimmed = raw_text.strip()
    lead_u16 = py_idx_to_u16(raw_text, lead_py)
    trimmed_u16 = u16_len(trimmed)
    shifted: List[Dict[str, Any]] = []
    for ent in entities_list:
        start = ent["offset"] - lead_u16
        end = start + ent["length"]
        if end <= 0 or start >= trimmed_u16:
            continue
        ns = max(0, start)
        ne = min(trimmed_u16, end)
        if ne > ns:
            c = dict(ent)
            c["offset"] = ns
            c["length"] = ne - ns
            shifted.append(c)
    return {"text": trimmed, "entities": shifted}


def serialize_rich(rich: Dict[str, Any]) -> str:
    return json.dumps(rich, ensure_ascii=False)


def deserialize_rich(raw: Any, fallback_html: bool = True) -> Dict[str, Any]:
    if isinstance(raw, dict) and "text" in raw:
        return {"text": raw.get("text") or "", "entities": list(raw.get("entities") or [])}
    if isinstance(raw, str):
        s = raw.strip()
        if s.startswith("{") and '"text"' in s:
            try:
                parsed = json.loads(s)
                if isinstance(parsed, dict) and "text" in parsed:
                    return {"text": parsed.get("text") or "", "entities": list(parsed.get("entities") or [])}
            except Exception:
                pass
        return html_to_rich(raw) if fallback_html else {"text": raw, "entities": []}
    return {"text": "", "entities": []}


def substitute_rich(template_rich: Dict[str, Any], replacements: Dict[str, Any]) -> Tuple[str, List[MessageEntity]]:
    tpl_text = template_rich.get("text") or ""
    tpl_entities = [dict(e) for e in (template_rich.get("entities") or [])]

    norm: Dict[str, Dict[str, Any]] = {}
    for k, v in replacements.items():
        if isinstance(v, dict) and "text" in v:
            norm[k] = {"text": v.get("text") or "", "entities": list(v.get("entities") or [])}
        else:
            norm[k] = {"text": "" if v is None else str(v), "entities": []}

    pattern = re.compile(r"\{([a-zA-Z0-9_]+)\}")
    matches = list(pattern.finditer(tpl_text))
    if not matches:
        return tpl_text, [MessageEntity(**e) for e in tpl_entities]

    parts: List[str] = []
    out_entities: List[Dict[str, Any]] = []
    last_py = 0
    cur_u16 = 0

    def copy_range(src: List[Dict[str, Any]], s_u16: int, e_u16: int, base_u16: int):
        for ent in src:
            es = ent["offset"]
            ee = es + ent["length"]
            if ee <= s_u16 or es >= e_u16:
                continue
            ov_s = max(es, s_u16)
            ov_e = min(ee, e_u16)
            if ov_e > ov_s:
                c = dict(ent)
                c["offset"] = base_u16 + (ov_s - s_u16)
                c["length"] = ov_e - ov_s
                out_entities.append(c)

    for m in matches:
        key = m.group(1)
        ps, pe = m.span()
        before = tpl_text[last_py:ps]
        copy_range(tpl_entities, py_idx_to_u16(tpl_text, last_py), py_idx_to_u16(tpl_text, ps), cur_u16)
        parts.append(before)
        cur_u16 += u16_len(before)

        if key in norm:
            rep = norm[key]
            for ent in rep.get("entities") or []:
                c = dict(ent)
                c["offset"] = cur_u16 + ent["offset"]
                c["length"] = ent["length"]
                out_entities.append(c)
            parts.append(rep["text"])
            cur_u16 += u16_len(rep["text"])
        else:
            raw_ph = m.group(0)
            parts.append(raw_ph)
            cur_u16 += u16_len(raw_ph)

        last_py = pe

    tail = tpl_text[last_py:]
    copy_range(tpl_entities, py_idx_to_u16(tpl_text, last_py), u16_len(tpl_text), cur_u16)
    parts.append(tail)

    return "".join(parts), [MessageEntity(**e) for e in out_entities]


def format_user_mention(user: Optional[User] = None, user_id: Optional[int] = None, username: Optional[str] = None, full_name: Optional[str] = None) -> str:
    if user:
        user_id = user.id
        username = user.username
        full_name = user.full_name
    if username:
        return f"@{username}"
    if user_id:
        name = (full_name or "").strip() or f"ID {user_id}"
        return f"<a href=\"tg://user?id={user_id}\">{name}</a>"
    return full_name or "Игрок"


async def send_rich(bot: Bot, chat_id: int, text: str, entities: Optional[List[MessageEntity]] = None, **kwargs):
    if entities:
        kwargs.pop("parse_mode", None)
        return await bot.send_message(chat_id=chat_id, text=text, entities=entities, **kwargs)
    kwargs.setdefault("parse_mode", "HTML")
    return await bot.send_message(chat_id=chat_id, text=text, **kwargs)


async def edit_rich(message: Message, text: str, entities: Optional[List[MessageEntity]] = None, **kwargs):
    if entities:
        kwargs.pop("parse_mode", None)
        return await message.edit_text(text=text, entities=entities, **kwargs)
    kwargs.setdefault("parse_mode", "HTML")
    return await message.edit_text(text=text, **kwargs)
