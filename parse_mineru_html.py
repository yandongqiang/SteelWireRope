import re
import json
from html.parser import HTMLParser


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.current_table = None
        self.current_row = None
        self.current_cell = None
        self.in_table = False
        self.in_row = False
        self.in_cell = False
        self.cell_attrs = {}

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_table = True
            self.current_table = []
        elif tag == "tr" and self.in_table:
            self.in_row = True
            self.current_row = []
        elif tag == "td" and self.in_row:
            self.in_cell = True
            self.current_cell = ""
            self.cell_attrs = dict(attrs)

    def handle_endtag(self, tag):
        if tag == "table" and self.in_table:
            self.tables.append(self.current_table)
            self.current_table = None
            self.in_table = False
        elif tag == "tr" and self.in_row:
            if self.current_table is not None:
                self.current_table.append(self.current_row)
            self.current_row = None
            self.in_row = False
        elif tag == "td" and self.in_cell:
            if self.current_row is not None:
                self.current_row.append(
                    {
                        "text": self.current_cell.strip(),
                        "colspan": int(self.cell_attrs.get("colspan", "1")),
                        "rowspan": int(self.cell_attrs.get("rowspan", "1")),
                    }
                )
            self.current_cell = None
            self.in_cell = False
            self.cell_attrs = {}

    def handle_data(self, data):
        if self.in_cell and self.current_cell is not None:
            self.current_cell += data


def parse_tables_from_html(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    parser = TableParser()
    parser.feed(content)
    return parser.tables


def clean_number(s):
    if s is None:
        return None
    s = s.strip()
    if s in ("\u2014", "\u2013", "\u2014\u2014", "—", "–", ""):
        return None
    s = s.replace("\u200b", "").replace(" ", "").replace("\xa0", "")
    try:
        if "." in s:
            return float(s)
        else:
            return int(s)
    except ValueError:
        return None


def format_float(v):
    if isinstance(v, int):
        return f"{v}.0"
    if v == int(v) and abs(v) < 1e15:
        return f"{int(v)}.0"
    return str(v)


# Manually defined spec metadata
SPEC_META = {
    1: {
        "subs": [{"name": "6×7", "strand": "1-6", "ot": 36, "op": 6, "dr": "2~44"}],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(WSC)"],
        "conv_fc": 1.134,
        "conv_ws": 1.214,
    },
    2: {
        "subs": [
            {"name": "6×12FC-FC", "strand": "FC-12", "ot": 72, "op": 12, "dr": "4~32"}
        ],
        "grades": [1570, 1770],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.136,
        "conv_ws": None,
    },
    3: {
        "subs": [
            {"name": "6×15FC-FC", "strand": "FC-15", "ot": 90, "op": 15, "dr": "8~32"}
        ],
        "grades": [1570, 1770],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.136,
        "conv_ws": None,
    },
    4: {
        "subs": [
            {"name": "6×17S", "strand": "1-8-8", "ot": 48, "op": 8, "dr": "6~36"},
            {"name": "6×19S", "strand": "1-9-9", "ot": 54, "op": 9, "dr": "6~48"},
            {"name": "6×21S", "strand": "1-10-10", "ot": 60, "op": 10, "dr": "8~52"},
            {"name": "6×21F", "strand": "1-5-5F-10", "ot": 60, "op": 10, "dr": "8~52"},
            {
                "name": "6×26WS",
                "strand": "1-5-5+5-10",
                "ot": 60,
                "op": 10,
                "dr": "8~52",
            },
            {"name": "6×19W", "strand": "1-6-6+6", "ot": 72, "op": 12, "dr": "8~52"},
            {"name": "6×25F", "strand": "1-6-6F-12", "ot": 72, "op": 12, "dr": "10~56"},
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.214,
        "conv_ws": 1.308,
    },
    5: {
        "subs": [
            {"name": "6×19M", "strand": "1-6/12", "ot": 72, "op": 12, "dr": "3~52"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.226,
        "conv_ws": 1.313,
    },
    6: {
        "subs": [
            {
                "name": "6×24SFC-FC",
                "strand": "FC-12-12",
                "ot": 72,
                "op": 12,
                "dr": "8~40",
            },
            {
                "name": "6×24WFC-FC",
                "strand": "FC-8-8+8",
                "ot": 96,
                "op": 16,
                "dr": "10~40",
            },
        ],
        "grades": [1570, 1770],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.15,
        "conv_ws": None,
    },
    7: {
        "subs": [
            {
                "name": "6×24MFC-FC",
                "strand": "FC-9/15",
                "ot": 90,
                "op": 15,
                "dr": "8~44",
            }
        ],
        "grades": [1570, 1770],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.134,
        "conv_ws": None,
    },
    8: {
        "subs": [
            {
                "name": "6×31WS",
                "strand": "1-6-6+6-12",
                "ot": 72,
                "op": 12,
                "dr": "8~60",
            },
            {"name": "6×29F", "strand": "1-7-7F-14", "ot": 84, "op": 14, "dr": "8~60"},
            {
                "name": "6×36WS",
                "strand": "1-7-7+7-14",
                "ot": 84,
                "op": 14,
                "dr": "8~84",
            },
            {
                "name": "6×37FS",
                "strand": "1-6-6F-12-12",
                "ot": 72,
                "op": 12,
                "dr": "10~60",
            },
            {
                "name": "6×41WS",
                "strand": "1-8-8+8-16",
                "ot": 96,
                "op": 16,
                "dr": "34~100",
            },
            {
                "name": "6×46WS",
                "strand": "1-9-9+9-18",
                "ot": 108,
                "op": 18,
                "dr": "40~104",
            },
            {
                "name": "6×49SWS",
                "strand": "1-8-8-8+8-16",
                "ot": 96,
                "op": 16,
                "dr": "42~104",
            },
            {
                "name": "6×55SWS",
                "strand": "1-9-9-9+9-18",
                "ot": 108,
                "op": 18,
                "dr": "44~104",
            },
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.214,
        "conv_ws": 1.308,
    },
    9: {
        "subs": [
            {"name": "6×37SN", "strand": "1-6/15-15", "ot": 90, "op": 15, "dr": "12~62"}
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.19,
        "conv_ws": 1.283,
    },
    10: {
        "subs": [
            {"name": "6×37M", "strand": "1-6/12/18", "ot": 108, "op": 18, "dr": "5~60"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.249,
        "conv_ws": 1.336,
    },
    11: {
        "subs": [
            {
                "name": "6×61FS",
                "strand": "1-6/9-9F-18-18",
                "ot": 108,
                "op": 18,
                "dr": "60~108",
            },
            {
                "name": "6×64SFS",
                "strand": "1-9-9-9F-18-18",
                "ot": 108,
                "op": 18,
                "dr": "60~108",
            },
            {
                "name": "6×61FWS",
                "strand": "1-5-5F-10-10+10-20",
                "ot": 120,
                "op": 20,
                "dr": "60~120",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.218,
        "conv_ws": 1.306,
    },
    12: {
        "subs": [
            {
                "name": "6×61M",
                "strand": "1-6/12/18/24",
                "ot": 144,
                "op": 24,
                "dr": "18~124",
            }
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.301,
        "conv_ws": 1.388,
    },
    13: {
        "subs": [
            {
                "name": "6×65FNS",
                "strand": "1-6-6F-12/20-20",
                "ot": 120,
                "op": 20,
                "dr": "72~120",
            },
            {
                "name": "6×71WSNS",
                "strand": "1-6-6+6-12/20-20",
                "ot": 120,
                "op": 20,
                "dr": "72~120",
            },
            {
                "name": "6×69FNS",
                "strand": "1-7-7F-14/20-20",
                "ot": 120,
                "op": 20,
                "dr": "72~120",
            },
            {
                "name": "6×76WSNS",
                "strand": "1-7-7+7-14/20-20",
                "ot": 120,
                "op": 20,
                "dr": "72~120",
            },
            {
                "name": "6×80WSNS",
                "strand": "1-7-7+7-14/22-22",
                "ot": 132,
                "op": 22,
                "dr": "72~120",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.252,
        "conv_ws": 1.34,
    },
    14: {
        "subs": [
            {
                "name": "6×84WSNS",
                "strand": "1-7-7+7-14/24-24",
                "ot": 144,
                "op": 24,
                "dr": "84~130",
            },
            {
                "name": "6×89WSNS",
                "strand": "1-8-8+8-16/24-24",
                "ot": 144,
                "op": 24,
                "dr": "84~130",
            },
            {
                "name": "6×97WSNS",
                "strand": "1-8-8-8+8-16/24-24",
                "ot": 144,
                "op": 24,
                "dr": "84~136",
            },
            {
                "name": "6×111SWSNS",
                "strand": "1-9-9-9+9-18/28-28",
                "ot": 168,
                "op": 28,
                "dr": "84~148",
            },
            {
                "name": "6×109SWSNS",
                "strand": "1-8-8-8+8-16/30-30",
                "ot": 180,
                "op": 30,
                "dr": "84~148",
            },
            {
                "name": "6×119SWSNS",
                "strand": "1-9-9-9+9-18/32-32",
                "ot": 192,
                "op": 32,
                "dr": "84~148",
            },
            {
                "name": "6×127SWSNS",
                "strand": "1-9-9-9+9-18/36-36",
                "ot": 216,
                "op": 36,
                "dr": "84~154",
            },
        ],
        "grades": [1570, 1770],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.252,
        "conv_ws": 1.34,
    },
    15: {
        "subs": [
            {"name": "6×V10B", "strand": "BUC-9", "ot": 54, "op": 9, "dr": "18~40"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.156,
        "conv_ws": 1.156,
    },
    16: {
        "subs": [
            {
                "name": "6×V21FC-FC",
                "strand": "FC-9/12",
                "ot": 72,
                "op": 12,
                "dr": "14~40",
            },
            {
                "name": "6×V24FC-FC",
                "strand": "FC-12-12",
                "ot": 72,
                "op": 12,
                "dr": "14~40",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.177,
        "conv_ws": None,
    },
    17: {
        "subs": [
            {"name": "6×V30", "strand": "BUC-12/12", "ot": 72, "op": 12, "dr": "18~44"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.177,
        "conv_ws": 1.177,
    },
    18: {
        "subs": [
            {"name": "6×V25B", "strand": "BUC-12/12", "ot": 72, "op": 12, "dr": "24~48"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.177,
        "conv_ws": 1.177,
    },
    19: {
        "subs": [
            {
                "name": "6×V28B",
                "strand": "BUC-12/15",
                "ot": 90,
                "op": 15,
                "dr": "24~56",
            },
            {
                "name": "6×V34B",
                "strand": "BUC-15/18",
                "ot": 108,
                "op": 18,
                "dr": "28~60",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.177,
        "conv_ws": 1.177,
    },
    20: {
        "subs": [
            {
                "name": "6×V28SB",
                "strand": "BUC-12-15",
                "ot": 90,
                "op": 15,
                "dr": "24~56",
            }
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.177,
        "conv_ws": 1.177,
    },
    21: {
        "subs": [{"name": "8×7", "strand": "1-6", "ot": 48, "op": 6, "dr": "6~36"}],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.214,
        "conv_ws": 1.36,
    },
    22: {
        "subs": [
            {"name": "8×17S", "strand": "1-8-8", "ot": 64, "op": 8, "dr": "8~36"},
            {"name": "8×19S", "strand": "1-9-9", "ot": 72, "op": 9, "dr": "8~52"},
            {"name": "8×21F", "strand": "1-5-5F-10", "ot": 80, "op": 10, "dr": "8~52"},
            {
                "name": "8×26WS",
                "strand": "1-5-5+5-10",
                "ot": 80,
                "op": 10,
                "dr": "12~52",
            },
            {"name": "8×19W", "strand": "1-6-6+6", "ot": 96, "op": 12, "dr": "12~52"},
            {"name": "8×25F", "strand": "1-6-6F-12", "ot": 96, "op": 12, "dr": "12~60"},
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.214,
        "conv_ws": 1.36,
    },
    23: {
        "subs": [
            {
                "name": "8×31WS",
                "strand": "1-6-6+6-12",
                "ot": 96,
                "op": 12,
                "dr": "10~88",
            },
            {
                "name": "8×29F",
                "strand": "1-7-7F-14",
                "ot": 112,
                "op": 14,
                "dr": "10~88",
            },
            {
                "name": "8×36WS",
                "strand": "1-7-7+7-14",
                "ot": 112,
                "op": 14,
                "dr": "12~100",
            },
            {
                "name": "8×37FS",
                "strand": "1-6-6F-12-12",
                "ot": 96,
                "op": 12,
                "dr": "12~100",
            },
            {
                "name": "8×41WS",
                "strand": "1-8-8+8-16",
                "ot": 128,
                "op": 16,
                "dr": "34~112",
            },
            {
                "name": "8×46WS",
                "strand": "1-9-9+9-18",
                "ot": 144,
                "op": 18,
                "dr": "40~120",
            },
            {
                "name": "8×49SWS",
                "strand": "1-8-8-8+8-16",
                "ot": 128,
                "op": 16,
                "dr": "42~120",
            },
            {
                "name": "8×55SWS",
                "strand": "1-9-9-9+9-18",
                "ot": 144,
                "op": 18,
                "dr": "44~120",
            },
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.226,
        "conv_ws": 1.374,
    },
    24: {
        "subs": [
            {"name": "8×19M", "strand": "1-6/12", "ot": 96, "op": 12, "dr": "10~52"},
            {
                "name": "8×37M",
                "strand": "1-6/12/18",
                "ot": 144,
                "op": 18,
                "dr": "16~108",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.36,
        "conv_ws": 1.464,
    },
    25: {
        "subs": [
            {
                "name": "8×61FS",
                "strand": "1-6/9-9F-18-18",
                "ot": 144,
                "op": 18,
                "dr": "68~120",
            },
            {
                "name": "8×64SFS",
                "strand": "1-9-9-9F-18-18",
                "ot": 144,
                "op": 18,
                "dr": "68~120",
            },
            {
                "name": "8×61FWS",
                "strand": "1-5-5F-10-10/10-20",
                "ot": 160,
                "op": 20,
                "dr": "68~136",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.225,
        "conv_ws": 1.374,
    },
    26: {
        "subs": [
            {
                "name": "8×61M",
                "strand": "1-6/12/18/24",
                "ot": 192,
                "op": 24,
                "dr": "60~130",
            }
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.3,
        "conv_ws": 1.456,
    },
    27: {
        "subs": [
            {
                "name": "8×65FNS",
                "strand": "1-6-6F-12/20-20",
                "ot": 160,
                "op": 20,
                "dr": "76~124",
            },
            {
                "name": "8×71WSNS",
                "strand": "1-6-6+6-12/20-20",
                "ot": 160,
                "op": 20,
                "dr": "76~124",
            },
            {
                "name": "8×69FNS",
                "strand": "1-7-7F-14/20-20",
                "ot": 160,
                "op": 20,
                "dr": "76~124",
            },
            {
                "name": "8×76WSNS",
                "strand": "1-7-7+7-14/20-20",
                "ot": 160,
                "op": 20,
                "dr": "76~124",
            },
            {
                "name": "8×80WSNS",
                "strand": "1-7-7+7-14/22-22",
                "ot": 176,
                "op": 22,
                "dr": "76~136",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.28,
        "conv_ws": 1.436,
    },
    28: {
        "subs": [
            {
                "name": "8×84WSNS",
                "strand": "1-7-7+7-14/24-24",
                "ot": 192,
                "op": 24,
                "dr": "108~154",
            },
            {
                "name": "8×89WSNS",
                "strand": "1-8-8+8-16/24-24",
                "ot": 192,
                "op": 24,
                "dr": "108~154",
            },
            {
                "name": "8×97WSNS",
                "strand": "1-8-8-8+8-16/24-24",
                "ot": 192,
                "op": 24,
                "dr": "108~154",
            },
            {
                "name": "8×111SWSNS",
                "strand": "1-9-9-9+9-18/28-28",
                "ot": 224,
                "op": 28,
                "dr": "108~178",
            },
            {
                "name": "8×109SWSNS",
                "strand": "1-8-8-8+8-16/30-30",
                "ot": 240,
                "op": 30,
                "dr": "108~178",
            },
            {
                "name": "8×119SWSNS",
                "strand": "1-9-9-9+9-18/32-32",
                "ot": 256,
                "op": 32,
                "dr": "108~184",
            },
            {
                "name": "8×127SWSNS",
                "strand": "1-9-9-9+9-18/36-36",
                "ot": 288,
                "op": 36,
                "dr": "108~216",
            },
        ],
        "grades": [1570, 1770],
        "cores": ["钢芯(IWRC)"],
        "conv_fc": 1.28,
        "conv_ws": None,
    },
    29: {
        "subs": [
            {"name": "15×7:IWRC", "strand": "1-6", "ot": 90, "op": 6, "dr": "14~52"},
            {"name": "16×7:IWRC", "strand": "1-6", "ot": 96, "op": 6, "dr": "18~56"},
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["钢芯(IWRC)"],
        "conv_fc": 1.316,
        "conv_ws": None,
    },
    30: {
        "subs": [
            {"name": "17×7", "strand": "1-6", "ot": 66, "op": 6, "dr": "6~52"},
            {"name": "18×7", "strand": "1-6", "ot": 72, "op": 6, "dr": "6~60"},
            {"name": "18×19S", "strand": "1-9-9", "ot": 108, "op": 9, "dr": "14~60"},
            {"name": "18×19W", "strand": "1-6-6+6", "ot": 144, "op": 12, "dr": "14~60"},
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.283,
        "conv_ws": 1.352,
    },
    31: {
        "subs": [
            {"name": "24(W)×7", "strand": "1-6", "ot": 72, "op": 6, "dr": "12~60"}
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.287,
        "conv_ws": None,
    },
    32: {
        "subs": [
            {"name": "24(W)×17S", "strand": "1-8-8", "ot": 96, "op": 8, "dr": "16~70"},
            {"name": "24(W)×19S", "strand": "1-9-9", "ot": 108, "op": 9, "dr": "16~70"},
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.287,
        "conv_ws": None,
    },
    33: {
        "subs": [
            {"name": "34(M)×7", "strand": "1-6", "ot": 102, "op": 6, "dr": "10~60"},
            {"name": "36(M)×7", "strand": "1-6", "ot": 108, "op": 6, "dr": "16~60"},
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)", "钢芯(IWRC)"],
        "conv_fc": 1.334,
        "conv_ws": 1.406,
    },
    34: {
        "subs": [
            {"name": "35(W)×7", "strand": "1-6", "ot": 96, "op": 6, "dr": "10~80"},
            {"name": "40(W)×7", "strand": "1-6", "ot": 108, "op": 6, "dr": "28~112"},
            {
                "name": "35(W)×19S",
                "strand": "1-9-9",
                "ot": 144,
                "op": 9,
                "dr": "36~120",
            },
            {
                "name": "35(W)×19W",
                "strand": "1-6-6/6",
                "ot": 192,
                "op": 12,
                "dr": "36~120",
            },
        ],
        "grades": [1570, 1770, 1960, 2160],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.287,
        "conv_ws": None,
    },
    35: {
        "subs": [
            {
                "name": "35(W)×31WS",
                "strand": "1-6-6+6-12",
                "ot": 192,
                "op": 12,
                "dr": "68~130",
            },
            {
                "name": "35(W)×36WS",
                "strand": "1-7-7+7-14",
                "ot": 224,
                "op": 14,
                "dr": "68~130",
            },
            {
                "name": "40(W)×31WS",
                "strand": "1-6-6+6-12",
                "ot": 216,
                "op": 12,
                "dr": "68~130",
            },
            {
                "name": "40(W)×36WS",
                "strand": "1-7-7+7-14",
                "ot": 252,
                "op": 14,
                "dr": "68~130",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["钢芯(IWRC)"],
        "conv_fc": 1.287,
        "conv_ws": None,
    },
    36: {
        "subs": [
            {"name": "4×19S", "strand": "1-9-9", "ot": 36, "op": 9, "dr": "8~26"},
            {"name": "4×25F", "strand": "1-6-6F-12", "ot": 48, "op": 12, "dr": "8~32"},
            {
                "name": "4×26WS",
                "strand": "1-5-5+5-10",
                "ot": 40,
                "op": 10,
                "dr": "8~32",
            },
            {
                "name": "4×31WS",
                "strand": "1-6-6+6-12",
                "ot": 48,
                "op": 12,
                "dr": "8~32",
            },
            {
                "name": "4×36WS",
                "strand": "1-7-7+7-14",
                "ot": 56,
                "op": 14,
                "dr": "10~36",
            },
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.191,
        "conv_ws": None,
    },
    37: {
        "subs": [{"name": "1×7", "strand": "1-6", "ot": 0, "op": 0, "dr": "0.6~12"}],
        "grades": [1570, 1770, 1960],
        "cores": ["单股"],
        "conv_fc": 1.111,
        "conv_ws": None,
        "is_single_strand": True,
    },
    38: {
        "subs": [{"name": "1×19", "strand": "1-6-6", "ot": 0, "op": 0, "dr": "1~20"}],
        "grades": [1570, 1770, 1960],
        "cores": ["单股"],
        "conv_fc": 1.111,
        "conv_ws": None,
        "is_single_strand": True,
    },
    39: {
        "subs": [
            {"name": "1×37", "strand": "1-6-6-6", "ot": 0, "op": 0, "dr": "1.4~30"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["单股"],
        "conv_fc": 1.136,
        "conv_ws": None,
        "is_single_strand": True,
    },
    40: {
        "subs": [
            {"name": "1×61", "strand": "1-6-6-6-6", "ot": 0, "op": 0, "dr": "16~36"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["单股"],
        "conv_fc": 1.176,
        "conv_ws": None,
        "is_single_strand": True,
    },
    41: {
        "subs": [{"name": "3×7", "strand": "1-6", "ot": 18, "op": 6, "dr": "16~26"}],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.11,
        "conv_ws": None,
    },
    42: {
        "subs": [
            {"name": "3×19M", "strand": "1-6/12", "ot": 36, "op": 12, "dr": "16~28"}
        ],
        "grades": [1570, 1770, 1960],
        "cores": ["纤维芯(FC)"],
        "conv_fc": 1.115,
        "conv_ws": None,
    },
}


def build_force_col_map(core_row, grade_row, grades):
    core_cells = []
    for cell in core_row:
        t = cell["text"]
        if "纤维芯" in t and "注" not in t:
            core_cells.append(("fc", cell["colspan"]))
        elif "钢芯" in t and "注" not in t:
            core_cells.append(("ws", cell["colspan"]))

    if not core_cells:
        return None

    grade_cells = []
    for cell in grade_row:
        t = cell["text"].strip()
        if t.isdigit() and len(t) == 4:
            grade_cells.append((int(t), cell["colspan"]))

    if not grade_cells:
        return None

    num_weight_cols = 0
    if len(core_cells) > 0 and core_cells[0][0] == "fc":
        has_ws_weight = any(c[0] == "ws" for c in core_cells[:3])
        if has_ws_weight and len(core_cells) > len(grade_cells) * 2:
            num_weight_cols = 2
        elif not has_ws_weight and len(core_cells) > len(grade_cells):
            num_weight_cols = 1

    force_core_cells = core_cells[num_weight_cols:]

    col_map = []
    grade_idx = 0
    core_idx = 0
    for core_type, core_cs in force_core_cells:
        if grade_idx >= len(grade_cells):
            break
        grade_val, grade_cs = grade_cells[grade_idx]
        gi = grades.index(grade_val) if grade_val in grades else -1
        col_map.append((gi, core_type))
        core_idx += 1
        if core_idx % 2 == 0:
            grade_idx += 1

    return col_map


def extract_data_rows(table_data, meta, table_idx):
    num_grades = len(meta["grades"])
    has_fc = "纤维芯" in str(meta["cores"])
    has_ws = "钢芯" in str(meta["cores"]) or "IWRC" in str(meta["cores"])
    is_single = meta.get("is_single_strand", False)

    data_header_row = -1
    for ri, row in enumerate(table_data):
        for cell in row:
            if "钢丝绳公称直径" in cell["text"]:
                data_header_row = ri
                break
        if data_header_row >= 0:
            break

    if data_header_row < 0:
        return []

    core_type_row_idx = -1
    for ri in range(data_header_row, min(data_header_row + 6, len(table_data))):
        row_texts = [c["text"] for c in table_data[ri]]
        if any("纤维芯" in t or "钢芯" in t for t in row_texts):
            core_type_row_idx = ri
            break

    grade_row_idx = -1
    search_end = core_type_row_idx if core_type_row_idx >= 0 else data_header_row + 6
    for ri in range(data_header_row, min(search_end + 1, len(table_data))):
        row_texts = [c["text"] for c in table_data[ri]]
        if any(t.strip().isdigit() and len(t.strip()) == 4 for t in row_texts):
            grade_row_idx = ri
            break

    force_col_map = None
    if core_type_row_idx >= 0 and grade_row_idx >= 0 and has_fc and has_ws:
        core_row = table_data[core_type_row_idx]
        grade_row = table_data[grade_row_idx]
        force_col_map = build_force_col_map(core_row, grade_row, meta["grades"])

    if is_single:
        data_start = data_header_row + 1
    elif core_type_row_idx >= 0:
        data_start = core_type_row_idx + 1
    else:
        data_start = data_header_row + 3

    rows = []
    for ri in range(data_start, len(table_data)):
        row = table_data[ri]
        is_note = any("注" in c["text"] for c in row)
        if is_note:
            continue

        if not row:
            continue
        dia = clean_number(row[0]["text"])
        if dia is None:
            continue

        if is_single:
            weight_fc = clean_number(row[1]["text"]) if len(row) > 1 else None
            force_values = []
            for ci in range(3, len(row)):
                v = clean_number(row[ci]["text"])
                if v is not None:
                    force_values.append(float(v))
                else:
                    force_values.append(0.0)
            while len(force_values) < num_grades:
                force_values.append(0.0)
            rows.append(
                {
                    "diameter": dia,
                    "weight_fc": float(weight_fc) if weight_fc else 0.0,
                    "weight_ws": None,
                    "force_fc": force_values[:num_grades],
                    "force_ws": None,
                }
            )
            continue

        if not (has_fc and has_ws):
            weight_fc = clean_number(row[1]["text"]) if len(row) > 1 else None
            force_values = []
            for ci in range(2, len(row)):
                v = clean_number(row[ci]["text"])
                if v is not None:
                    force_values.append(float(v))
                else:
                    force_values.append(0.0)
            while len(force_values) < num_grades:
                force_values.append(0.0)
            rows.append(
                {
                    "diameter": dia,
                    "weight_fc": float(weight_fc) if weight_fc else 0.0,
                    "weight_ws": None,
                    "force_fc": force_values[:num_grades],
                    "force_ws": None,
                }
            )
            continue

        # Both FC and WS
        weight_fc = clean_number(row[1]["text"]) if len(row) > 1 else None
        weight_ws = clean_number(row[2]["text"]) if len(row) > 2 else None

        force_cells = []
        for ci in range(3, len(row)):
            v = clean_number(row[ci]["text"])
            cs = row[ci]["colspan"]
            force_cells.append((v, cs))

        force_fc = [0.0] * num_grades
        force_ws = [0.0] * num_grades

        if force_col_map is not None:
            for i, (val, cs) in enumerate(force_cells):
                if i < len(force_col_map):
                    gi, ct = force_col_map[i]
                    if gi < num_grades:
                        fv = float(val) if val is not None else 0.0
                        if ct == "ws":
                            force_ws[gi] = fv
                        else:
                            force_fc[gi] = fv
        else:
            total_force_cols = sum(cs for _, cs in force_cells)
            expected_interleaved = num_grades * 2
            col_idx = 0
            for val, cs in force_cells:
                for _ in range(cs):
                    grade_idx = col_idx // 2
                    is_ws_col = col_idx % 2 == 1
                    if grade_idx < num_grades:
                        fv = float(val) if val is not None else 0.0
                        if is_ws_col:
                            force_ws[grade_idx] = fv
                        else:
                            force_fc[grade_idx] = fv
                    col_idx += 1

        ws_all_zero = all(v == 0.0 for v in force_ws)

        rows.append(
            {
                "diameter": dia,
                "weight_fc": float(weight_fc) if weight_fc else 0.0,
                "weight_ws": float(weight_ws) if weight_ws else None,
                "force_fc": force_fc,
                "force_ws": None if ws_all_zero else force_ws,
            }
        )

    return rows


def generate_data_rs(specs_data):
    lines = []
    lines.append("use serde::Serialize;")
    lines.append("")
    lines.append("#[derive(Debug, Clone, Serialize)]")
    lines.append("pub struct SubStructure {")
    lines.append("    pub name: &'static str,")
    lines.append("    pub strand: &'static str,")
    lines.append("    pub outer_wires_total: u32,")
    lines.append("    pub outer_wires_per_strand: u32,")
    lines.append("    pub diameter_range: &'static str,")
    lines.append("}")
    lines.append("")
    lines.append("#[derive(Debug, Clone, Serialize)]")
    lines.append("pub struct RopeSpec {")
    lines.append("    pub core_types: &'static [&'static str],")
    lines.append("    pub grades: &'static [u32],")
    lines.append("    pub conversion_fc: f64,")
    lines.append("    pub conversion_ws: Option<f64>,")
    lines.append("    pub sub_structures: &'static [SubStructure],")
    lines.append("    pub rows: &'static [RopeRow],")
    lines.append("}")
    lines.append("")
    lines.append("#[derive(Debug, Clone, Serialize)]")
    lines.append("pub struct RopeRow {")
    lines.append("    pub diameter: f64,")
    lines.append("    pub weight_fc: f64,")
    lines.append("    pub weight_ws: Option<f64>,")
    lines.append("    pub force_fc: &'static [f64],")
    lines.append("    pub force_ws: Option<&'static [f64]>,")
    lines.append("}")
    lines.append("")
    lines.append("pub fn get_all_specs() -> Vec<RopeSpec> {")
    lines.append("    vec![")
    for i in range(len(specs_data)):
        lines.append(f"        spec_c{i + 1}(),")
    lines.append("    ]")
    lines.append("}")

    for i, spec in enumerate(specs_data):
        fn_name = f"spec_c{i + 1}"
        lines.append(f"fn {fn_name}() -> RopeSpec {{")

        core_types_str = "&[" + ", ".join(f'"{ct}"' for ct in spec["core_types"]) + "]"
        grades_str = "&[" + ", ".join(str(g) for g in spec["grades"]) + "]"
        conv_fc = spec["conversion_fc"]
        conv_ws_str = "None"
        if spec["conversion_ws"] is not None:
            conv_ws_str = f"Some({spec['conversion_ws']})"

        lines.append(f"    RopeSpec {{")
        lines.append(f"        core_types: {core_types_str},")
        lines.append(f"        grades: {grades_str},")
        lines.append(f"        conversion_fc: {conv_fc},")
        lines.append(f"        conversion_ws: {conv_ws_str},")
        lines.append(f"        sub_structures: &[")

        for sub in spec["sub_structures"]:
            ot = sub.get("outer_wires_total", sub.get("ot", 0))
            op = sub.get("outer_wires_per_strand", sub.get("op", 0))
            dr = sub.get("diameter_range", sub.get("dr", ""))
            lines.append(f"            SubStructure {{")
            lines.append(f'                name: "{sub["name"]}",')
            lines.append(f'                strand: "{sub["strand"]}",')
            lines.append(f"                outer_wires_total: {ot},")
            lines.append(f"                outer_wires_per_strand: {op},")
            lines.append(f'                diameter_range: "{dr}",')
            lines.append(f"            }},")

        lines.append(f"        ],")
        lines.append(f"        rows: &[")

        for row in spec["rows"]:
            dia = format_float(row["diameter"])
            wfc = row["weight_fc"]
            wws_str = "None"
            if row["weight_ws"] is not None:
                wws_str = f"Some({format_float(row['weight_ws'])})"

            ffc = row["force_fc"]
            ffc_str = "&[" + ", ".join(format_float(v) for v in ffc) + "]"

            fws_str = "None"
            if row["force_ws"] is not None:
                fws = row["force_ws"]
                fws_str = "Some(&[" + ", ".join(format_float(v) for v in fws) + "])"

            lines.append(
                f"            RopeRow {{ diameter: {dia}, weight_fc: {format_float(wfc)}, weight_ws: {wws_str}, force_fc: {ffc_str}, force_ws: {fws_str} }},"
            )

        lines.append(f"        ],")
        lines.append(f"    }}")
        lines.append(f"}}")
        lines.append("")

    return "\n".join(lines)


def main():
    html_path = (
        r"D:\code\SteelWireRope\MinerU_html_GB_T_20118-2025_2070311146016825344.html"
    )
    tables = parse_tables_from_html(html_path)

    print(f"Found {len(tables)} tables")

    specs_data = []
    for i in range(min(42, len(tables))):
        table_idx = i + 1
        meta = SPEC_META[table_idx]
        table = tables[i]

        print(f"\nProcessing C.{table_idx} ({meta['subs'][0]['name']}...)...")

        rows = extract_data_rows(table, meta, table_idx)

        if not rows:
            print(f"  WARNING: No data rows found!")

        has_ws = any(r["force_ws"] is not None for r in rows)
        print(f"  Rows: {len(rows)}, Has WS data: {has_ws}")

        if rows:
            r0 = rows[0]
            print(
                f"  First: dia={r0['diameter']}, wfc={r0['weight_fc']}, ffc={r0['force_fc']}"
            )
            if r0.get("force_ws"):
                print(f"  First WS: fws={r0['force_ws']}")

        spec = {
            "core_types": meta["cores"],
            "grades": meta["grades"],
            "conversion_fc": meta["conv_fc"],
            "conversion_ws": meta["conv_ws"],
            "sub_structures": meta["subs"],
            "rows": rows,
        }
        specs_data.append(spec)

    print(f"\nTotal specs: {len(specs_data)}")

    data_rs = generate_data_rs(specs_data)
    output_path = r"D:\code\SteelWireRope\app\src-tauri\src\data.rs"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(data_rs)
    print(f"\nGenerated data.rs")

    json_path = r"D:\code\SteelWireRope\mineru_html_parsed.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(specs_data, f, ensure_ascii=False, indent=2, default=str)
    print(f"Saved debug JSON to {json_path}")


if __name__ == "__main__":
    main()
