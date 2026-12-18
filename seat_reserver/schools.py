"""School entry configuration for Chaoxing's shared office seat application."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlsplit


OFFICE_ORIGIN = "https://office.chaoxing.com"
SCHOOL_BINDING_MESSAGE = (
    "页面要求绑定学号/工号或单位身份。请先核对当前预约入口是否属于该账号的学校；"
    "若入口正确，请先在学习通本校入口完成正常身份绑定，再重新测试。"
)


def binding_prompt(text: str) -> bool:
    """Recognize explicit identity prompts, not the mere mention of a school ID."""
    if not isinstance(text, str):
        return False
    matches = re.finditer(
        r"(?:绑定|认证)[^。！？\n]{0,18}(?:学号|工号|单位身份)|"
        r"(?:学号|工号|单位身份)[^。！？\n]{0,18}(?:未绑定|需要绑定|尚未认证)", text)
    return any(not re.search(r'(?:无需|无须|不用|不必|不需要|已经|已|取消|解除)\s*$',
                             text[max(0, match.start()-8):match.start()]) for match in matches)


@dataclass(frozen=True)
class SchoolEntry:
    department: str
    app_id: str

    @classmethod
    def parse(cls, value: str) -> SchoolEntry:
        if not isinstance(value, str) or value != value.strip() or len(value) > 2048:
            raise ValueError("请粘贴完整的学习通图书馆预约入口链接。")
        parts = urlsplit(value)
        if (parts.scheme != "https" or parts.netloc != "office.chaoxing.com"
                or parts.path not in {"/front/third/apps/seat/index", "/front/third/apps/seat/list"}
                or parts.username or parts.password or parts.fragment):
            raise ValueError("目前支持 office.chaoxing.com 的学习通座位预约入口；其他系统需要另行适配。")
        params = parse_qs(parts.query, keep_blank_values=True)
        if any(len(values) != 1 for values in params.values()):
            raise ValueError("预约入口包含重复参数，请重新复制原始入口。")
        departments = [params[key][0] for key in ("fidEnc", "deptIdEnc") if key in params]
        if (not departments or len(set(departments)) != 1
                or re.fullmatch(r"[A-Za-z0-9_-]{1,128}", departments[0]) is None):
            raise ValueError("预约入口缺少有效的 fidEnc / deptIdEnc 学校标识。")
        app_id = params.get("mappId", [""])[0]
        if re.fullmatch(r"[0-9]{1,20}", app_id) is None:
            raise ValueError("预约入口缺少 mappId，请从学习通重新复制包含学校应用标识的完整入口。")
        return cls(departments[0], app_id)

    @property
    def url(self) -> str:
        return OFFICE_ORIGIN + "/front/third/apps/seat/index?" + urlencode(
            {"fidEnc": self.department, "mappId": self.app_id})

    def matches_page(self, value: str) -> bool:
        parts = urlsplit(value)
        params = parse_qs(parts.query, keep_blank_values=True)
        departments = [item for key in ("fidEnc", "deptIdEnc") for item in params.get(key, [])]
        apps = params.get("mappId", [])
        return (parts.scheme == 'https' and parts.netloc == 'office.chaoxing.com'
                and not parts.fragment and not parts.username and not parts.password
                and parts.path in {'/front/third/apps/seat/index', '/front/third/apps/seat/list'}
                and all(len(values) == 1 for values in params.values())
                and bool(departments) and all(item == self.department for item in departments)
                and len(departments) <= 2 and (not apps or apps == [self.app_id]))


def validate_school_target(name: str, value: str) -> SchoolEntry:
    if not isinstance(name, str):
        raise ValueError('学校名称格式不正确。')
    if not value:
        raise ValueError('尚未设置学校预约入口。请点击“学校与放号规则”，粘贴本校的完整预约链接。')
    return SchoolEntry.parse(value)


def validate_location(campus: str, floor: str, third_level: str = "") -> None:
    for name, value, required in (("校区/馆名", campus, True), ("楼层/二级区域", floor, True),
                                  ("三级区域", third_level, False)):
        if (not isinstance(value, str) or value != value.strip() or len(value) > 120
                or (required and not value) or any(ord(char) < 32 for char in value)):
            raise ValueError(f"{name}请按学校页面填写，最多 120 字。")


def location_key(entry_url: str, campus: str, floor: str, third_level: str = "") -> str:
    # Retain the trailing zero for compatibility with existing browser preferences.
    if not entry_url:
        return json.dumps(['unconfigured', campus, floor, third_level, 0], ensure_ascii=False)
    entry = SchoolEntry.parse(entry_url)
    return json.dumps([entry.department, entry.app_id, campus, floor, third_level, 0], ensure_ascii=False)
