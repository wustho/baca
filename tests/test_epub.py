import xml.etree.ElementTree as ET

from baca.ebooks.epub import Epub
from baca.models import TocEntry


def test_spine_order_and_repeated_references():
    opf = ET.ElementTree(
        ET.fromstring(
            """
            <package xmlns="http://www.idpf.org/2007/opf">
              <manifest>
                <item id="second" href="part%202.xhtml"/>
                <item id="toc" media-type="application/x-dtbncx+xml" href="toc.ncx"/>
                <item id="nav" properties="nav" href="nav.xhtml"/>
                <item id="first" href="part1.xhtml"/>
              </manifest>
              <spine>
                <itemref idref="first"/>
                <itemref idref="nav"/>
                <itemref idref="missing"/>
                <itemref idref="second"/>
                <itemref idref="first"/>
                <itemref idref="toc"/>
              </spine>
            </package>
            """
        )
    )
    assert Epub._parse_content_opf(opf, "OPS/") == ("OPS/part1.xhtml", "OPS/part 2.xhtml")


def test_toc_fragments_belong_to_the_exact_chapter():
    class Book(Epub):
        def __init__(self):
            pass

        def _get_contents(self):
            return ("ch.html", "ch.html.extra", "other.html")

        def get_toc(self):
            return (
                TocEntry("One", "ch.html#one"),
                TocEntry("Two", "ch.html.extra#two"),
                TocEntry("Three", "ch.html?view=full#three"),
                TocEntry("Other", "other.html"),
            )

        def get_raw_text(self, content_path):
            return '<body><p id="one">One</p><p id="two">Two</p><p id="three">Three</p></body>'

    assert [s.nav_point for s in Book().iter_parsed_contents() if s.nav_point] == [
        "ch.html",
        "ch.html#one",
        "ch.html#three",
        "ch.html.extra",
        "ch.html.extra#two",
        "other.html",
    ]
