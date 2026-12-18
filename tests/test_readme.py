"""Check the public README's local navigation and artwork without network access."""
from html.parser import HTMLParser
import re
import unittest
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from package_skill import ROOT


class ReadmeLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        if tag in ("a", "img"):
            self.targets.append(dict(attrs)["href" if tag == "a" else "src"])


class ReadmeTest(unittest.TestCase):
    def test_local_links_and_images(self):
        source = (ROOT / "README.md").read_text(encoding="utf-8")
        page = ReadmeLinks()
        page.feed(source)
        page.close()
        page.targets.extend(re.findall(r"\]\(([^)]+)\)", source))
        for target in page.targets:
            link = urlsplit(target)
            if link.scheme or link.netloc:
                continue
            with self.subTest(target=target):
                file = (ROOT / unquote(link.path or "README.md")).resolve()
                self.assertIn(ROOT, file.parents)
                self.assertTrue(file.is_file())
                if file.suffix == ".svg":
                    self.assertEqual(ElementTree.parse(file).getroot().tag,
                                     "{http://www.w3.org/2000/svg}svg")
                if link.fragment:
                    # This README links to plain, unique headings.
                    headings = re.findall(r"^#{1,6} (.+)$", file.read_text(encoding="utf-8"), re.M)
                    self.assertIn(unquote(link.fragment),
                                  [h.lower().replace(" ", "-") for h in headings])
