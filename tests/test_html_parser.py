from baca.models import SegmentType
from baca.utils.html_parser import split_html_to_segments

HTML_TEST = """
<html><head><title>The Dormouse's story</title></head>
<body>
<p class="title"><b>The Dormouse's
story</b></p>

<p class="story">Once upon a time there were three little sisters; and their names were
<a href="http://example.com/elsie" class="sister" id="link1">Elsie</a>,
  <a href="http://example.com/lacie" class="sister" id="link2">Lacie</a> and
and they lived at the bottom of a well.</p>
<img src="img_girl.jpg" alt="Girl in a jacket" width="500" height="600">

<p class="story">...</p>
"""


def test_html_splitters():
    segments_iterator = split_html_to_segments(HTML_TEST, "test.html")

    segment = next(segments_iterator)
    assert segment.type == SegmentType.BODY
    assert (
        segment.content
        == '<body> <p class="title"><b>The Dormouse\'s story</b></p> <p class="story">Once upon a time there were three little sisters; and their names were '
    )
    assert segment.nav_point == "test.html"

    segment = next(segments_iterator)
    assert segment.type == SegmentType.BODY
    assert segment.content == '<a class="sister" href="http://example.com/elsie" id="link1">Elsie</a>,   '
    assert segment.nav_point == "test.html#link1"

    segment = next(segments_iterator)
    assert segment.type == SegmentType.BODY
    assert (
        segment.content
        == '<a class="sister" href="http://example.com/lacie" id="link2">Lacie</a> and and they lived at the bottom of a well.</p> '
    )
    assert segment.nav_point == "test.html#link2"

    segment = next(segments_iterator)
    assert segment.type == SegmentType.IMAGE
    assert segment.content == "img_girl.jpg"
    assert segment.nav_point is None

    segment = next(segments_iterator)
    assert segment.type == SegmentType.BODY
    assert (
        segment.content
        == '<img alt="Girl in a jacket" height="600" src="img_girl.jpg" width="500"/> <p class="story">...</p> </body>'
    )
    assert segment.nav_point is None


def test_svg_cover_uses_xlink_href():
    html = """
    <body>
      <svg xmlns:xlink="http://www.w3.org/1999/xlink">
        <image xlink:href="../Images/Front%20Cover.jpg"/>
      </svg>
    </body>
    """
    segments = split_html_to_segments(html, "OPS/Text/cover.xhtml", ids_to_find=[])
    images = [s.content for s in segments if s.type == SegmentType.IMAGE]
    assert images == ["OPS/Images/Front%20Cover.jpg"]


def test_svg_cover_is_emitted_once_at_a_navigation_point():
    html = """
    <body>
      <svg><image id="cover" href="front.png" xlink:href="old.png"/></svg>
      <img src="next.jpg"/>
    </body>
    """
    segments = split_html_to_segments(html, "OPS/title.xhtml", ids_to_find=["cover"])
    images = [(s.content, s.nav_point) for s in segments if s.type == SegmentType.IMAGE]
    assert images == [("OPS/front.png", "OPS/title.xhtml#cover"), ("OPS/next.jpg", None)]


def test_prefixed_svg_images_keep_repeated_references():
    html = """
    <body>
      <svg:svg xmlns:svg="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
        <svg:image xlink:href="page.png"/>
        <svg:image xlink:href="page.png"/>
      </svg:svg>
    </body>
    """
    segments = split_html_to_segments(html, "chapter.xhtml")
    images = [s.content for s in segments if s.type == SegmentType.IMAGE]
    assert images == ["page.png", "page.png"]


def test_svg_cover_ignores_references_without_a_local_file():
    html = """
    <body>
      <svg>
        <image xlink:href="#symbol"/>
        <svg:image href="https://example.org/cover.png"/>
        <image href="#inline" xlink:href="fallback.jpg"/>
        <image xlink:href="data:image/png;base64,AAAA"/>
        <image xlink:href="https://example.org/cover.jpg"/>
        <image xlink:href="//example.org/cover.jpg"/>
        <image xlink:href="http://[broken"/>
        <image xlink:href="book.png#view"/>
      </svg>
    </body>
    """
    segments = split_html_to_segments(html, "OPS/cover.xhtml")
    assert [s.content for s in segments if s.type == SegmentType.IMAGE] == ["OPS/book.png"]
