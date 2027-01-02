from typing import Iterator
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString, Tag
from bs4.dammit import EntitySubstitution
from bs4.formatter import HTMLFormatter
from markdownify import MarkdownConverter as _MarkdownConverter

from baca.models import Segment, SegmentType


def _format_text(text: str) -> str:
    escaped = EntitySubstitution.substitute_xml(text)
    if isinstance(text, NavigableString) and ("\n" in text or "\r" in text) and text.find_parent("pre") is not None:
        # Keep the serialized body on one line for sourcepos, then let markdownify decode the line breaks.
        return escaped.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "&#10;")
    return escaped


class MarkdownConverter(_MarkdownConverter):
    def convert_img(self, el, text, parent_tags):
        return ""


def split_html_to_segments(
    html_src: str, section_name: str, *, ids_to_find: list[str] | None = None
) -> Iterator[Segment]:
    """
    :param ids_to_find:
        ids_to_find is url fragment (eg. https://url.com/content.html#fragment) to find inside given `html_src`

        - if None will find all possible id(s)
        - if [] then, will skip finding id(s) section in html_src
    """
    soup = BeautifulSoup(html_src, "html.parser", store_line_numbers=True)
    body = soup.find("body")
    formatter = HTMLFormatter(entity_substitution=_format_text)
    body_html = body.decode(formatter=formatter) if isinstance(body, Tag) else str(body)
    body_html = body_html.replace("\n", " ")
    body = BeautifulSoup(body_html, "html.parser")

    find_nav_points = ids_to_find is None or len(ids_to_find) > 0
    if find_nav_points:
        section_elems = body.find_all(id=True if ids_to_find is None else ids_to_find)
    else:
        section_elems = []
    img_elems = body.find_all(["img", "image"])
    all_elems = sorted(section_elems + img_elems, key=lambda x: [x.sourceline, x.sourcepos])

    start = 0
    nav_point = section_name
    for elem in all_elems:
        yield Segment(type=SegmentType.BODY, content=body_html[start : elem.sourcepos], nav_point=nav_point)

        start = elem.sourcepos
        fragment = elem.get("id")
        nav_point = f"{section_name}#{fragment}" if find_nav_points and fragment is not None else None

        if elem.name in {"img", "image"}:
            img_src = elem.get("src") or elem.get("href")
            if isinstance(img_src, str):
                # NOTE: urljoin should be able to handle relative path. ie urljoin("a", "b") == "b"
                yield Segment(type=SegmentType.IMAGE, content=urljoin(section_name, img_src), nav_point=nav_point)

    yield Segment(type=SegmentType.BODY, content=body_html[start:], nav_point=nav_point)


def parse_html_to_segmented_md(
    html_src: str, section_name: str, *, ids_to_find: list[str] | None = None
) -> Iterator[Segment]:
    for segment in split_html_to_segments(html_src, section_name, ids_to_find=ids_to_find):
        yield Segment(
            type=segment.type,
            content=MarkdownConverter().convert(segment.content)
            if segment.type == SegmentType.BODY
            else segment.content,
            nav_point=segment.nav_point,
        )
