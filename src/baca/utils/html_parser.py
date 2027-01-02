from typing import Iterator
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter as _MarkdownConverter

from baca.models import Segment, SegmentType


class MarkdownConverter(_MarkdownConverter):
    def convert_img(self, el, text, parent_tags):
        return ""


def _local_svg_path(href: str) -> str | None:
    """Extract the path of a local file referenced by an SVG image."""
    try:
        ref = urlsplit(href)
    except ValueError:
        return None
    if ref.scheme or ref.netloc or not ref.path:
        return None
    return ref.path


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
    body_html = str(body).replace("\n", " ")
    body = BeautifulSoup(body_html, "html.parser")

    find_nav_points = ids_to_find is None or len(ids_to_find) > 0
    image_tags = ("img", "image", "svg:image")
    if find_nav_points:
        section_elems = body.find_all(id=True if ids_to_find is None else ids_to_find)
        # An image can itself be a table of contents target. Only split there once.
        section_elems = [elem for elem in section_elems if elem.name not in image_tags]
    else:
        section_elems = []
    img_elems = body.find_all(image_tags)
    all_elems = sorted(section_elems + img_elems, key=lambda x: [x.sourceline, x.sourcepos])

    start = 0
    nav_point = section_name
    for elem in all_elems:
        yield Segment(type=SegmentType.BODY, content=body_html[start : elem.sourcepos], nav_point=nav_point)

        start = elem.sourcepos
        fragment = elem.get("id")
        nav_point = f"{section_name}#{fragment}" if find_nav_points and fragment is not None else None

        if elem.name in image_tags:
            img_src = elem.get("src") or elem.get("href")
            if elem.name != "img":
                if img_src is None:
                    img_src = elem.get("xlink:href")
                if isinstance(img_src, str):
                    img_src = _local_svg_path(img_src)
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
