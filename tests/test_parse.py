from pathlib import Path

from xqdb.normalize.parse import (
    parse_daizhige_text,
    parse_wikisource_text,
    strip_indent,
)

SAMPLE = """隐公（元年～十一年）
　　桓公（元年～十八年）
　　◇隐公元年
　　【经】元年春王正月。
　　【传】惠公元妃孟子。
　　◇隐公二年
　　【经】二年春，公会戎于潜。
"""


def test_strip_indent():
    assert strip_indent("　　正文") == "正文"


def test_sections_split_on_marker():
    w = parse_daizhige_text(SAMPLE, "春秋左传")
    assert [s.title for s in w.sections] == ["隐公元年", "隐公二年"]
    assert w.sections[0].lines[0] == "【经】元年春王正月。"


def test_front_matter_kept():
    w = parse_daizhige_text(SAMPLE, "春秋左传")
    assert any("桓公" in line for line in w.front_matter)


def test_no_marker_single_section():
    w = parse_daizhige_text("　　只有正文。", "无名")
    assert len(w.sections) == 1 and w.sections[0].title == "无名"
    assert w.sections[0].lines == ["只有正文。"]


def test_blank_lines_collapsed():
    w = parse_daizhige_text("◇甲\n　　一\n　　\n　　\n　　二\n", "书")
    assert w.sections[0].lines == ["一", "", "二"]


def test_juan_and_circle_become_leveled_sections():
    text = (
        "卷一\n"
        "○甲篇\n" + "甲" * 20 + "\n"
        "○乙篇\n" + "乙" * 20 + "\n"
        "卷二\n"
        "○丙篇\n" + "丙" * 20 + "\n"
    )
    w = parse_daizhige_text(text, "某书")
    assert [s.title for s in w.sections] == ["卷一", "甲篇", "乙篇", "卷二", "丙篇"]
    assert [s.level for s in w.sections] == [1, 2, 2, 1, 2]
    assert w.sections[0].lines == []
    assert w.sections[1].lines == ["甲" * 20]


def test_table_of_contents_entries_stay_in_text():
    text = "目录\n○甲篇\n○乙篇\n" + "乙" * 20 + "\n"
    w = parse_daizhige_text(text, "某书")
    assert [s.title for s in w.sections] == ["乙篇"]
    assert any("○甲篇" in line for line in w.front_matter)


def test_hui_heading_requires_separator():
    text = (
        "第一回　甲回\n" + "甲" * 20 + "\n"
        "第十四节骨下两旁\n" + "乙" * 20 + "\n"
    )
    w = parse_daizhige_text(text, "某书")
    assert [s.title for s in w.sections] == ["第一回　甲回"]
    assert any("第十四节" in line for line in w.sections[0].lines)


def test_circle_long_line_is_not_a_heading():
    text = "○" + "长" * 40 + "\n" + "正文" * 20 + "\n"
    w = parse_daizhige_text(text, "某书")
    assert len(w.sections) == 1 and w.sections[0].title == "某书"


def test_circle_with_punctuation_is_not_a_heading():
    text = "○比用卦又名知一卦。知一不知其它\n" + "正文" * 20 + "\n"
    w = parse_daizhige_text(text, "某书")
    assert len(w.sections) == 1 and w.sections[0].title == "某书"


def test_juan_only_splits_by_volume():
    text = "卷一\n" + "甲" * 20 + "\n卷二\n" + "乙" * 20 + "\n"
    w = parse_daizhige_text(text, "某书")
    assert [s.title for s in w.sections] == ["卷一", "卷二"]
    assert [s.level for s in w.sections] == [1, 1]


def test_directional_volume_headings_split():
    text = "卷上\n" + "甲" * 20 + "\n卷下\n" + "乙" * 20 + "\n"
    w = parse_daizhige_text(text, "鬼谷子")
    assert [s.title for s in w.sections] == ["卷上", "卷下"]


def test_rejected_candidate_joins_previous_section():
    text = (
        "○甲篇\n" + "甲" * 20 + "\n"
        "○乙篇\n○丙篇\n" + "丙" * 20 + "\n"
    )
    w = parse_daizhige_text(text, "某书")
    assert [s.title for s in w.sections] == ["甲篇", "丙篇"]
    assert any("○乙篇" in line for line in w.sections[0].lines)


def test_other_chapter_markers_are_recognized():
    text = (
        "卷第3\n" + "甲" * 20 + "\n"
        "第一章　总论\n" + "乙" * 20 + "\n"
        "◎丁篇\n" + "丙" * 20 + "\n"
    )
    w = parse_daizhige_text(text, "某书")
    assert [s.title for s in w.sections] == ["卷第3", "第一章　总论", "丁篇"]


def test_circle_before_juan_stays_level_one():
    text = "○甲篇\n" + "甲" * 20 + "\n卷一\n" + "乙" * 20 + "\n"
    w = parse_daizhige_text(text, "某书")
    assert [(s.title, s.level) for s in w.sections] == [
        ("甲篇", 1), ("卷一", 1)]


def test_fixture_loads():
    path = Path("tests/fixtures/daizhige/儒藏/春秋/春秋左传.txt")
    w = parse_daizhige_text(path.read_text(encoding="utf-8"), "春秋左传")
    assert w.sections and w.sections[0].title


def test_wikisource_headings_split_sections():
    w = parse_wikisource_text(
        "== 學而 ==\n子曰學而時習之。\n== 為政 ==\n子曰為政以德。", "論語")
    assert [section.title for section in w.sections] == ["學而", "為政"]
    assert w.sections[0].lines == ["子曰學而時習之。"]
